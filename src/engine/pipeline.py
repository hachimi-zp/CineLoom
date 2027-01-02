"""CineLoom V5.0 端到端多画幅并行生产流水线（16:9 横屏 + 9:16 竖屏 + 3:4 封面 一鱼三吃）。"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

import imageio_ffmpeg

from ..audio.atlas_bgm import synth_atlas_documentary_bgm
from ..audio.beat_sync import detect_audio_beats, synth_pv_electronic_bgm
from ..audio.soundscape import synth_cinematic_soundscape
from ..config import APP_VERSION, video_settings, BGM_DIR, OUTPUT_DIR
from ..renderer.browser import find_browser_executable, render_html_to_png
from ..renderer.scene_cache import compute_scene_cache_entries, parse_only_scenes
from ..renderer.video import detect_video_encoder, render_stage_to_mp4, resolve_worker_count
from .cover_builder import (build_horizontal_cover_html, build_vertical_cover_html, mobile_proof,
                            render_anticrop_vertical_cover)
from .exporter import export_publish_pack, transcode_web_copy
from .stage_builder import build_master_stage_html
from .timeline import build_voice_and_timeline


def _slugify(text: str) -> str:
    clean = re.sub(r"[\\/:*?\"<>|\s]+", "_", text.strip())
    clean = re.sub(r"_+", "_", clean).strip("_")
    return clean[:36] or "cineloom_film"


def _resolve_custom_bgm_path(custom_bgm: str) -> Path | None:
    if not custom_bgm or custom_bgm.lower() in ("none", "soundscape"):
        return None
    p = Path(custom_bgm)
    if p.exists():
        return p
    in_bgm = BGM_DIR / custom_bgm
    if in_bgm.exists():
        return in_bgm
    raise FileNotFoundError(f"找不到自定义 BGM 文件: {custom_bgm}")


def run_cineloom_pipeline(
    project: Dict[str, Any],
    voice: str = "zh-CN-XiaoxiaoNeural",
    rate: str = "+14%",
    tts_provider: str = "auto",
    doubao_speaker: str = "susu_female",
    doubao_resource_id: str = "",
    custom_audio: Path | None = None,
    align_mode: str = "auto",
    custom_bgm: str = "",
    bgm_start_sec: float = 0.0,
    bgm_volume: float = 0.22,
    fps: int = 30,
    aspect: str = "16:9",  # 16:9 | 9:16 | both
    workers: int = 0,      # 0 = 自动并行度
    output_name: str = "",
    render_video: bool = True,
    render_cover: bool = True,
    use_cache: bool = True,
    only_scenes: str | Sequence[int] | None = None,
    duck_bgm: bool = True,
    normalize_loudness: bool = True,
    export_pack: bool = True,
    progress_cb: Optional[Callable[[int, str], None]] = None,
    shutter_angle: float | None = None,
    shutter_samples: int | None = None,
    micro_sfx: bool = True,
    profile: str = "master",
    web_copy: bool = False,
    web_copy_mb: float = 45.0,
    reference_audio_path: Path | None = None,
    anticrop_cover: bool = False,
    backend: str = "chromium",
    render_mode: str = "balanced",
) -> Dict[str, Any]:
    from ..renderer.performance import MODES, worker_budget
    if render_mode not in MODES:
        raise ValueError("未知渲染模式")
    if render_mode == "background":
        backend = "chromium"
    if backend not in ("gpu", "chromium"):
        raise ValueError("backend 仅支持 chromium 或 gpu")
    short, fps = video_settings(profile, fps)
    project = dict(project)
    if shutter_angle is not None:
        project["shutter_angle"] = shutter_angle
    if shutter_samples is not None:
        project["shutter_samples"] = shutter_samples
    t0 = time.monotonic()

    def notify(pct: int, msg: str):
        if progress_cb:
            progress_cb(pct, msg)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    title = str(project.get("title", "cineloom_story"))
    folder = output_name or f"{stamp}_{_slugify(title)}"
    if profile != "master":
        folder += "_" + profile
    run_dir = OUTPUT_DIR / folder
    run_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir = run_dir / "_tmp"
    tmp_dir.mkdir(exist_ok=True)

    bgm_mode = (custom_bgm or "").strip()
    from ..audio.atlas_bgm import MOOD_SLOTS, select_local_track, loop_track
    atlas = any((s.get("composition") or {}).get("atlas_stage") for s in project.get("scenes", []))
    if not bgm_mode and atlas and not project.get("bgm_id"):
        bgm_mode = "auto"
    if not bgm_mode and project.get("bgm_id"):
        bgm_mode = str(project["bgm_id"])
        if bgm_mode not in ("none", "soundscape", "beat_sync", "atlas_tech", "auto", *MOOD_SLOTS):
            track = BGM_DIR / bgm_mode
            if Path(bgm_mode).name != bgm_mode or track.is_symlink() or not track.is_file():
                raise ValueError("请在本地配乐目录中选择有效的 bgm_id")
            bgm_mode = str(track.resolve())
        bgm_start_sec = max(0.0, float(project.get("bgm_start") or bgm_start_sec))
    audio_mode = str(project.get("audio_mode", "")).strip().lower()

    # 若剧本为 beat_sync 且用户提供了外置 BGM 但未显式写 bpm，先自动检测真实 BPM 再建时间轴
    if bgm_mode in ("auto", *MOOD_SLOTS):
        slot = project.get("bgm_mood", "upbeat_explain") if bgm_mode == "auto" else bgm_mode
        chosen = select_local_track(BGM_DIR, slot)
        bgm_mode = str(chosen) if chosen else "atlas_tech"
        notify(4, f"曲库 {slot} · {chosen.name if chosen else '回退 atlas_tech'}")
    pre_bgm_path: Path | None = None
    if bgm_mode and bgm_mode.lower() not in ("none", "soundscape", "beat_sync", "atlas_tech"):
        pre_bgm_path = _resolve_custom_bgm_path(bgm_mode)
        if pre_bgm_path and audio_mode == "beat_sync" and not project.get("beat_times") and not float(project.get("bpm") or 0.0):
            beat_info = detect_audio_beats(pre_bgm_path)
            project = dict(project)
            project["bpm"] = beat_info["bpm"]
            markers = [round(t - bgm_start_sec, 4) for t in beat_info["beat_times"] if t >= bgm_start_sec]
            if len(markers) >= 2:
                project["beat_times"] = markers

    notify(6, f"正在合成/加载连贯配音（provider={tts_provider}, align={align_mode}）…")
    bundle = build_voice_and_timeline(
        project=project,
        work_dir=tmp_dir,
        voice=voice,
        rate=rate,
        tts_provider=tts_provider,
        doubao_speaker=doubao_speaker,
        doubao_resource_id=doubao_resource_id,
        custom_audio=custom_audio,
        reference_audio_path=reference_audio_path,
        align_mode=align_mode,
    )
    if bundle.voice_audio and any(
        (s.composition or {}).get("dialogue_stage")
        or ((s.composition or {}).get("atlas_stage") or {}).get("take")
        or any(action["type"] == "gesture"
               for action in ((s.composition or {}).get("atlas_stage") or {}).get("actions", []))
        for s in bundle.timed_scenes
    ):
        from ..audio.lip_sync import attach_lips
        attach_lips(bundle.timed_scenes, bundle.voice_audio)
    cue_count = sum(len(s.resolved_cues) for s in bundle.timed_scenes)
    notify(
        20,
        f"配音与强制对轨完成：{bundle.total_dur:.1f}s · {bundle.provider_used} · {bundle.align_detail}"
        + (f" · {cue_count} 个踩点事件" if cue_count else ""),
    )

    soundscape_wav: Path | None = None
    eff_bgm_start = 0.0
    eff_bgm_volume = bgm_volume
    eff_duck_bgm = duck_bgm

    if bgm_mode.lower() == "none":
        notify(26, "无背景音乐…")
        soundscape_wav = None
    elif pre_bgm_path is not None:
        if pre_bgm_path.suffix.lower() in (".ncm", ".qmc0", ".qmc3", ".mgg", ".kgm"):
            raise ValueError(f"不支持加密音频格式 {pre_bgm_path.suffix}，请使用 .mp3/.wav/.flac/.m4a/.mp4，或用 none 导出纯人声")
        notify(26, f"加载自定义 BGM：{pre_bgm_path.name}（起点 {bgm_start_sec:.1f}s）…")
        soundscape_wav = loop_track(pre_bgm_path, tmp_dir / "music_bed.wav", bundle.total_dur, bgm_start_sec)
        if bundle.voice_audio is None:
            eff_bgm_volume = max(eff_bgm_volume, 0.85)
            eff_duck_bgm = False
    elif bgm_mode.lower() == "atlas_tech":
        bpm_val = float(project.get("bpm") or 112.0)
        bounds = [s.start_sec for s in bundle.timed_scenes[1:]]
        notify(26, f"合成 {bpm_val:.0f} BPM 四乐章极简科技科普 BGM（自动贴合分幕切点）…")
        soundscape_wav = synth_atlas_documentary_bgm(
            tmp_dir / "atlas_tech_bgm.wav",
            total_dur=bundle.total_dur + 0.15,
            scene_boundaries=bounds,
            bpm=bpm_val,
        )
        if bundle.voice_audio is None:
            eff_bgm_volume = max(eff_bgm_volume, 0.72)
            eff_duck_bgm = False
    elif bgm_mode.lower() == "beat_sync" or audio_mode == "beat_sync":
        bpm_val = float(project.get("bpm") or 124.0)
        drop_beat = int(project.get("drop_beat") or 32)
        notify(26, f"合成 {bpm_val:.1f} BPM 无版权高燃电子卡拍 BGM（Drop @ Beat {drop_beat}）…")
        soundscape_wav = tmp_dir / "beat_sync_bgm.wav"
        synth_pv_electronic_bgm(soundscape_wav, bpm=bpm_val, total_dur=bundle.total_dur + 0.1, drop_beat=drop_beat)
        if bundle.voice_audio is None:
            eff_bgm_volume = max(eff_bgm_volume, 0.88)
            eff_duck_bgm = False
    else:
        notify(26, "合成情绪驱动电影音景（弦乐 + Foley/环境音 + 雷闪/翻页同步音效）…")
        soundscape_wav = synth_cinematic_soundscape(bundle.timed_scenes, bundle.total_dur, tmp_dir / "soundscape.wav")

    cover_path_str = ""
    mobile_path = ""
    cover_16x9_path_str = ""
    cov = project.get("cover") or {}
    aspect_norm = (aspect or "16:9").strip().lower()
    from_video = render_cover and render_video and aspect_norm in ("16:9", "both") and (
        anticrop_cover or cov.get("anticrop_from_video") or cov.get("theme") == "anticrop_3x4")
    cover_info = {}
    if render_cover:
        browser_exe = find_browser_executable()
        notify(33, "渲染 3:4 竖版 + 16:9 横版双封面…")
        cover_png = run_dir / f"{_slugify(title)}_cover_3x4.png"
        if not from_video:
            render_html_to_png(build_vertical_cover_html(project), cover_png, 1080, 1440, browser_exe)
        cover_path_str = str(cover_png.resolve())
        cover_wide = run_dir / f"{_slugify(title)}_cover_16x9.png"
        render_html_to_png(build_horizontal_cover_html(project), cover_wide, 1920, 1080, browser_exe)
        cover_16x9_path_str = str(cover_wide.resolve())
        if not from_video:
            mobile_path = mobile_proof(cover_wide, cover_png)

    # 规划输出画幅列表（16:9 / 9:16 / both）
    if aspect_norm == "both":
        target_aspects: List[str] = ["16:9", "9:16"]
    elif aspect_norm == "9:16":
        target_aspects = ["9:16"]
    else:
        target_aspects = ["16:9"]

    video_16x9_str = ""
    video_9x16_str = ""
    total_frames = max(int(fps), int(round(bundle.total_dur * fps)))
    eff_workers = 1
    force_scenes = parse_only_scenes(only_scenes, len(bundle.timed_scenes))
    cache_report: Dict[str, Any] = {}
    backend_reports = {}

    sound_audit = []
    if render_video:
        from ..audio.micro_sfx import project_effects
        micro_path = project_effects(project, bundle, run_dir, micro_sfx, audit=sound_audit)
        n_targets = len(target_aspects)
        for ti, asp in enumerate(target_aspects):
            long_edge = short * 16 // 9
            w, h = (long_edge, short) if asp == "16:9" else (short, long_edge)
            tag = f"{asp.replace(':', 'x')}_{short}p"
            out_mp4 = run_dir / f"{_slugify(title)}_{tag}.mp4"
            base_pct = 38 + int(56 * ti / n_targets)
            span_pct = int(56 / n_targets)

            report = backend_reports[asp] = {"mode": render_mode}
            eff_workers = worker_budget(render_mode, workers, resolve_worker_count(workers, total_frames), report)
            notify(base_pct, f"启动 {asp} ({w}x{h}) {fps}fps 渲染（{eff_workers} 路并行）…")
            stage_html = build_master_stage_html(
                project, bundle.timed_scenes, bundle.subtitles, bundle.total_dur, fps=fps, aspect=asp
            )

            atlas_only = all((sc.composition or {}).get("atlas_stage") for sc in bundle.timed_scenes)
            encoder = detect_video_encoder(imageio_ffmpeg.get_ffmpeg_exe(), atlas_only=atlas_only)[0]
            def cache_entries(target):
                if not (use_cache or force_scenes):
                    return None
                return compute_scene_cache_entries(
                    backend=target,
                    video_encoder=encoder,
                    project=project,
                    timed_scenes=bundle.timed_scenes,
                    subtitles=bundle.subtitles,
                    total_frames=total_frames,
                    fps=fps,
                    width=w,
                    height=h,
                    aspect=asp,
                )
            asp_cache_stats: Dict[str, Any] = {}

            # Exclude initial cache hits, warm-up, and failed attempts from the rate.
            samples = []

            def _vid_cb(done: int, total: int, msg: str, _b=base_pct, _s=span_pct, _a=asp):
                now = time.monotonic()
                if samples and done < samples[-1][1]:
                    samples.clear()
                samples.append((now, done))
                del samples[:-6]
                elapsed = now - samples[0][0]
                frames = done - samples[0][1]
                if elapsed >= 2 and frames > 0 and done < total:
                    remaining = max(1, round(elapsed*(total-done)/frames))
                    msg += f" · 画面预计还需 {remaining//60} 分 {remaining%60:02d} 秒"
                notify(_b + int(_s * done / max(1, total)), f"[{_a}] {msg}")

            render_args = dict(
                stage_html=stage_html,
                total_dur=bundle.total_dur,
                voice_audio=bundle.voice_audio,
                soundscape_wav=soundscape_wav,
                micro_sfx_wav=micro_path,
                out_mp4=out_mp4,
                fps=fps,
                bgm_volume=eff_bgm_volume,
                bgm_start_sec=eff_bgm_start,
                width=w,
                height=h,
                quote_ranges=bundle.quote_ranges,
                progress_cb=_vid_cb,
                duck_bgm=eff_duck_bgm,
                normalize_loudness=normalize_loudness,
                video_encoder=encoder,
                scene_cache_entries=cache_entries(backend),
                force_scenes=force_scenes,
                cache_stats=asp_cache_stats,
            )
            rendered = False
            if backend == "gpu":
                from ..renderer.atlas_gpu import try_gpu
                rendered = try_gpu(project, bundle.timed_scenes, bundle.subtitles, report, **render_args)
                if not rendered:
                    notify(base_pct, "回退 Chromium，" + report["gpu_fallback_reason"])
                    render_args["scene_cache_entries"] = cache_entries("chromium")
            if not rendered:
                report.setdefault("render_backend", "chromium")
                render_stage_to_mp4(workers=eff_workers, render_mode=render_mode, diagnostics=report, **render_args)
                eff_workers = report.get("workers", eff_workers)
            else:
                eff_workers = 1
                report["encoder"] = report["render_stats"].get("encoder")
            notify(base_pct+span_pct, f"{asp} · {report['render_backend']} · {report.get('encoder', '')}")
            if asp_cache_stats:
                cache_report[asp] = asp_cache_stats
            if asp == "16:9":
                video_16x9_str = str(out_mp4.resolve())
            else:
                video_9x16_str = str(out_mp4.resolve())

    if from_video:
        notify(94, "从横屏成片抽帧并检查 3:4 封面…")
        cover_info = render_anticrop_vertical_cover(video_16x9_str, cover_png, project=project, wide=cover_wide)
        if not cover_info["cover_3x4_audit"]["ok"]:
            notify(94, f"封面需复核 {cover_info['cover_3x4_audit']['errors']}")

    web_copy_info: Dict[str, Any] = {}
    if web_copy and (video_16x9_str or video_9x16_str):
        src_vid = Path(video_16x9_str or video_9x16_str)
        notify(95, f"生成 <{web_copy_mb:.0f}MB 网页上传轻量版…")
        web_out = run_dir / f"{src_vid.stem}_web.mp4"
        web_copy_info = transcode_web_copy(
            src_vid, web_out, max_mb=web_copy_mb, duration_sec=bundle.total_dur,
            background=render_mode == "background",
        )

    pack_info: Dict[str, Any] = {}
    if export_pack:
        notify(96, "导出 .srt 外挂字幕与多平台发布文案包…")
        pack_info = export_publish_pack(
            project=project,
            timed_scenes=bundle.timed_scenes,
            subtitles=bundle.subtitles,
            total_dur=bundle.total_dur,
            run_dir=run_dir,
            slug=_slugify(title),
        )

    frame_checks = {}
    if profile == "master" and project.get("review_frames", True) and any(
        (sc.composition or {}).get("atlas_stage") for sc in bundle.timed_scenes
    ):
        from .atlas_review import review_master
        for path in (video_16x9_str, video_9x16_str):
            if path and Path(path).is_file():
                data = review_master(path)
                frame_checks[Path(path).name] = data
                if data.get("error") or data.get("near_empty"):
                    notify(98, f"请复查画面 {Path(path).name} {data}")
    voice_master_str = ""
    if bundle.voice_audio and bundle.voice_audio.exists():
        ext = bundle.voice_audio.suffix.lower() or ".wav"
        dest_voice = run_dir / f"voice_master{ext}"
        shutil.copy2(bundle.voice_audio, dest_voice)
        voice_master_str = str(dest_voice.resolve())
        acts_manifest = tmp_dir / "acts" / "manifest.json"
        if acts_manifest.exists():
            shutil.copy2(acts_manifest, run_dir / "voice_acts_manifest.json")

    shutil.rmtree(tmp_dir, ignore_errors=True)
    elapsed = round(time.monotonic() - t0, 2)
    primary_video = video_16x9_str or video_9x16_str

    result = {
        "engine_version": APP_VERSION,
        "frame_checks": frame_checks,
        "micro_sfx_events": sound_audit,
        "run_id": folder,
        "profile": profile, "fps": fps, "short_edge": short,
        "title": title,
        "output_dir": str(run_dir.resolve()),
        "video_path": primary_video,
        "video_16x9_path": video_16x9_str,
        "video_9x16_path": video_9x16_str,
        "web_copy_path": web_copy_info.get("path", ""),
        "web_copy_size_mb": web_copy_info.get("size_mb", 0.0),
        "voice_master_path": voice_master_str,
        "cover_mobile_path": mobile_path,
        "cover_path": cover_path_str,
        "cover_16x9_path": cover_16x9_path_str,
        **cover_info,
        "growth_path": pack_info.get("growth_path", ""),
        "srt_path": pack_info.get("srt_path", ""),
        "publish_copy_md_path": pack_info.get("publish_copy_md_path", ""),
        "publish_copy_json_path": pack_info.get("publish_copy_json_path", ""),
        "aspect": aspect_norm,
        "workers_used": eff_workers, "render_mode": render_mode,
        "cache_stats": cache_report,
        "render_sec": elapsed,
        "duration_sec": round(bundle.total_dur, 2),
        "scene_count": len(bundle.timed_scenes),
        "bgm_used": Path(bgm_mode).name or "soundscape",
        "provider_used": bundle.provider_used,
        "voice_note": bundle.voice_note,
        "align_method": bundle.align_method,
        "align_detail": bundle.align_detail,
        "quote_ranges": bundle.quote_ranges,
        "timeline": [
            {
                "chapter": s.chapter,
                "scene_id": s.scene_id,
                "start": round(s.start_sec, 2),
                "end": round(s.end_sec, 2),
                "cues": [c.action for c in s.resolved_cues],
            }
            for s in bundle.timed_scenes
        ],
    }
    (run_dir / "script.json").write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding="utf-8")
    result["script_sha256"] = hashlib.sha256((run_dir / "script.json").read_bytes()).hexdigest()
    if backend_reports:
        fallback = next((r for r in backend_reports.values() if "gpu_fallback_reason" in r), None)
        result.update(fallback or next(iter(backend_reports.values())))
        if len(backend_reports) > 1:
            result["backend_by_aspect"] = backend_reports
    (run_dir / "manifest.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    notify(100, f"全部渲染完成！耗时 {elapsed}s · {eff_workers} 路并行 · {bundle.align_method}")
    return result


run_v4_living_pipeline = run_cineloom_pipeline
