"""CineLoom · 影织 — 半程序化 2.5D 多画幅电影动画 Web 导演台后端（Flask）。"""

from __future__ import annotations

import io
import json
import wave
import os
import re
import subprocess
import threading
import uuid
import webbrowser
from pathlib import Path
from typing import Any, Dict, List

from flask import Flask, jsonify, request, send_file, send_from_directory, url_for

from src.audio.micro_sfx import DURATIONS, RATE, synthesize
from src.audio.beat_sync import detect_audio_beats
from src.audio.waveform import audio_peaks
from src.audio.soundscape import extract_audio_from_video, list_available_bgms, list_available_sfx
from src.audio.tts import patch_voice_segment
from src.config import (
    ALIGN_MODES,
    APP_VERSION, video_settings,
    ASSETS_DIR,
    BASE_DIR,
    BGM_DIR,
    CAMERA_PRESETS_META,
    CHARACTERS_DIR,
    CLASSIC_SCENE_IDS,
    EDGE_VOICES,
    MOOD_OPTIONS,
    OUTPUT_DIR,
    PRESETS_DIR,
    SEED_AUDIO_STYLES,
    SFX_DIR,
    SILHOUETTES_DIR,
    SKY_PRESETS_META,
    SUBTITLE_STYLE_OPTIONS,
    TRANSITION_OPTIONS,
    VOICE_UPLOAD_DIR,
    WEB_DIR,
    get_llm_config,
    get_port,
)
from src.engine.batch import run_batch_queue
from src.engine.cover_builder import build_cover_html, build_vertical_cover_html
from src.engine.generator import (
    build_director_prompt,
    extract_json_object,
    generate_project_with_llm,
    sanitize_and_save_generated_svgs,
)
from src.engine.character_svg import convert_image_to_character_svg
from src.engine.image_cutout import convert_image_to_asset
from src.engine.pipeline import run_cineloom_pipeline
from src.engine.stage_builder import build_master_stage_html, list_available_editorial_assets, list_available_characters, list_available_silhouettes
from src.engine.svg_audit import audit_silhouettes_dir
from src.engine.timeline import build_preview_timeline, build_voice_and_timeline
from src.engine.validator import validate_project
from src.renderer.browser import open_path_in_file_manager
from src.renderer.scene_cache import clear_scene_cache

app = Flask(__name__, static_folder=str(WEB_DIR))
JOBS: Dict[str, Dict[str, Any]] = {}


def _load_presets() -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    files = sorted(
        PRESETS_DIR.glob("*.json"),
        key=lambda p: (0 if "hybrid" in p.name else (1 if p.name.startswith("gen_") else 2), p.name),
    )
    for p in files:
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("scenes"), list):
                data["_filename"] = p.name
                items.append(data)
        except Exception:
            pass
    return items


def _list_uploaded_voices() -> List[Dict[str, str]]:
    items = []
    if VOICE_UPLOAD_DIR.exists():
        for ext in ("*.mp3", "*.wav", "*.m4a", "*.flac", "*.aac"):
            for f in sorted(VOICE_UPLOAD_DIR.glob(ext)):
                items.append({"id": f.name, "name": f.name})
    return items


def _safe_stem(filename: str, fallback: str) -> str:
    stem = re.sub(r"[\\/:*?\"<>|\s]+", "_", Path(filename or "").stem).strip("_")
    return stem[:48] or fallback


def _serialize_result(res: Dict[str, Any]) -> Dict[str, Any]:
    out_root = OUTPUT_DIR.resolve()

    def to_url(p: str) -> str:
        if not p:
            return ""
        try:
            return "/files/" + str(Path(p).resolve().relative_to(out_root)).replace("\\", "/")
        except Exception:
            return ""

    return {
        "run_id": res.get("run_id", ""),
        "title": res.get("title", res.get("run_id", "")),
        "output_dir": res.get("output_dir", ""),
        "duration_sec": res.get("duration_sec", 0),
        "render_sec": res.get("render_sec", 0),
        "workers_used": res.get("workers_used", 1),
        "render_mode": res.get("render_mode", ""),
        "render_backend": res.get("render_backend", ""),
        "encoder": res.get("encoder", ""),
        "browsers": res.get("browsers", {}),
        "gpu_device": (res.get("render_stats") or {}).get("gpu", ""),
        "aspect": res.get("aspect", "16:9"),
        "scene_count": res.get("scene_count", 0),
        "provider_used": res.get("provider_used", ""),
        "align_method": res.get("align_method", ""),
        "align_detail": res.get("align_detail", ""),
        "video_url": to_url(res.get("video_path", "")),
        "video_16x9_url": to_url(res.get("video_16x9_path", "")),
        "video_9x16_url": to_url(res.get("video_9x16_path", "")),
        "web_copy_url": to_url(res.get("web_copy_path", "")),
        "web_copy_size_mb": res.get("web_copy_size_mb", 0),
        "cover_url": to_url(res.get("cover_path", "")),
        "cover_16x9_url": to_url(res.get("cover_16x9_path", "")),
        "srt_url": to_url(res.get("srt_path", "")),
        "publish_copy_md_url": to_url(res.get("publish_copy_md_path", "")),
        "publish_copy_json_url": to_url(res.get("publish_copy_json_path", "")),
        "cache_stats": res.get("cache_stats", {}),
        "timeline": res.get("timeline", []),
    }


