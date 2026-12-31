"""极速分幕关键帧自检快拍器（供 Agent Skill --snapshot 视觉自检与人类快速审片使用）。

无需等待整段 TTS 和上千帧 MP4 压制：
只需单个无头浏览器进程、约 3~5 秒即可拍出全片每一幕的关键帧（支持 16:9 / 9:16 / both）与 3:4 封面，
让 Agent 通过多模态看图工具自行审查构图、字幕遮挡、剪影位置与竖屏安全区后再决定是否全片压制。
"""

from __future__ import annotations

import asyncio
import base64
import json
import shutil
import socket
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

import aiohttp
from PIL import Image

from ..config import ASPECT_DIMENSIONS, OUTPUT_DIR
from ..engine.cover_builder import build_vertical_cover_html, build_horizontal_cover_html, mobile_proof
from ..engine.stage_builder import build_master_stage_html
from ..engine.timeline import build_preview_timeline
from .browser import find_browser_executable, render_html_to_png


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


async def _capture_shots_async(
    stage_html: str,
    width: int,
    height: int,
    shots: List[Tuple[float, Path]],
    max_edge: int = 1280,
    fps: int = 30,
    review_rows: list | None = None,
) -> List[Path]:
    exe = find_browser_executable()
    port = _free_port()
    tmp_profile = Path(tempfile.mkdtemp(prefix="cineloom_snap_"))
    stage_file = tmp_profile / "stage.html"
    stage_file.write_text(stage_html, encoding="utf-8")

    browser = subprocess.Popen(
        [
            exe,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--hide-scrollbars",
            f"--remote-debugging-port={port}",
            f"--user-data-dir={tmp_profile}",
            f"--window-size={width},{height}",
            stage_file.as_uri(),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    saved: List[Path] = []
    try:
        async with aiohttp.ClientSession() as session:
            ws_url = None
            for _ in range(70):
                try:
                    async with session.get(f"http://127.0.0.1:{port}/json", timeout=aiohttp.ClientTimeout(total=1.5)) as r:
                        for tab in await r.json():
                            if tab.get("type") == "page" and tab.get("webSocketDebuggerUrl"):
                                ws_url = tab["webSocketDebuggerUrl"]
                                break
                    if ws_url:
                        break
                except Exception:
                    await asyncio.sleep(0.15)
            if not ws_url:
                raise RuntimeError("无头浏览器 CDP 快拍端口连接超时")

            async with session.ws_connect(ws_url, max_msg_size=64 * 1024 * 1024) as ws:
                mid = 0

                async def cdp(method: str, params: dict | None = None) -> dict:
                    nonlocal mid
                    mid += 1
                    cur = mid
                    await ws.send_json({"id": cur, "method": method, "params": params or {}})
                    while True:
                        msg = await ws.receive_json()
                        if msg.get("id") == cur:
                            if "error" in msg:
                                raise RuntimeError(f"CDP {method} 失败: {msg['error']}")
                            result = msg.get("result", {})
                            if "exceptionDetails" in result:
                                raise RuntimeError(f"CDP {method}: {result['exceptionDetails']}")
                            return result

                await cdp(
                    "Emulation.setDeviceMetricsOverride",
                    {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": False},
                )
                await cdp(
                    "Runtime.evaluate",
                    {
                        "expression": "new Promise((r, reject) => { const ok = () => typeof window.__renderAt === 'function' && window.__assetsReady; if (ok()) return Promise.resolve(window.__assetsReady).then(() => r(true), reject); const t = setInterval(() => { if (ok()) { clearInterval(t); Promise.resolve(window.__assetsReady).then(() => r(true), reject); } }, 20); })",
                        "awaitPromise": True,
                    },
                )
                await cdp("Runtime.evaluate", {"expression": "document.fonts.ready", "awaitPromise": True})

                if review_rows is not None:
                    await cdp("Runtime.evaluate", {"expression": "window.__reviewBounds = []"})
                for index, (t_sec, out_jpg) in enumerate(shots):
                    fi = int(round(t_sec * fps))
                    await cdp("Runtime.evaluate", {"expression": f"window.__reviewInk=[];window.__renderAt({t_sec}, {fi})"})
                    if review_rows is not None:
                        bounds = await cdp("Runtime.evaluate", {"expression": "window.__reviewBounds", "returnByValue": True})
                        review_rows[index]["occlusion"] = bounds["result"]["value"]
                        ink = await cdp("Runtime.evaluate", {"expression": "window.__reviewInk", "returnByValue": True})
                        review_rows[index]["ink"] = ink["result"]["value"]
                    res = await cdp("Page.captureScreenshot", {"format": "jpeg", "quality": 90})
                    raw = base64.b64decode(res["data"])
                    out_jpg.parent.mkdir(parents=True, exist_ok=True)
                    tmp_raw = out_jpg.with_suffix(".raw.jpg")
                    tmp_raw.write_bytes(raw)
                    with Image.open(tmp_raw) as im:
                        im = im.convert("RGB")
                        scale = min(1.0, max_edge / max(im.width, im.height))
                        if scale < 1.0:
                            im = im.resize((int(im.width * scale), int(im.height * scale)), Image.Resampling.LANCZOS)
                        im.save(out_jpg, "JPEG", quality=88, optimize=True)
                    tmp_raw.unlink(missing_ok=True)
                    saved.append(out_jpg.resolve())
        return saved
    finally:
        browser.terminate()
        try:
            browser.wait(timeout=4)
        except Exception:
            browser.kill()
        shutil.rmtree(tmp_profile, ignore_errors=True)


def render_project_snapshots(
    project: Dict[str, Any],
    aspect: str = "16:9",
    out_dir: Path | None = None,
    sample_progress: float = 0.56,
    include_cover: bool = True,
    scene: str | None = None,
    fps: int = 30,
    shutter_angle: float | None = None,
    shutter_samples: int | None = None,
    debug_motion: bool = False,
    review: bool = False,
) -> Dict[str, Any]:
    """
    秒级导出全片各幕关键帧 + 3:4 封面，供视觉审查与构图微调。
    aspect 支持 "16:9" | "9:16" | "both"。
    """
    target_dir = out_dir or (OUTPUT_DIR / "_snapshots")
    target_dir.mkdir(parents=True, exist_ok=True)

    total_dur, scenes, subs = build_preview_timeline(project)
    selected = None
    if scene is not None:
        try:
            selected = {int(token) - 1 for token in scene.replace("，", ",").split(",")}
            if min(selected) < 0 or max(selected) >= len(scenes):
                raise ValueError
        except ValueError:
            raise ValueError(f"--scene 需要 1 到 {len(scenes)} 的幕号，多个用逗号分隔") from None
    aspects = ["16:9", "9:16"] if aspect == "both" else (["9:16"] if aspect == "9:16" else ["16:9"])

    if review:
        from ..engine.director_review import review_project
        report = review_project(project, aspect, scenes)
    frames_out: Dict[str, List[Dict[str, Any]]] = {}
    for asp in aspects:
        w, h = ASPECT_DIMENSIONS[asp]
        tag = "16x9" if asp == "16:9" else "9x16"
        stage_html = build_master_stage_html(project, scenes, subs, total_dur, fps=fps, aspect=asp,
                                             shutter_angle=shutter_angle, shutter_samples=shutter_samples,
                                             debug_motion=debug_motion)
        shot_specs: List[Tuple[float, Path]] = []
        meta_rows: List[Dict[str, Any]] = []

        for sc in scenes:
            if selected is not None and sc.index not in selected:
                continue
            if review:
                points = [p for p in report["shots"] if p["scene_index"] == sc.index]
                for i, point in enumerate(points, 1):
                    path = target_dir / f"review_{sc.index+1:02d}_{i:02d}_{tag}.jpg"
                    shot_specs.append((point["time_sec"], path))
                    meta_rows.append({**point, "path": str(path.resolve())})
                continue
            t_pick = sc.start_sec + (sc.end_sec - sc.start_sec) * max(0.1, min(0.9, sample_progress))
            jpg_p = target_dir / f"scene_{sc.index + 1:02d}_{tag}.jpg"
            shot_specs.append((t_pick, jpg_p))
            meta_rows.append(
                {
                    "scene_index": sc.index,
                    "chapter": sc.chapter,
                    "time_sec": round(t_pick, 2),
                    "path": str(jpg_p.resolve()),
                }
            )

        options = {"review_rows": meta_rows} if review else {}
        asyncio.run(_capture_shots_async(stage_html, w, h, shot_specs, fps=fps, **options))
        if review:
            for row in meta_rows:
                for message in row.get("ink", []):
                    report["issues"].append({"scene_index": row["scene_index"], "time_sec": row["time_sec"],
                                             "code": "ink", "message": f"{asp} {message}"})
                for target in row["occlusion"]:
                    report["issues"].append({"scene_index": row["scene_index"], "time_sec": row["time_sec"],
                                             "code": "occlusion", "message": f"{asp} 字幕可能遮住 {target}"})
        frames_out[asp] = meta_rows

    mobile_path = wide_path = cover_path = ""
    if include_cover and selected is None:
        cov_png = target_dir / "cover_3x4.png"
        render_html_to_png(build_vertical_cover_html(project), cov_png, 1080, 1440)
        cover_path = str(cov_png.resolve())
        if (project.get("cover") or {}).get("theme") == "impact_atlas":
            wide = target_dir / "cover_16x9.png"
            render_html_to_png(build_horizontal_cover_html(project), wide, 1920, 1080)
            wide_path = str(wide.resolve())
            mobile_path = mobile_proof(wide, cov_png)

    extra = {}
    if review:
        path = target_dir / "review.json"
        if selected is not None:
            report["issues"] = [it for it in report["issues"] if it["scene_index"] in selected]
            report["shots"] = [it for it in report["shots"] if it["scene_index"] in selected]
        extra = {"review_path": str(path.resolve()), "issues": report["issues"]}
        path.write_text(json.dumps({**report, "frames": frames_out}, ensure_ascii=False, indent=2), encoding="utf8")
    return {
        **extra,
        "snapshot_dir": str(target_dir.resolve()),
        "est_duration_sec": round(total_dur, 2),
        "scene_count": len(scenes),
        "cover_16x9_path": wide_path, "cover_mobile_path": mobile_path,
        "cover_path": cover_path,
        "frames": frames_out,
    }
