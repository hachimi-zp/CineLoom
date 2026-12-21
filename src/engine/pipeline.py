"""CineLoom 端到端 V4 半程序化电影动画生产流水线。"""

from __future__ import annotations

import json
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from ..audio.soundscape import synth_cinematic_soundscape
from ..config import BGM_DIR, OUTPUT_DIR
from ..renderer.browser import find_browser_executable, render_html_to_png
from ..renderer.video import render_stage_to_mp4
from .cover_builder import build_vertical_cover_html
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
    output_name: str = "",
    render_video: bool = True,
    render_cover: bool = True,
    progress_cb: Optional[Callable[[int, str], None]] = None,
) -> Dict[str, Any]:
    def notify(pct: int, msg: str):
        if progress_cb:
            progress_cb(pct, msg)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    title = str(project.get("title", "cineloom_story"))
    folder = output_name or f"{stamp}_{_slugify(title)}"
    run_dir = OUTPUT_DIR / folder
    run_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir = run_dir / "_tmp"
    tmp_dir.mkdir(exist_ok=True)

    notify(8, f"正在合成/加载连贯配音（provider={tts_provider}, align={align_mode}）…")
    bundle = build_voice_and_timeline(
        project=project,
        work_dir=tmp_dir,
        voice=voice,
        rate=rate,
        tts_provider=tts_provider,
        doubao_speaker=doubao_speaker,
        doubao_resource_id=doubao_resource_id,
        custom_audio=custom_audio,
        align_mode=align_mode,
    )
    notify(
        22,
        f"配音与强制对轨完成：{bundle.total_dur:.1f}s · {bundle.provider_used} · {bundle.align_detail}",
    )

    soundscape_wav: Path | None = None
    eff_bgm_start = 0.0
    bgm_mode = (custom_bgm or "").strip()

    if bgm_mode.lower() == "none":
        notify(28, "纯人声模式（无 BGM，便于发布页挂载平台官方热歌）…")
        soundscape_wav = None
    elif bgm_mode and bgm_mode.lower() != "soundscape":
        bp = _resolve_custom_bgm_path(bgm_mode)
        assert bp is not None
        if bp.suffix.lower() in (".ncm", ".qmc0", ".qmc3", ".mgg", ".kgm"):
            raise ValueError(f"不支持加密音频格式 {bp.suffix}，请使用 .mp3/.wav/.flac/.m4a/.mp4，或用 none 导出纯人声")
        notify(28, f"加载自定义 BGM：{bp.name}（起点 {bgm_start_sec:.1f}s）…")
        soundscape_wav = bp
        eff_bgm_start = bgm_start_sec
    else:
        notify(28, "合成情绪驱动电影音景（弦乐 + 环境雨/风声 + 机械翻页声）…")
        soundscape_wav = synth_cinematic_soundscape(bundle.timed_scenes, bundle.total_dur, tmp_dir / "soundscape.wav")

    cover_path_str = ""
    if render_cover:
        notify(36, "渲染 3:4 竖版电影感封面…")
        cover_png = run_dir / f"{_slugify(title)}_cover_3x4.png"
        render_html_to_png(build_vertical_cover_html(project), cover_png, 1080, 1440, find_browser_executable())
        cover_path_str = str(cover_png.resolve())

    video_path_str = ""
    if render_video:
        notify(42, f"启动 CineLoom 1080p {fps}fps 活场景压制…")
        stage_html = build_master_stage_html(project, bundle.timed_scenes, bundle.subtitles, bundle.total_dur, fps=fps)
        out_mp4 = run_dir / f"{_slugify(title)}_16x9_1080p.mp4"

        def _vid_cb(done: int, total: int, msg: str):
            notify(42 + int(55 * done / max(1, total)), f"[CineLoom] {msg}")

        assert bundle.voice_audio is not None
        render_stage_to_mp4(
            stage_html=stage_html,
            total_dur=bundle.total_dur,
            voice_audio=bundle.voice_audio,
            soundscape_wav=soundscape_wav,
            out_mp4=out_mp4,
            fps=fps,
            bgm_volume=bgm_volume,
            bgm_start_sec=eff_bgm_start,
            progress_cb=_vid_cb,
        )
        video_path_str = str(out_mp4.resolve())

    shutil.rmtree(tmp_dir, ignore_errors=True)
    result = {
        "run_id": folder,
        "title": title,
        "output_dir": str(run_dir.resolve()),
        "video_path": video_path_str,
        "cover_path": cover_path_str,
        "duration_sec": round(bundle.total_dur, 2),
        "scene_count": len(bundle.timed_scenes),
        "provider_used": bundle.provider_used,
        "voice_note": bundle.voice_note,
        "align_method": bundle.align_method,
        "align_detail": bundle.align_detail,
        "timeline": [
            {
                "chapter": s.chapter,
                "scene_id": s.scene_id,
                "start": round(s.start_sec, 2),
                "end": round(s.end_sec, 2),
            }
            for s in bundle.timed_scenes
        ],
    }
    (run_dir / "script.json").write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding="utf-8")
    (run_dir / "manifest.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    notify(100, f"成片渲染完成！总长 {bundle.total_dur:.1f}s（{bundle.align_method}）")
    return result


# 向下兼容旧函数名
run_v4_living_pipeline = run_cineloom_pipeline