@app.route("/")
def index():
    return send_from_directory(str(WEB_DIR), "index.html")


@app.route("/api/assets")
def api_assets():
    actions = []
    seen = set()
    for pack in ("jp_daily", "actions"):
        for path in sorted((ASSETS_DIR / "character_packs" / pack).glob("*.png")):
            character, _, pose = path.stem.partition("_")
            if not character or not pose or not path.is_file() or path.stem in seen:
                continue
            seen.add(path.stem)
            src = path.relative_to(ASSETS_DIR).as_posix()
            actions.append({
                "id": path.stem, "name": pose.replace("_", " "),
                "character": character.lower(), "pose": pose, "pack": pack, "src": src,
                "preview_url": url_for("serve_asset_file", rel_path=src),
            })
    scenes = [
        {**item, "src": item["id"], "preview_url": url_for("serve_asset_file", rel_path=item["id"])}
        for item in list_available_editorial_assets() if item["ext"] == ".png"
    ]
    return jsonify(action_poses=actions, editorial_scenes=scenes)


@app.route("/api/meta")
def api_meta():
    llm_cfg = get_llm_config()
    return jsonify(
        {
            "version": APP_VERSION,
            "presets": _load_presets(),
            "silhouettes": list_available_silhouettes(),
            "characters": list_available_characters(),
            "editorial": list_available_editorial_assets(),
            "voices": EDGE_VOICES,
            "seed_styles": [{"id": k, "name": k} for k in SEED_AUDIO_STYLES],
            "align_modes": ALIGN_MODES,
            "sky_presets": SKY_PRESETS_META,
            "camera_presets": CAMERA_PRESETS_META,
            "transitions": TRANSITION_OPTIONS,
            "subtitle_styles": SUBTITLE_STYLE_OPTIONS,
            "moods": MOOD_OPTIONS,
            "classic_scenes": CLASSIC_SCENE_IDS,
            "bgms": list_available_bgms(),
            "sfx_files": list_available_sfx(ensure_builtin=False),
            "uploaded_voices": _list_uploaded_voices(),
            "llm_configured": bool(llm_cfg["api_key"]),
            "llm_model": llm_cfg["model"],
        }
    )


@app.get("/api/micro-sfx/<kind>")
def api_micro_sfx(kind):
    """Audition the same 48 kHz PCM that is used by the export mixer."""
    if kind not in DURATIONS:
        return jsonify(error="未知微音效"), 404
    data = io.BytesIO()
    with wave.open(data, "wb") as wav:
        wav.setparams((2, 2, RATE, 0, "NONE", ""))
        wav.writeframes((synthesize(kind)*32767).astype("<i2").tobytes())
    data.seek(0)
    return send_file(data, mimetype="audio/wav", download_name=kind+".wav")


def _motion_options(body):
    project = body.get("project") or {}
    fps = body.get("fps", project.get("fps", 30))
    if fps not in (24, 30, 60, "24", "30", "60"):
        raise ValueError("帧率仅支持 24 / 30 / 60 fps")
    angle = body.get("shutter_angle", project.get("shutter_angle"))
    if angle is not None and (type(angle) not in (int, float) or not 0 <= angle <= 360):
        raise ValueError("快门角度必须在 0–360 之间")
    enabled = body.get("micro_sfx", project.get("micro_sfx", True))
    if not isinstance(enabled, bool):
        raise ValueError("微音效开关必须为布尔值")
    profile = body.get("profile", "master")
    _, rate = video_settings(profile, int(fps))
    return dict(profile=profile, fps=rate, shutter_angle=angle, micro_sfx=enabled)


