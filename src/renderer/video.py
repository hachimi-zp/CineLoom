"""Chromium CDP 多进程分片并行渲染 + FFmpeg 演播室级混音与金句空间混响管道。

核心能力：
- 当 workers > 1 时，自动将总帧数切分为多个连续时间分片，并行启动多个独立无头浏览器进程渲染，
  最后用 FFmpeg `-c:v copy` 无损拼合并一次性完成音频混音（3x~4x 渲染提速）；
- 支持 `quote_ranges`：在名言原句/金句时间区间自动叠加克制的空间大厅混响，与常规解说拉开声学层次。
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
import shutil
import socket
import subprocess
import threading
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable, List, Optional, Sequence, Tuple

import aiohttp
import imageio_ffmpeg

from .browser import find_browser_executable


def resolve_worker_count(workers: int | None = None, total_frames: int = 0) -> int:
    if workers is None or workers <= 0:
        cpu = os.cpu_count() or 2
        auto_w = min(4, max(1, cpu // 2))
        # 自动模式下每路至少分摊 90 帧，避免短片被多浏览器冷启动开销抵消
        if total_frames > 0 and total_frames < auto_w * 90:
            return max(1, total_frames // 90)
        return auto_w
    explicit = max(1, min(8, int(workers)))
    if total_frames > 0 and total_frames < explicit * 15:
        return max(1, total_frames // 15)
    return explicit


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _build_voice_filter_chain(quote_ranges: Sequence[Tuple[float, float]] = ()) -> str:
    """构建演播室级人声滤镜链；若存在金句区间，并联叠加克制的空间大厅混响分支。"""
    base = (
        "[1:a]highpass=f=85,equalizer=f=220:width_type=o:width=1.2:g=2.4,"
        "equalizer=f=3200:width_type=o:width=1.1:g=1.6,"
        "acompressor=threshold=-18dB:ratio=2.4:attack=12:release=140,"
        "volume=1.15"
    )
    valid_ranges = [(s, e) for s, e in quote_ranges if e > s + 0.1]
    if not valid_ranges:
        return f"{base}[v]"

    cond = "+".join(f"between(t\\,{s:.3f}\\,{e:.3f})" for s, e in valid_ranges)
    return (
        f"{base},asplit=2[vdry][vwet];"
        f"[vwet]aecho=0.82:0.74:46|94:0.24|0.14,highpass=f=180,"
        f"volume='if(gt({cond}\\,0)\\,0.34\\,0.0)':eval=frame[vq];"
        f"[vdry][vq]amix=inputs=2:duration=first:normalize=0[v]"
    )


def _build_audio_filter_complex(
    total_dur: float,
    soundscape_wav: Path | None,
    bgm_volume: float,
    bgm_start_sec: float,
    quote_ranges: Sequence[Tuple[float, float]] = (),
) -> Tuple[str, bool]:
    fade_out_st = max(0.0, total_dur - 1.8)
    voice_chain = _build_voice_filter_chain(quote_ranges)

    if soundscape_wav and soundscape_wav.exists() and bgm_volume > 0.001:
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
        return fc, True

    return f"{voice_chain},alimiter=limit=0.95[aout]", False


async def _render_frame_slice_to_video_only(
    worker_id: int,
    stage_html: str,
    frame_start: int,
    frame_end: int,
    fps: int,
    width: int,
    height: int,
    jpeg_quality: int,
    out_chunk_mp4: Path,
    ffmpeg_exe: str,
    browser_exe: str,
    on_tick: Callable[[int], None],
) -> Path:
    """单个无头浏览器 Worker：渲染指定帧区间 [frame_start, frame_end) 为无声 MP4 分片。"""
    port = _find_free_port()
    profile = out_chunk_mp4.parent / f"_cdp_w{worker_id}_{port}"
    profile.mkdir(parents=True, exist_ok=True)
    log_path = out_chunk_mp4.parent / f"_ff_w{worker_id}_{port}.log"

    ff_cmd = [
        ffmpeg_exe,
        "-y",
        "-f", "image2pipe",
        "-vcodec", "mjpeg",
        "-framerate", str(fps),
        "-i", "pipe:0",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "18",
        "-pix_fmt", "yuv420p",
        str(out_chunk_mp4),
    ]

    browser = subprocess.Popen(
        [
            browser_exe,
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
        async with aiohttp.ClientSession() as session:
            ws_url = None
            for _ in range(70):
                try:
                    async with session.get(f"http://127.0.0.1:{port}/json", timeout=aiohttp.ClientTimeout(total=1.5)) as r:
                        tabs = await r.json()
                        for tab in tabs:
                            if tab.get("type") == "page" and tab.get("webSocketDebuggerUrl"):
                                ws_url = tab["webSocketDebuggerUrl"]
                                break
                    if ws_url:
                        break
                except Exception:
                    await asyncio.sleep(0.15)
            if not ws_url:
                raise RuntimeError(f"Worker #{worker_id} 无头浏览器 CDP 连接超时")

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
                                raise RuntimeError(f"Worker #{worker_id} CDP {method} 失败: {msg['error']}")
                            return msg.get("result", {})

                await cdp(
                    "Emulation.setDeviceMetricsOverride",
                    {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": False},
                )
                fid = (await cdp("Page.getFrameTree"))["frameTree"]["frame"]["id"]
                await cdp("Page.setDocumentContent", {"frameId": fid, "html": stage_html})
                await cdp("Runtime.evaluate", {"expression": "document.fonts.ready", "awaitPromise": True})
                await cdp(
                    "Runtime.evaluate",
                    {"expression": "window.__assetsReady || Promise.resolve()", "awaitPromise": True},
                )

                for fi in range(frame_start, frame_end):
                    t_sec = fi / fps
                    await cdp("Runtime.evaluate", {"expression": f"window.__renderAt({t_sec:.4f}, {fi})"})
                    shot = await cdp("Page.captureScreenshot", {"format": "jpeg", "quality": jpeg_quality})
                    assert ff.stdin is not None
                    ff.stdin.write(base64.b64decode(shot["data"]))
                    on_tick(1)

        if ff.stdin:
            ff.stdin.close()
        ret = ff.wait(timeout=240)
        log_f.close()
        if ret != 0 or not out_chunk_mp4.exists():
            err_tail = log_path.read_text(encoding="utf-8", errors="ignore")[-600:]
            raise RuntimeError(f"Worker #{worker_id} FFmpeg 分片失败 (code={ret}): {err_tail}")
        return out_chunk_mp4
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


async def _render_single_worker_direct_async(
    stage_html: str,
    total_dur: float,
    total_frames: int,
    voice_audio: Path,
    soundscape_wav: Path | None,
    out_mp4: Path,
    fps: int,
    bgm_volume: float,
    bgm_start_sec: float,
    width: int,
    height: int,
    jpeg_quality: int,
    quote_ranges: Sequence[Tuple[float, float]],
    progress_cb: Optional[Callable[[int, int, str], None]],
) -> Path:
    exe = find_browser_executable()
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    port = _find_free_port()
    profile = out_mp4.parent / f"_cdp_{port}"
    profile.mkdir(parents=True, exist_ok=True)
    log_path = out_mp4.parent / f"_ff_{port}.log"

    fc, has_bgm = _build_audio_filter_complex(total_dur, soundscape_wav, bgm_volume, bgm_start_sec, quote_ranges)
    ff_cmd = [
        ffmpeg_exe, "-y",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(fps), "-i", "pipe:0",
        "-i", str(voice_audio),
    ]
    if has_bgm and soundscape_wav:
        ff_cmd.extend(["-i", str(soundscape_wav)])
    ff_cmd.extend([
        "-filter_complex", fc,
        "-map", "0:v", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", f"{total_dur:.3f}",
        str(out_mp4),
    ])

    browser = subprocess.Popen(
        [
            exe, "--headless=new", "--disable-gpu", "--no-sandbox", "--disable-dev-shm-usage",
            "--hide-scrollbars", f"--remote-debugging-port={port}", f"--user-data-dir={profile}",
            f"--window-size={width},{height}", "about:blank",
        ],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    log_f = open(log_path, "wb")
    ff = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log_f)

    try:
        ws_url = None
        for _ in range(70):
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

                await cdp("Emulation.setDeviceMetricsOverride", {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": False})
                fid = (await cdp("Page.getFrameTree"))["frameTree"]["frame"]["id"]
                await cdp("Page.setDocumentContent", {"frameId": fid, "html": stage_html})
                await cdp("Runtime.evaluate", {"expression": "document.fonts.ready", "awaitPromise": True})
                await cdp("Runtime.evaluate", {"expression": "window.__assetsReady || Promise.resolve()", "awaitPromise": True})

                for fi in range(total_frames):
                    t_sec = fi / fps
                    await cdp("Runtime.evaluate", {"expression": f"window.__renderAt({t_sec:.4f}, {fi})"})
                    shot = await cdp("Page.captureScreenshot", {"format": "jpeg", "quality": jpeg_quality})
                    assert ff.stdin is not None
                    ff.stdin.write(base64.b64decode(shot["data"]))
                    if progress_cb and ((fi + 1) % max(15, fps * 2) == 0 or fi + 1 == total_frames):
                        progress_cb(fi + 1, total_frames, f"{width}x{height} 渲染 ({fi + 1}/{total_frames} 帧)")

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


def _render_parallel_sync(
    stage_html: str,
    total_dur: float,
    total_frames: int,
    workers: int,
    voice_audio: Path,
    soundscape_wav: Path | None,
    out_mp4: Path,
    fps: int,
    bgm_volume: float,
    bgm_start_sec: float,
    width: int,
    height: int,
    jpeg_quality: int,
    quote_ranges: Sequence[Tuple[float, float]],
    progress_cb: Optional[Callable[[int, int, str], None]],
) -> Path:
    exe = find_browser_executable()
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    chunk_dir = out_mp4.parent / f"_chunks_{_find_free_port()}"
    chunk_dir.mkdir(parents=True, exist_ok=True)

    base_len = total_frames // workers
    rem = total_frames % workers
    slices: List[Tuple[int, int]] = []
    cur = 0
    for wi in range(workers):
        length = base_len + (1 if wi < rem else 0)
        slices.append((cur, cur + length))
        cur += length

    done_frames = 0
    lock = threading.Lock()
    step_report = max(15, total_frames // 20)

    def _on_tick(inc: int) -> None:
        nonlocal done_frames
        with lock:
            done_frames += inc
            snap = done_frames
        if progress_cb and (snap % step_report == 0 or snap == total_frames):
            progress_cb(snap, total_frames, f"{workers} 路并行渲染 ({snap}/{total_frames} 帧)")

    def _run_worker(wi: int, s: int, e: int) -> Path:
        return asyncio.run(
            _render_frame_slice_to_video_only(
                worker_id=wi,
                stage_html=stage_html,
                frame_start=s,
                frame_end=e,
                fps=fps,
                width=width,
                height=height,
                jpeg_quality=jpeg_quality,
                out_chunk_mp4=chunk_dir / f"chunk_{wi:02d}.mp4",
                ffmpeg_exe=ffmpeg_exe,
                browser_exe=exe,
                on_tick=_on_tick,
            )
        )

    try:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = [pool.submit(_run_worker, wi, s, e) for wi, (s, e) in enumerate(slices)]
            chunk_paths = [fut.result() for fut in futures]

        concat_list = chunk_dir / "concat.txt"
        concat_lines = [f"file '{str(p.resolve()).replace(chr(92), '/')}'" for p in chunk_paths]
        concat_list.write_text("\n".join(concat_lines), encoding="utf-8")

        fc, has_bgm = _build_audio_filter_complex(total_dur, soundscape_wav, bgm_volume, bgm_start_sec, quote_ranges)
        merge_cmd = [
            ffmpeg_exe, "-y",
            "-f", "concat", "-safe", "0", "-i", str(concat_list),
            "-i", str(voice_audio),
        ]
        if has_bgm and soundscape_wav:
            merge_cmd.extend(["-i", str(soundscape_wav)])
        merge_cmd.extend([
            "-filter_complex", fc,
            "-map", "0:v", "-map", "[aout]",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart",
            "-t", f"{total_dur:.3f}",
            str(out_mp4),
        ])

        res = subprocess.run(merge_cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
        if res.returncode != 0 or not out_mp4.exists():
            raise RuntimeError(f"FFmpeg 并行分片合并混音失败: {res.stderr[-800:]}")
        return out_mp4
    finally:
        shutil.rmtree(chunk_dir, ignore_errors=True)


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
    workers: int | None = None,
    quote_ranges: Sequence[Tuple[float, float]] = (),
    progress_cb: Optional[Callable[[int, int, str], None]] = None,
) -> Path:
    """同步入口：支持单路或 N 路独立线程+浏览器并行分片渲染 + 金句混响混音输出 MP4。"""
    total_frames = max(int(fps), int(round(total_dur * fps)))
    eff_workers = resolve_worker_count(workers, total_frames)

    if eff_workers > 1:
        return _render_parallel_sync(
            stage_html=stage_html,
            total_dur=total_dur,
            total_frames=total_frames,
            workers=eff_workers,
            voice_audio=voice_audio,
            soundscape_wav=soundscape_wav,
            out_mp4=out_mp4,
            fps=fps,
            bgm_volume=bgm_volume,
            bgm_start_sec=bgm_start_sec,
            width=width,
            height=height,
            jpeg_quality=jpeg_quality,
            quote_ranges=quote_ranges,
            progress_cb=progress_cb,
        )

    coro = _render_single_worker_direct_async(
        stage_html=stage_html,
        total_dur=total_dur,
        total_frames=total_frames,
        voice_audio=voice_audio,
        soundscape_wav=soundscape_wav,
        out_mp4=out_mp4,
        fps=fps,
        bgm_volume=bgm_volume,
        bgm_start_sec=bgm_start_sec,
        width=width,
        height=height,
        jpeg_quality=jpeg_quality,
        quote_ranges=quote_ranges,
        progress_cb=progress_cb,
    )
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()
