"""CineLoom · 影织 V5.0 — 半程序化 2.5D 多画幅电影动画 Web 导演台后端（Flask）。"""

from __future__ import annotations

import json
import os
import re
import threading
import uuid
import webbrowser
from pathlib import Path
from typing import Any, Dict, List

from flask import Flask, jsonify, request, send_file, send_from_directory

from src.audio.soundscape import extract_audio_from_video, list_available_bgms, list_available_sfx
from src.config import (
    ALIGN_MODES,
    APP_VERSION,
    ASSETS_DIR,
    BGM_DIR,
    CAMERA_PRESETS_META,
    CLASSIC_SCENE_IDS,
    EDGE_VOICES,
    MOOD_OPTIONS,
    OUTPUT_DIR,
    PRESETS_DIR,
    SEED_AUDIO_STYLES,
    SFX_DIR,
    SILHOUETTES_DIR,
    SKY_PRESETS_META,
    VOICE_UPLOAD_DIR,
    WEB_DIR,
    get_llm_config,
    get_port,
)
from src.engine.cover_builder import build_vertical_cover_html
from src.engine.generator import (
    build_director_prompt,
    extract_json_object,
    generate_project_with_llm,
    sanitize_and_save_generated_svgs,
)
from src.engine.pipeline import run_cineloom_pipeline
from src.engine.stage_builder import build_master_stage_html, list_available_silhouettes
from src.engine.timeline import build_preview_timeline
from src.renderer.browser import open_path_in_file_manager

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
        "aspect": res.get("aspect", "16:9"),
        "scene_count": res.get("scene_count", 0),
        "provider_used": res.get("provider_used", ""),
        "align_method": res.get("align_method", ""),
        "align_detail": res.get("align_detail", ""),
        "video_url": to_url(res.get("video_path", "")),
        "video_16x9_url": to_url(res.get("video_16x9_path", "")),
        "video_9x16_url": to_url(res.get("video_9x16_path", "")),
        "cover_url": to_url(res.get("cover_path", "")),
        "timeline": res.get("timeline", []),
    }


@app.route("/")
def index():
    return send_from_directory(str(WEB_DIR), "index.html")


@app.route("/api/meta")
def api_meta():
    llm_cfg = get_llm_config()
    return jsonify(
        {
            "version": APP_VERSION,
            "presets": _load_presets(),
            "silhouettes": list_available_silhouettes(),
            "voices": EDGE_VOICES,
            "seed_styles": [{"id": k, "name": k} for k in SEED_AUDIO_STYLES],
            "align_modes": ALIGN_MODES,
            "sky_presets": SKY_PRESETS_META,
            "camera_presets": CAMERA_PRESETS_META,
            "moods": MOOD_OPTIONS,
            "classic_scenes": CLASSIC_SCENE_IDS,
            "bgms": list_available_bgms(),
            "sfx_files": list_available_sfx(),
            "uploaded_voices": _list_uploaded_voices(),
            "llm_configured": bool(llm_cfg["api_key"]),
            "llm_model": llm_cfg["model"],
        }
    )


@app.route("/api/preview-stage", methods=["POST"])
def api_preview_stage():
    body = request.get_json(force=True, silent=True) or {}
    project = body.get("project") or {}
    aspect = str(body.get("aspect", "16:9"))
    if not project.get("scenes"):
        return jsonify({"error": "剧本中缺少 scenes"}), 400
    total_dur, timed_scenes, subtitles = build_preview_timeline(project)
    stage_html = build_master_stage_html(project, timed_scenes, subtitles, total_dur, fps=30, aspect=aspect)
    return jsonify(
        {
            "html": stage_html,
            "aspect": "9:16" if aspect == "9:16" else "16:9",
            "total_dur": round(total_dur, 2),
            "scenes": [
                {
                    "index": s.index,
                    "chapter": s.chapter,
                    "start": round(s.start_sec, 3),
                    "end": round(s.end_sec, 3),
                }
                for s in timed_scenes
            ],
        }
    )


@app.route("/api/preview-cover", methods=["POST"])
def api_preview_cover():
    body = request.get_json(force=True, silent=True) or {}
    project = body.get("project") or {}
    return jsonify({"html": build_vertical_cover_html(project)})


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
    sys_p, usr_p = build_director_prompt(topic=topic, style_note=style_note)
    return jsonify({"prompt": f"{sys_p}\n\n---\n\n{usr_p}"})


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
    if ext not in (".svg", ".png", ".webp"):
        return jsonify({"error": "剪影素材仅支持 .svg / .png / .webp（推荐透明底或矢量 SVG）"}), 400
    stem = _safe_stem(f.filename or "", "silhouette")
    dest = SILHOUETTES_DIR / f"{stem}{ext}"
    f.save(str(dest))
    return jsonify({"ok": True, "asset_id": f"silhouettes/{dest.name}", "silhouettes": list_available_silhouettes()})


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
    return jsonify({"ok": True, "sfx_id": stem, "sfx_files": list_available_sfx()})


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
    project = body.get("project")
    if not project or not project.get("scenes"):
        return jsonify({"error": "缺少有效剧本 scenes 数据"}), 400

    job_id = uuid.uuid4().hex[:10]
    JOBS[job_id] = {
        "status": "running",
        "progress": 2,
        "message": "启动 CineLoom V5.0 多画幅并行渲染流水线…",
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
                fps=int(body.get("fps", 30)),
                aspect=str(body.get("aspect", "16:9")),
                workers=int(body.get("workers", 0)),
                render_video=not bool(body.get("cover_only", False)),
                render_cover=True,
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
    print(f"\n  ✦ CineLoom · 影织 V5.0 多画幅导演台已启动: {url}\n  ✦ 按 Ctrl+C 停止服务\n")
    if os.getenv("NO_BROWSER", "0") != "1":
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    app.run(host="127.0.0.1", port=port, debug=False)


if __name__ == "__main__":
    main()