def _preview_scenes(scenes):
    return [
        {
            "index": s.index,
            "chapter": s.chapter,
            "start": round(s.start_sec, 3),
            "end": round(s.end_sec, 3),
            "markers": ((s.composition or {}).get("atlas_stage") or {}).get("resolved_markers", {}),
            "cues": [{"t": c.t, "action": c.action, "duration": c.duration} for c in s.resolved_cues or []],
        }
        for s in scenes
    ]


@app.route("/api/preview-stage", methods=["POST"])
def api_preview_stage():
    body = request.get_json(force=True, silent=True) or {}
    try:
        motion = _motion_options(body)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    project = body.get("project") or {}
    aspect = str(body.get("aspect", "16:9"))
    if not project.get("scenes"):
        return jsonify({"error": "剧本中缺少 scenes"}), 400
    try:
        total_dur, timed_scenes, subtitles = build_preview_timeline(project)
        stage_html = build_master_stage_html(project, timed_scenes, subtitles, total_dur, fps=motion["fps"],
                                             aspect=aspect, shutter_angle=motion["shutter_angle"])
    except (TypeError, ValueError) as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify(
        {
            "html": stage_html,
            "aspect": "9:16" if aspect == "9:16" else "16:9",
            "total_dur": round(total_dur, 2),
            "duration_sec": total_dur,
            "scenes": _preview_scenes(timed_scenes),
        }
    )


@app.route("/api/preview-audio", methods=["POST"])
def api_preview_audio():
    """合成或加载配音并返回真实对齐后的音轨与同步舞台 HTML，供导演台音画同步试听。"""
    body = request.get_json(force=True, silent=True) or {}
    try:
        motion = _motion_options(body)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    project = body.get("project") or {}
    aspect = str(body.get("aspect", "16:9"))
    if not project.get("scenes"):
        return jsonify({"error": "剧本中缺少 scenes"}), 400

    custom_voice_name = str(body.get("custom_audio", "")).strip()
    custom_audio_path = (VOICE_UPLOAD_DIR / custom_voice_name) if custom_voice_name else None
    if custom_audio_path and not custom_audio_path.exists():
        custom_audio_path = None

    preview_dir = OUTPUT_DIR / "_preview_audio"
    preview_dir.mkdir(parents=True, exist_ok=True)
    run_tag = uuid.uuid4().hex[:8]
    work_sub = preview_dir / run_tag
    work_sub.mkdir(parents=True, exist_ok=True)

    try:
        bundle = build_voice_and_timeline(
            project=project,
            work_dir=work_sub,
            voice=str(body.get("voice", "zh-CN-XiaoxiaoNeural")),
            rate=str(body.get("rate", "+14%")),
            tts_provider=str(body.get("tts_provider", "auto")),
            doubao_speaker=str(body.get("speaker", "susu_female")),
            custom_audio=custom_audio_path,
            align_mode=str(body.get("align_mode", "auto")),
        )
        from src.audio.micro_sfx import project_effects
        if bundle.voice_audio and any((sc.composition or {}).get("dialogue_stage") for sc in bundle.timed_scenes):
            from src.audio.lip_sync import attach_lips
            attach_lips(bundle.timed_scenes, bundle.voice_audio)
        effects = project_effects(project, bundle, work_sub, motion["micro_sfx"])
        preview_voice = bundle.voice_audio
        if effects and preview_voice:
            import imageio_ffmpeg
            mixed = work_sub / "preview.wav"
            subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-nostdin",
                            "-i", str(preview_voice), "-i", str(effects), "-filter_complex",
                            "[1:a]volume=.38[fx];[0:a][fx]amix=inputs=2:normalize=0,alimiter=limit=.95",
                            "-ar", "48000", "-ac", "2", str(mixed)], check=True, timeout=60)
            preview_voice = mixed
        if preview_voice is None:
            track = _uploaded_track(body.get("bgm_id")) or effects
            if track is None:
                return jsonify({"error": "无口播预览需要选择已上传的配乐。静音预览请直接点播放。"}), 400
            audio_url = ("/files/" + track.relative_to(OUTPUT_DIR).as_posix()
                         if track.parent == work_sub else url_for("api_bgm", name=track.name))
        else:
            rel = preview_voice.resolve().relative_to(OUTPUT_DIR.resolve())
            audio_url = "/files/" + rel.as_posix()
        stage_html = build_master_stage_html(
            project, bundle.timed_scenes, bundle.subtitles, bundle.total_dur, fps=motion["fps"], aspect=aspect, shutter_angle=motion["shutter_angle"]
        )
        return jsonify(
            {
                "ok": True,
                "audio_url": audio_url,
                "html": stage_html,
                "aspect": "9:16" if aspect == "9:16" else "16:9",
                "total_dur": round(bundle.total_dur, 2),
                "duration_sec": bundle.total_dur,
                "provider_used": bundle.provider_used,
                "align_method": bundle.align_method,
                "align_detail": bundle.align_detail,
                "scenes": _preview_scenes(bundle.timed_scenes),
            }
        )
    except Exception as exc:
        return jsonify({"error": f"配音预览失败: {exc}"}), 400


