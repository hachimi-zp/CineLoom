"""Chromium CDP 确定性逐帧驱动 + FFmpeg 1080p 压制与演播室级混音管道。"""

from __future__ import annotations

import asyncio
import base64
import json
import shutil
import socket
import subprocess
import urllib.request
from pathlib import Path
from typing import Callable, Optional

import aiohttp
import imageio_ffmpeg

from .browser import find_browser_executable


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _build_ffmpeg_command(
    ffmpeg_exe: str,
    fps: int,
    total_dur: float,
    voice_audio: Path,
    soundscape_wav: Path | None,
    out_mp4: Path,
    bgm_volume: float,
    bgm_start_sec: float,
) -> list[str]:
    fade_out_st = max(0.0, total_dur - 1.8)
    # 演播室级人声链：去低频嗡声 + 温暖胸腔 + 清晰唇齿 + 柔顺压限
    voice_chain = (
        "[1:a]highpass=f=85,equalizer=f=220:width_type=o:width=1.2:g=2.4,"
        "equalizer=f=3200:width_type=o:width=1.1:g=1.6,"
        "acompressor=threshold=-18dB:ratio=2.4:attack=12:release=140,"
        "volume=1.15[v]"
    )

    if soundscape_wav and soundscape_wav.exists() and bgm_volume > 0.001:
        # 对外部自定义歌曲温和挖出 1.8kHz 中频人声槽，避免与旁白打架
        bgm_eq = (
            "highpass=f=50,equalizer=f=1800:width_type=o:width=1.4:g=-4.0,"
            if soundscape_wav.name != "soundscape.wav"
            else ""
        )
        fc = (
            f"{voice_chain};"
            f"[2:a]atrim=start={max(0.0, bgm_start_sec):.2f}:duration={total_dur:.3f},asetpts=PTS-STARTPTS,"
            f"{bgm_eq}afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out_st:.2f}:d=1.8,volume={bgm_volume:.3f}[bg];"
            "[v][bg]amix=inputs=2:duration=longest:dropout_transition=2,alimiter=limit=0.95[aout]"
        )
        return [
            ffmpeg_exe,
            "-y",
            "-f", "image2pipe",
            "-vcodec", "mjpeg",
            "-framerate", str(fps),
            "-i", "pipe:0",
            "-i", str(voice_audio),
            "-i", str(soundscape_wav),
            "-filter_complex", fc,
            "-map", "0:v",
            "-map", "[aout]",
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-crf", "18",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "192k",
            "-movflags", "+faststart",
            "-t", f"{total_dur:.3f}",
            str(out_mp4),
        ]

    fc = f"{voice_chain},alimiter=limit=0.95[aout]"
    return [
        ffmpeg_exe,
        "-y",
        "-f", "image2pipe",
        "-vcodec", "mjpeg",
        "-framerate", str(fps),
        "-i", "pipe:0",
        "-i", str(voice_audio),
        "-filter_complex", fc,
        "-map", "0:v",
        "-map", "[aout]",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",
        "-t", f"{total_dur:.3f}",
        str(out_mp4),
    ]