@app.route("/api/director-review", methods=["POST"])
def api_director_review():
    from src.engine.director_review import review_project
    body = request.get_json(force=True, silent=True) or {}
    project = body.get("project") or {}
    try:
        return jsonify(review_project(project, body.get("aspect", "16:9")))
    except (TypeError, KeyError, ValueError, AttributeError, IndexError) as exc:
        return jsonify(error=str(exc)), 400


@app.route("/api/validate", methods=["POST"])
def api_validate():
    body = request.get_json(force=True, silent=True) or {}
    project = body.get("project") or {}
    return jsonify(validate_project(project).to_dict())


@app.route("/api/audit-svgs")
def api_audit_svgs():
    return jsonify(audit_silhouettes_dir())


@app.route("/api/clear-cache", methods=["POST"])
def api_clear_cache():
    removed = clear_scene_cache()
    return jsonify({"ok": True, "removed": removed})


@app.route("/api/preview-cover", methods=["POST"])
def api_preview_cover():
    body = request.get_json(force=True, silent=True) or {}
    project = body.get("project") or {}
    aspect = str(body.get("aspect", "3:4")).strip()
    return jsonify({"html": build_cover_html(project, aspect=aspect), "aspect": "16:9" if aspect in ("16:9", "16x9") else "3:4"})


@app.route("/api/patch-line", methods=["POST"])
def api_patch_line():
    """局部重配单句并无缝替换原音轨中的 [start_sec, end_sec] 区间。"""
    body = request.get_json(force=True, silent=True) or {}
    base_name = str(body.get("base_audio", "")).strip()
    new_text = str(body.get("new_text", "")).strip()
    try:
        start_sec = float(body.get("start_sec", 0.0))
        end_sec = float(body.get("end_sec", 0.0))
    except (TypeError, ValueError):
        return jsonify({"error": "start_sec / end_sec 必须是数字"}), 400
    if not base_name or not new_text:
        return jsonify({"error": "缺少 base_audio 或 new_text"}), 400

    # 仅允许读取上传目录或输出目录内的音频，防止路径穿越
    cand = None
    if base_name.startswith("/files/"):
        rel = base_name[len("/files/"):]
        p = (OUTPUT_DIR / rel).resolve()
        if str(p).startswith(str(OUTPUT_DIR.resolve())) and p.is_file():
            cand = p
    else:
        p = (VOICE_UPLOAD_DIR / Path(base_name).name).resolve()
        if str(p).startswith(str(VOICE_UPLOAD_DIR.resolve())) and p.is_file():
            cand = p
    if cand is None:
        return jsonify({"error": "找不到可补录的音频文件，请先生成预览音频或选择已上传配音"}), 404

    out_dir = OUTPUT_DIR / "_preview_audio" / f"patch_{uuid.uuid4().hex[:8]}"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_wav = out_dir / "patched_voice.wav"
    try:
        res = patch_voice_segment(
            base_audio=cand,
            start_sec=start_sec,
            end_sec=end_sec,
            new_text=new_text,
            out_audio=out_wav,
            tts_provider=str(body.get("tts_provider", "auto")),
            speaker=str(body.get("speaker", "susu_female")),
            voice=str(body.get("voice", "zh-CN-XiaoxiaoNeural")),
            rate=str(body.get("rate", "+14%")),
            pronunciation=body.get("pronunciation"),
        )
        rel_out = out_wav.resolve().relative_to(OUTPUT_DIR.resolve())
        res["audio_url"] = "/files/" + rel_out.as_posix()
        res["ok"] = True
        return jsonify(res)
    except Exception as exc:
        return jsonify({"error": f"局部重配失败: {exc}"}), 400


@app.route("/api/import-json", methods=["POST"])
def api_import_json():
    body = request.get_json(force=True, silent=True) or {}
    raw = str(body.get("raw_json", "")).strip()
    if not raw:
        return jsonify({"error": "请粘贴 CineLoom 剧本 JSON"}), 400
    try:
        proj = extract_json_object(raw)
        if not isinstance(proj.get("scenes"), list) or not proj["scenes"]:
            raise ValueError("JSON 中缺少非空的 scenes 数组")
        saved_svgs = sanitize_and_save_generated_svgs(proj)
        proj.pop("generated_svgs", None)
        return jsonify(
            {
                "project": proj,
                "saved_svgs": saved_svgs,
                "silhouettes": list_available_silhouettes(),
            }
        )
    except Exception as exc:
        return jsonify({"error": f"JSON 解析失败: {exc}"}), 400


@app.route("/api/director-prompt", methods=["POST"])
def api_director_prompt():
    body = request.get_json(force=True, silent=True) or {}
    topic = str(body.get("topic", "")).strip()
    if not topic:
        return jsonify({"error": "请输入主题、人物或名言"}), 400
    style_note = str(body.get("style_note", "")).strip()
    mode = str(body.get("mode", "v11_atlas")).strip() or "v11_atlas"
    opener_style = str(body.get("opener_style", "hook_slam")).strip() or "hook_slam"
    sys_p, usr_p = build_director_prompt(topic=topic, style_note=style_note, mode=mode, opener_style=opener_style)
    return jsonify({"prompt": f"{sys_p}\n\n---\n\n{usr_p}", "mode": mode})


@app.route("/api/generate-script", methods=["POST"])
def api_generate_script():
    body = request.get_json(force=True, silent=True) or {}
    topic = str(body.get("topic", "")).strip()
    if not topic:
        return jsonify({"error": "请输入要创作的主题或人物"}), 400
    try:
        res = generate_project_with_llm(
            topic=topic,
            style_note=str(body.get("style_note", "")).strip(),
            api_key=str(body.get("api_key", "")).strip(),
            base_url=str(body.get("base_url", "")).strip(),
            model=str(body.get("model", "")).strip(),
            save_preset=True,
            mode=str(body.get("mode", "v11_atlas")).strip() or "v11_atlas",
            opener_style=str(body.get("opener_style", "hook_slam")).strip() or "hook_slam",
        )
        return jsonify(
            {
                "ok": True,
                "project": res["project"],
                "saved_svgs": res["saved_svgs"],
                "model_used": res["model_used"],
                "silhouettes": list_available_silhouettes(),
                "presets": _load_presets(),
            }
        )
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/api/upload-silhouette", methods=["POST"])
def api_upload_silhouette():
    if "file" not in request.files:
        return jsonify({"error": "未收到文件"}), 400
    f = request.files["file"]
    ext = Path(f.filename or "").suffix.lower()
    if ext not in (".svg", ".png", ".webp", ".jpg", ".jpeg"):
        return jsonify({"error": "剪影素材支持 .svg / .png / .webp / .jpg / .jpeg"}), 400
    stem = _safe_stem(f.filename or "", "silhouette")
    want_silhouettize = str(request.form.get("silhouettize", "0")).strip() in ("1", "true", "yes")
    cutout_mode = str(request.form.get("mode", "silhouette")).strip().lower()

    if ext in (".jpg", ".jpeg") or (ext in (".png", ".webp") and want_silhouettize):
        tmp = SILHOUETTES_DIR / f"_tmp_{uuid.uuid4().hex[:6]}_{stem}{ext}"
        f.save(str(tmp))
        try:
            dest = SILHOUETTES_DIR / f"{stem}.png"
            conv = convert_image_to_asset(tmp, out_path=dest, mode=cutout_mode)
            return jsonify(
                {
                    "ok": True,
                    "asset_id": conv["asset_id"],
                    "cutout_method": conv["method"],
                    "silhouettes": list_available_silhouettes(),
                }
            )
        finally:
            try:
                tmp.unlink()
            except OSError:
                pass

    dest = SILHOUETTES_DIR / f"{stem}{ext}"
    f.save(str(dest))
    return jsonify({"ok": True, "asset_id": f"silhouettes/{dest.name}", "silhouettes": list_available_silhouettes()})


@app.route("/api/import-character", methods=["POST"])
def api_import_character():
    if "file" not in request.files:
        return jsonify({"error": "未收到角色参考图"}), 400
    f = request.files["file"]
    ext = Path(f.filename or "").suffix.lower()
    if ext not in (".png", ".jpg", ".jpeg", ".webp"):
        return jsonify({"error": "角色导入支持 .png / .jpg / .jpeg / .webp"}), 400
    stem = _safe_stem(request.form.get("name") or (f.filename or ""), "character")
    num_colors = max(2, min(6, int(request.form.get("colors", "3") or 3)))
    posterize = str(request.form.get("posterize_anime", "0")).strip() in ("1", "true", "yes")
    bust_crop = str(request.form.get("bust_crop", "0")).strip() in ("1", "true", "yes")

    tmp = CHARACTERS_DIR / f"_tmp_{uuid.uuid4().hex[:6]}_{stem}{ext}"
    f.save(str(tmp))
    try:
        dest = CHARACTERS_DIR / f"{stem}.svg"
        conv = convert_image_to_character_svg(
            tmp,
            out_path=dest,
            num_colors=num_colors,
            character_name=stem,
            posterize_anime=posterize,
            bust_crop=bust_crop,
        )
        conv["characters"] = list_available_characters()
        return jsonify(conv)
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400
    finally:
        try:
            tmp.unlink()
        except OSError:
            pass