async def _render_stage_to_mp4_async(
    stage_html: str,
    total_dur: float,
    voice_audio: Path,
    soundscape_wav: Path | None,
    out_mp4: Path,
    fps: int = 30,
    bgm_volume: float = 0.22,
    bgm_start_sec: float = 0.0,
    width: int = 1920,
    height: int = 1080,
    jpeg_quality: int = 90,
    progress_cb: Optional[Callable[[int, int, str], None]] = None,
) -> Path:
    exe = find_browser_executable()
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    port = _find_free_port()
    profile = out_mp4.parent / f"_cdp_{port}"
    profile.mkdir(parents=True, exist_ok=True)
    log_path = out_mp4.parent / f"_ff_{port}.log"

    total_frames = max(int(fps), int(round(total_dur * fps)))
    ff_cmd = _build_ffmpeg_command(
        ffmpeg_exe=ffmpeg_exe,
        fps=fps,
        total_dur=total_dur,
        voice_audio=voice_audio,
        soundscape_wav=soundscape_wav,
        out_mp4=out_mp4,
        bgm_volume=bgm_volume,
        bgm_start_sec=bgm_start_sec,
    )

    browser = subprocess.Popen(
        [
            exe,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--hide-scrollbars",
            f"--remote-debugging-port={port}",
            f"--user-data-dir={profile}",
            f"--window-size={width},{height}",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    log_f = open(log_path, "wb")
    ff = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log_f)

    try:
        ws_url = None
        for _ in range(60):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/json", timeout=1) as r:
                    for tab in json.loads(r.read().decode("utf-8")):
                        if tab.get("type") == "page" and tab.get("webSocketDebuggerUrl"):
                            ws_url = tab["webSocketDebuggerUrl"]
                            break
                if ws_url:
                    break
            except Exception:
                await asyncio.sleep(0.15)

        if not ws_url:
            raise RuntimeError("无头浏览器 CDP 调试端口连接超时")

        async with aiohttp.ClientSession() as session:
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
                            return msg.get("result", {})

                await cdp(
                    "Emulation.setDeviceMetricsOverride",
                    {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": False},
                )
                fid = (await cdp("Page.getFrameTree"))["frameTree"]["frame"]["id"]
                await cdp("Page.setDocumentContent", {"frameId": fid, "html": stage_html})
                await cdp("Runtime.evaluate", {"expression": "document.fonts.ready", "awaitPromise": True})
                # 等待所有外部 SVG / PNG 剪影素材解码与着色缓存就绪
                await cdp(
                    "Runtime.evaluate",
                    {"expression": "window.__assetsReady || Promise.resolve()", "awaitPromise": True},
                )

                for fi in range(total_frames):
                    t_sec = fi / fps
                    await cdp("Runtime.evaluate", {"expression": f"window.__renderAt({t_sec:.4f}, {fi})"})
                    shot = await cdp("Page.captureScreenshot", {"format": "jpeg", "quality": jpeg_quality})
                    assert ff.stdin is not None
                    ff.stdin.write(base64.b64decode(shot["data"]))
                    if progress_cb and ((fi + 1) % max(15, fps * 2) == 0 or fi + 1 == total_frames):
                        progress_cb(fi + 1, total_frames, f"1080p 活场景渲染 ({fi + 1}/{total_frames} 帧)")

        if ff.stdin:
            ff.stdin.close()
        ret = ff.wait(timeout=240)
        log_f.close()
        if ret != 0 or not out_mp4.exists():
            err_tail = log_path.read_text(encoding="utf-8", errors="ignore")[-800:]
            raise RuntimeError(f"FFmpeg 压制失败 (code={ret}): {err_tail}")
        return out_mp4
    finally:
        try:
            log_f.close()
        except Exception:
            pass
        if ff.poll() is None:
            ff.terminate()
        browser.terminate()
        try:
            browser.wait(timeout=4)
        except Exception:
            browser.kill()
        shutil.rmtree(profile, ignore_errors=True)
        try:
            log_path.unlink()
        except OSError:
            pass


def render_stage_to_mp4(
    stage_html: str,
    total_dur: float,
    voice_audio: Path,
    soundscape_wav: Path | None,
    out_mp4: Path,
    fps: int = 30,
    bgm_volume: float = 0.22,
    bgm_start_sec: float = 0.0,
    width: int = 1920,
    height: int = 1080,
    jpeg_quality: int = 90,
    progress_cb: Optional[Callable[[int, int, str], None]] = None,
) -> Path:
    """同步入口：把完整舞台 HTML 渲染并合成为 1080p MP4。"""
    coro = _render_stage_to_mp4_async(
        stage_html=stage_html,
        total_dur=total_dur,
        voice_audio=voice_audio,
        soundscape_wav=soundscape_wav,
        out_mp4=out_mp4,
        fps=fps,
        bgm_volume=bgm_volume,
        bgm_start_sec=bgm_start_sec,
        width=width,
        height=height,
        jpeg_quality=jpeg_quality,
        progress_cb=progress_cb,
    )
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()