@app.route("/api/upload-sfx", methods=["POST"])
def api_upload_sfx():
    if "file" not in request.files:
        return jsonify({"error": "未收到音效文件"}), 400
    f = request.files["file"]
    ext = Path(f.filename or "").suffix.lower()
    if ext not in (".wav", ".mp3", ".flac", ".m4a", ".ogg"):
        return jsonify({"error": "Foley 环境采样支持 .wav / .mp3 / .flac / .m4a / .ogg"}), 400
    slot = str(request.form.get("slot", "")).strip()
    stem = _safe_stem(slot or (f.filename or ""), "custom_sfx")
    dest = SFX_DIR / f"{stem}{ext}"
    f.save(str(dest))
    return jsonify({"ok": True, "sfx_id": stem, "sfx_files": list_available_sfx(ensure_builtin=False)})


@app.route("/api/upload-voice", methods=["POST"])
def api_upload_voice():
    if "file" not in request.files:
        return jsonify({"error": "未收到配音文件"}), 400
    f = request.files["file"]
    ext = Path(f.filename or "").suffix.lower()
    if ext not in (".mp3", ".wav", ".m4a", ".flac", ".aac"):
        return jsonify({"error": "外置干声支持 .mp3 / .wav / .m4a / .flac / .aac"}), 400
    stem = _safe_stem(f.filename or "", "voice")
    dest = VOICE_UPLOAD_DIR / f"{stem}{ext}"
    f.save(str(dest))
    return jsonify({"ok": True, "voice_file": dest.name, "uploaded_voices": _list_uploaded_voices()})


def _peaks_source(params):
    keys = [key for key in ("bgm_id", "voice_id", "path") if key in params]
    if len(keys) != 1:
        raise ValueError
    key = keys[0]
    name = params[key]
    if not isinstance(name, str) or not name or ":" in name or "\x00" in name:
        raise ValueError
    parts = name.replace("\\", "/").split("/")
    if any(p in ("", ".", "..") or p.endswith((" ", ".")) for p in parts):
        raise ValueError
    if key == "path":
        root = OUTPUT_DIR
        if parts[0] in ("output", "episodes"):
            if parts.pop(0) == "episodes":
                root = BASE_DIR / "episodes"
    else:
        if len(parts) != 1:
            raise ValueError
        root = BGM_DIR if key == "bgm_id" else VOICE_UPLOAD_DIR
    root = root.resolve()
    path = root.joinpath(*parts).resolve(strict=True)
    if (not path.is_relative_to(root) or not path.is_file()
            or path.suffix.lower() not in {".wav", ".mp3", ".flac", ".m4a", ".aac"}):
        raise ValueError
    return path


@app.route("/api/audio-peaks", methods=["GET", "POST"])
def api_audio_peaks():
    params = request.args if request.method == "GET" else request.get_json(silent=True)
    try:
        if not isinstance(params, dict):
            raise ValueError
        path = _peaks_source(params)
        bins = int(params.get("bins", 480))
    except (ValueError, TypeError, OverflowError, OSError, RuntimeError):
        return jsonify(ok=False, error="音频来源、路径或 bins 无效"), 400
    try:
        return jsonify(ok=True, **audio_peaks(path, bins))
    except (ValueError, OSError, EOFError, wave.Error, subprocess.SubprocessError):
        return jsonify(ok=False, error="无法解码音频"), 422


def _uploaded_track(name):
    if not isinstance(name, str) or not name or Path(name).name != name:
        return None
    path = BGM_DIR / name
    if path.suffix.lower() not in {".mp3", ".wav", ".flac", ".m4a", ".aac"}:
        return None
    if path.is_symlink() or not path.is_file():
        return None
    return path


@app.get("/api/bgm/<name>")
def api_bgm(name):
    path = _uploaded_track(name)
    if path is None:
        return jsonify({"error": "找不到已上传的配乐"}), 404
    return send_file(path, conditional=True)


@app.post("/api/analyze_bgm")
@app.post("/api/detect_beats")
def api_detect_beats():
    body = request.get_json(silent=True) or {}
    if not isinstance(body, dict):
        return jsonify({"error": "需要 JSON 对象"}), 400
    target = body.get("target_dur", 35.0)
    if type(target) not in (int, float) or not 0 < target < float("inf"):
        return jsonify({"error": "target_dur 必须是正有限秒数"}), 400
    path = _uploaded_track(body.get("bgm_id"))
    if path is None:
        return jsonify({"error": "请先上传或选择本地配乐"}), 400
    try:
        info = detect_audio_beats(path, target_duration_sec=target)
    except Exception:
        return jsonify({"error": "无法分析该音频，请检查文件格式"}), 422
    return jsonify(info)


@app.route("/api/upload-bgm", methods=["POST"])
def api_upload_bgm():
    if "file" not in request.files:
        return jsonify({"error": "未收到文件"}), 400
    f = request.files["file"]
    ext = Path(f.filename or "").suffix.lower()
    audio_exts = (".mp3", ".wav", ".m4a", ".aac", ".flac")
    video_exts = (".mp4", ".mov", ".mkv")
    if ext not in audio_exts + video_exts:
        return jsonify({"error": "支持 .mp3/.wav/.flac/.m4a/.aac 或 .mp4/.mov/.mkv 自动提音"}), 400
    stem = _safe_stem(f.filename or "", "custom_bgm")
    if ext in video_exts:
        tmp = BGM_DIR / f"_tmp_{stem}{ext}"
        f.save(str(tmp))
        try:
            out_wav = BGM_DIR / f"{stem}_extracted.wav"
            extract_audio_from_video(tmp, out_wav)
        finally:
            try:
                tmp.unlink()
            except OSError:
                pass
        return jsonify({"ok": True, "bgm_id": out_wav.name, "extracted": True, "bgms": list_available_bgms()})
    dest = BGM_DIR / f"{stem}{ext}"
    f.save(str(dest))
    return jsonify({"ok": True, "bgm_id": dest.name, "extracted": False, "bgms": list_available_bgms()})


@app.route("/api/render", methods=["POST"])
def api_render():
    body = request.get_json(force=True, silent=True) or {}
    try:
        motion = _motion_options(body)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    project = body.get("project")
    if not project or not project.get("scenes"):
        return jsonify({"error": "缺少有效剧本 scenes 数据"}), 400

    job_id = uuid.uuid4().hex[:10]
    JOBS[job_id] = {
        "status": "running",
        "progress": 2,
        "message": f"启动 CineLoom {APP_VERSION} 并行渲染…",
        "result": None,
        "error": None,
    }

    custom_voice_name = str(body.get("custom_audio", "")).strip()
    custom_audio_path = (VOICE_UPLOAD_DIR / custom_voice_name) if custom_voice_name else None
    if custom_audio_path and not custom_audio_path.exists():
        custom_audio_path = None

    def _worker():
        def _cb(pct: int, msg: str):
            JOBS[job_id]["progress"] = pct
            JOBS[job_id]["message"] = msg

        try:
            res = run_cineloom_pipeline(
                project=project,
                voice=str(body.get("voice", "zh-CN-XiaoxiaoNeural")),
                rate=str(body.get("rate", "+14%")),
                tts_provider=str(body.get("tts_provider", "auto")),
                doubao_speaker=str(body.get("speaker", "susu_female")),
                custom_audio=custom_audio_path,
                align_mode=str(body.get("align_mode", "auto")),
                custom_bgm=str(body.get("bgm_id", "soundscape")),
                bgm_start_sec=float(body.get("bgm_start", 0.0)),
                bgm_volume=float(body.get("bgm_volume", 0.24)),
                **motion,
                aspect=str(body.get("aspect", "16:9")),
                workers=int(body.get("workers", 0)),
                render_mode=body.get("render_mode", "balanced"),
                backend="gpu" if body.get("render_mode") == "fast" else "chromium",
                render_video=not bool(body.get("cover_only", False)),
                render_cover=True,
                use_cache=bool(body.get("use_cache", True)),
                only_scenes=str(body.get("only_scenes", "")).strip() or None,
                duck_bgm=bool(body.get("duck_bgm", True)),
                normalize_loudness=bool(body.get("normalize_loudness", True)),
                export_pack=bool(body.get("export_pack", True)),
                web_copy=bool(body.get("web_copy", False)),
                web_copy_mb=float(body.get("web_copy_mb", 45.0)),
                progress_cb=_cb,
            )
            JOBS[job_id]["status"] = "done"
            JOBS[job_id]["progress"] = 100
            JOBS[job_id]["result"] = _serialize_result(res)
        except Exception as exc:
            JOBS[job_id]["status"] = "error"
            JOBS[job_id]["error"] = str(exc)

    threading.Thread(target=_worker, daemon=True).start()
    return jsonify({"job_id": job_id})


@app.route("/api/batch-render", methods=["POST"])
def api_batch_render():
    """P2-3 批量队列 + Series Kit 系列母版后台任务入口。"""
    body = request.get_json(force=True, silent=True) or {}
    try:
        motion = _motion_options(body)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    preset_names = body.get("presets") or []
    script_paths: List[Path] = []
    for name in preset_names:
        cand = (PRESETS_DIR / Path(str(name)).name).resolve()
        if str(cand).startswith(str(PRESETS_DIR.resolve())) and cand.exists():
            script_paths.append(cand)
    if not script_paths:
        return jsonify({"error": "未找到有效的批量剧本文件"}), 400

    job_id = uuid.uuid4().hex[:10]
    JOBS[job_id] = {
        "status": "running",
        "progress": 2,
        "message": f"启动 {len(script_paths)} 期系列批量队列…",
        "result": None,
        "error": None,
    }
    kit = body.get("series_kit") or {}

    def _batch_worker():
        def _cb(pct: int, msg: str):
            JOBS[job_id]["progress"] = pct
            JOBS[job_id]["message"] = msg

        try:
            rep = run_batch_queue(
                script_paths=script_paths,
                series_kit=kit,
                aspect=str(kit.get("aspect") or body.get("aspect", "both")),
                tts_provider=str(body.get("tts_provider", "auto")),
                voice=str(body.get("voice", "zh-CN-XiaoxiaoNeural")),
                rate=str(body.get("rate", "+14%")),
                align_mode=str(body.get("align_mode", "auto")),
                custom_bgm=str(body.get("bgm_id", "soundscape")),
                bgm_volume=float(body.get("bgm_volume", 0.24)),
                **motion,
                use_cache=True,
                progress_cb=_cb,
            )
            JOBS[job_id]["status"] = "done"
            JOBS[job_id]["progress"] = 100
            JOBS[job_id]["result"] = rep
        except Exception as exc:
            JOBS[job_id]["status"] = "error"
            JOBS[job_id]["error"] = str(exc)

    threading.Thread(target=_batch_worker, daemon=True).start()
    return jsonify({"job_id": job_id})


@app.route("/api/jobs/<job_id>")
def api_job_status(job_id: str):
    job = JOBS.get(job_id)
    if not job:
        return jsonify({"error": "任务不存在"}), 404
    return jsonify(job)


@app.route("/api/history")
def api_history():
    items = []
    if OUTPUT_DIR.exists():
        for folder in sorted(OUTPUT_DIR.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
            manifest = folder / "manifest.json"
            if manifest.exists():
                try:
                    items.append(_serialize_result(json.loads(manifest.read_text(encoding="utf-8"))))
                except Exception:
                    pass
    return jsonify({"history": items[:20]})


@app.route("/api/open-folder", methods=["POST"])
def api_open_folder():
    body = request.get_json(force=True, silent=True) or {}
    run_id = str(body.get("run_id", "")).strip()
    target = (OUTPUT_DIR / run_id).resolve() if run_id else OUTPUT_DIR.resolve()
    if not str(target).startswith(str(OUTPUT_DIR.resolve())) or not target.exists():
        return jsonify({"error": "目录不存在"}), 400
    opened = open_path_in_file_manager(target)
    return jsonify({"ok": True, "opened": opened, "path": str(target)})


@app.route("/files/<path:rel_path>")
def serve_output_file(rel_path: str):
    full = (OUTPUT_DIR / rel_path).resolve()
    if not str(full).startswith(str(OUTPUT_DIR.resolve())) or not full.exists():
        return jsonify({"error": "文件不存在"}), 404
    return send_file(str(full))


@app.route("/assets/<path:rel_path>")
def serve_asset_file(rel_path: str):
    full = (ASSETS_DIR / rel_path).resolve()
    if not str(full).startswith(str(ASSETS_DIR.resolve())) or not full.exists():
        return jsonify({"error": "素材不存在"}), 404
    return send_file(str(full))


def main():
    port = get_port()
    url = f"http://127.0.0.1:{port}"
    print(f"\n  ✦ CineLoom · 影织 {APP_VERSION} 导演台已启动: {url}\n  ✦ 按 Ctrl+C 停止服务\n")
    if os.getenv("NO_BROWSER", "0") != "1":
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    app.run(host="127.0.0.1", port=port, debug=False)


if __name__ == "__main__":
    main()
