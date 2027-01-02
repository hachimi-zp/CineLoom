"""Chromium CDP 多进程分片并行渲染 + FFmpeg 演播室级混音与金句空间混响管道。

核心能力：
- 当 workers > 1 时，自动将总帧数切分为多个连续时间分片，并行启动多个独立无头浏览器进程渲染，
  最后用 FFmpeg `-c:v copy` 无损拼合并一次性完成音频混音；
- 分幕缓存按帧数分配任务，每个工作线程在同一浏览器内连续渲染多幕。
- 支持 `quote_ranges`：在名言原句/金句时间区间自动叠加克制的空间大厅混响，与常规解说拉开声学层次。
"""

from __future__ import annotations

import asyncio
from contextvars import copy_context
import base64
import logging
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple
from uuid import uuid4

import aiohttp
import imageio_ffmpeg

from . import performance
from .browser import find_browser_executable
from .scene_cache import SceneCacheEntry


def _resource_limit(cpu: int) -> int:
    """Sample once per export. Leave headroom for the editor and OS."""
    cap = min(4, max(1, cpu // 2))
    try:
        import psutil
        available = psutil.virtual_memory().available // (1024 * 1024)
        busy = psutil.cpu_percent(interval=0.1)
    except (ImportError, OSError, NotImplementedError):
        return cap
    memory_slots = max(1, (available - 512) // 640)
    cpu_slots = max(1, round(cpu * (100 - busy) / 150))
    return min(cap, memory_slots, cpu_slots)


def resolve_worker_count(workers: int | None = None, total_frames: int = 0) -> int:
    if workers is None or workers <= 0:
        cpu = os.cpu_count() or 2
        auto_w = _resource_limit(cpu)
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
        "[1:a]aformat=channel_layouts=stereo,highpass=f=85,equalizer=f=220:width_type=o:width=1.2:g=2.0,"
        "equalizer=f=3200:width_type=o:width=1.2:g=-0.8,equalizer=f=6500:width_type=o:width=1.5:g=-1.2,"
        "acompressor=threshold=-18dB:ratio=2.2:attack=14:release=160,"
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
    duck_bgm: bool = True,
    normalize_loudness: bool = True,
    has_voice: bool = True,
    has_micro_sfx: bool = False,
) -> Tuple[str, bool]:
    fade_out_st = max(0.0, total_dur - 1.8)
    master_chain = "loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.95" if normalize_loudness else "alimiter=limit=0.95"

    if has_micro_sfx:
        # Mix after voice-driven ducking, before the single master limiter.
        music = bool(soundscape_wav and soundscape_wav.exists() and bgm_volume > .001)
        if not has_voice and not music:
            return f"[1:a]volume=0.75,{master_chain}[aout]", False
        index = 1 + int(has_voice) + int(music)
        master_chain = (
            f"anull[bed];[{index}:a]volume=0.38[fx];"
            f"[bed][fx]amix=inputs=2:duration=longest:normalize=0,{master_chain}"
        )
    if not has_voice:
        if soundscape_wav and soundscape_wav.exists() and bgm_volume > 0.001:
            fc = (
                f"[1:a]aformat=channel_layouts=stereo,atrim=start={max(0.0, bgm_start_sec):.2f}:duration={total_dur:.3f},asetpts=PTS-STARTPTS,"
                f"afade=t=in:st=0:d=0.12,afade=t=out:st={fade_out_st:.2f}:d=1.8,volume={max(0.35, min(1.5, bgm_volume * 2.4)):.3f},"
                f"{master_chain}[aout]"
            )
            return fc, True
        return f"anullsrc=channel_layout=stereo:sample_rate=48000,atrim=duration={total_dur:.3f}[aout]", False

    voice_chain = _build_voice_filter_chain(quote_ranges)

    if soundscape_wav and soundscape_wav.exists() and bgm_volume > 0.001:
        bgm_eq = (
            "highpass=f=50,equalizer=f=1800:width_type=o:width=1.4:g=-4.0,"
            if soundscape_wav.name != "soundscape.wav"
            else ""
        )
        if duck_bgm:
            fc = (
                f"{voice_chain};"
                f"[v]apad=whole_dur={total_dur:.4f},asplit=2[vmain][vsc];"
                f"[2:a]atrim=start={max(0.0, bgm_start_sec):.2f}:duration={total_dur:.3f},asetpts=PTS-STARTPTS,"
                f"{bgm_eq}afade=t=in:st=0:d=0.12,afade=t=out:st={fade_out_st:.2f}:d=1.8,volume={bgm_volume:.3f}[bgraw];"
                "[bgraw][vsc]sidechaincompress=threshold=0.055:ratio=2.4:attack=25:release=180:makeup=1[bg];"
                f"[vmain][bg]amix=inputs=2:duration=longest:dropout_transition=2,{master_chain}[aout]"
            )
        else:
            fc = (
                f"{voice_chain};"
                f"[2:a]atrim=start={max(0.0, bgm_start_sec):.2f}:duration={total_dur:.3f},asetpts=PTS-STARTPTS,"
                f"{bgm_eq}afade=t=in:st=0:d=0.12,afade=t=out:st={fade_out_st:.2f}:d=1.8,volume={bgm_volume:.3f}[bg];"
                f"[v][bg]amix=inputs=2:duration=longest:dropout_transition=2,{master_chain}[aout]"
            )
        return fc, True

    return f"{voice_chain};[v]{master_chain}[aout]", False


_GPU_FALLBACK_DISABLED = False
_ENCODERS = {
    "h264_nvenc": ["-preset", "p4", "-rc", "vbr", "-cq", "19", "-b:v", "0"],
    "h264_amf": ["-quality", "balanced", "-rc", "cqp", "-qp_i", "22", "-qp_p", "22"],
    "h264_qsv": ["-global_quality", "19"],
    "h264_videotoolbox": ["-q:v", "68"],
    "libx264": ["-preset", "veryfast", "-crf", "18"],
}


def _encoder_args(name: str) -> List[str]:
    return ["-c:v", name, *_ENCODERS[name], "-pix_fmt", "yuv420p"]


@lru_cache(maxsize=32)
def _probe_encoder(ffmpeg_exe: str, preference: str) -> str:
    if preference in ("0", "off", "false", "cpu", "libx264"):
        return "libx264"
    try:
        listing = subprocess.run(
            [ffmpeg_exe, "-hide_banner", "-encoders"], capture_output=True,
            timeout=10, check=True,
        ).stdout.split()
    except (OSError, subprocess.SubprocessError):
        return "libx264"
    for name in _ENCODERS:
        if name == "libx264" or preference not in ("auto", name) or name.encode() not in listing:
            continue
        try:
            result = subprocess.run([
                ffmpeg_exe, "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=256x256:r=30:d=0.1",
                "-vframes", "2", *_encoder_args(name), "-g", "30", "-video_track_timescale", "15360",
                "-f", "mp4", "-movflags", "frag_keyframe+empty_moov", "-",
            ], capture_output=True, timeout=12)
            if result.returncode == 0 and result.stdout:
                return name
        except (OSError, subprocess.SubprocessError):
            continue
    return "libx264"


def detect_video_encoder(ffmpeg_exe: str, *, atlas_only: bool = False) -> Tuple[str, List[str]]:
    preference = os.environ.get("CINELOOM_HWENC", "auto").strip().lower()
    if (preference == "auto" and atlas_only and sys.platform == "darwin"
            and _resolve_gpu_preference() != "off" and os.environ.get("CINELOOM_CANVAS_JPEG") != "0"):
        preference = "webcodecs"
    if preference == "webcodecs":
        return preference, ["-c:v", "copy"]
    name = _probe_encoder(ffmpeg_exe, preference)
    return name, _encoder_args(name)


def _resolve_gpu_preference() -> str:
    value = os.environ.get("CINELOOM_GPU", "auto").strip().lower()
    if value in ("1", "true", "on"):
        return "on"
    if value in ("0", "false", "off"):
        return "off"
    return "auto"


def _build_browser_launch_cmd(browser_exe, port, profile, width, height, stage_uri, use_gpu: bool | str) -> List[str]:
    flags = [] if use_gpu else ["--disable-gpu"]
    if os.name == "nt" and use_gpu:
        flags.extend(["--use-angle=d3d11", "--enable-accelerated-2d-canvas"])
    if os.name == "nt":
        # Concurrent D3D11 screenshot readbacks can stall for seconds with Graphite.
        flags.append("--disable-features=SkiaGraphite" if use_gpu else "--run-all-compositor-stages-before-draw")
        flags.extend(["--disable-frame-rate-limit", "--disable-gpu-vsync"])
    return [
        browser_exe, "--headless=new", *flags,
        "--no-sandbox", "--disable-dev-shm-usage", "--hide-scrollbars",
        f"--remote-debugging-port={port}", f"--user-data-dir={profile}",
        f"--window-size={width},{height}", stage_uri,
    ]


def partition_scene_entries(entries: Sequence[SceneCacheEntry], workers: int) -> List[List[SceneCacheEntry]]:
    buckets: List[List[SceneCacheEntry]] = [[] for _ in range(min(len(entries), max(1, workers)))]
    loads = [0] * len(buckets)
    for entry in sorted(entries, key=lambda e: -e.frame_count):
        i = min(range(len(buckets)), key=lambda j: (loads[j], len(buckets[j])))
        buckets[i].append(entry)
        loads[i] += entry.frame_count
    return buckets


class _EncodeError(RuntimeError):
    pass


class _HardwareEncodeError(_EncodeError):
    pass


def _stop_process(proc):
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=4)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


async def _capture_frame(cdp, fi, fps, quality):
    # Keep one render call per frame. A null value means the stage needs DOM compositing.
    expr = f"(window.__renderAt({fi}/{fps}, {fi}),null)"
    if os.environ.get("CINELOOM_CANVAS_JPEG", "1") != "0":
        expr = f"window.__atlasJPEG ? window.__atlasJPEG({fi}/{fps},{fi},{quality}) : {expr}"
    result = await cdp("Runtime.evaluate", {"expression": expr, "returnByValue": True})
    data = result.get("result", {}).get("value")
    if not data:
        shot = await cdp("Page.captureScreenshot", {
            "format": "jpeg", "quality": quality, "optimizeForSpeed": True,
        })
        data = shot.get("data")
    if not data:
        raise RuntimeError("Empty CDP screenshot")
    return data


async def _capture_avc(cdp, start, end, first, last):
    flags = f"{str(first).lower()},{str(last).lower()}"
    try:
        result = await cdp("Runtime.evaluate", {
            "expression": f"window.__encodeAtlas({start},{end},{flags})",
            "returnByValue": True, "awaitPromise": True,
        })
        value = result["result"]["value"]
        if not value:
            raise ValueError("empty AVC batch")
        return value
    except (RuntimeError, ValueError, KeyError, TypeError, asyncio.TimeoutError) as exc:
        raise _HardwareEncodeError(f"WebCodecs: {exc}") from exc


async def _encode_scene(cdp, entry, fps, jpeg_quality, ffmpeg_exe, encoder, on_tick):
    entry.cache_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_mp4 = entry.cache_path.with_suffix(f".tmp_{uuid4().hex}.mp4")
    direct = encoder == "webcodecs"
    cmd = [
        ffmpeg_exe, "-y", "-f", "h264", "-r", str(fps), "-i", "pipe:0",
        "-c:v", "copy", "-video_track_timescale", "15360", str(tmp_mp4),
    ] if direct else [
        ffmpeg_exe, "-y", "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(fps),
        # MJPEG is full range. Convert the samples as well as the H.264 range flag.
        "-i", "pipe:0", "-vf", "scale=in_range=full:out_range=tv", "-color_range", "tv",
        *_encoder_args(encoder), "-g", str(fps),
        "-video_track_timescale", "15360", str(tmp_mp4),
    ]
    if performance.background() and not direct:
        cmd[2:2] = ["-threads", "2", "-filter_threads", "2"]
    if performance.background() and encoder == "libx264":
        cmd[-1:-1] = ["-threads", "2"]
    error = _EncodeError if encoder == "libx264" else _HardwareEncodeError
    try:
        with tempfile.TemporaryFile() as log:
            try:
                ff = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log)
            except OSError as exc:
                raise error(f"FFmpeg {encoder}: {exc}") from exc
            if performance.background():
                performance.lower_priority(ff)
            assert ff.stdin is not None

            def write_frame(data):
                try:
                    ff.stdin.write(base64.b64decode(data))
                except OSError as exc:
                    raise error(f"FFmpeg {encoder}: {exc}") from exc

            async def finish_write(task):
                try:
                    await asyncio.wait_for(asyncio.shield(task), timeout=60)
                except asyncio.TimeoutError as exc:
                    raise error(f"FFmpeg {encoder} pipe timed out") from exc

            pending = None
            try:
                # At most one write overlaps the next capture. Never reorder pipe writes.
                batch = 8 if direct else 1
                for fi in range(entry.start_frame, entry.end_frame, batch):
                    end = min(fi + batch, entry.end_frame)
                    if direct:
                        data = await _capture_avc(cdp, fi, end, fi == entry.start_frame, end == entry.end_frame)
                    else:
                        data = await _capture_frame(cdp, fi, fps, jpeg_quality)
                    if pending is not None:
                        await finish_write(pending)
                    pending = asyncio.create_task(asyncio.to_thread(write_frame, data))
                    on_tick(end - fi)
                if pending is not None:
                    await finish_write(pending)
                try:
                    ff.stdin.close()
                    status = ff.wait(timeout=240)
                except (OSError, subprocess.TimeoutExpired) as exc:
                    raise error(f"FFmpeg {encoder}: {exc}") from exc
                if status or not tmp_mp4.exists() or not tmp_mp4.stat().st_size:
                    log.seek(0)
                    raise error(f"FFmpeg {encoder}: {log.read()[-800:].decode(errors='replace')}")
            finally:
                _stop_process(ff)
                if pending is not None:
                    await asyncio.gather(pending, return_exceptions=True)
                try:
                    ff.stdin.close()
                except OSError:
                    pass
        os.replace(tmp_mp4, entry.cache_path)
    finally:
        tmp_mp4.unlink(missing_ok=True)


async def _browser_session(worker_id, stage_html, width, height, browser_exe, use_gpu, render):
    port = _find_free_port()
    profile = Path(tempfile.mkdtemp(prefix=f"_cdp_w{worker_id}_"))
    browser = None
    try:
        stage_file = profile / "stage.html"
        stage_file.write_text(stage_html, encoding="utf-8")
        browser = subprocess.Popen(
            _build_browser_launch_cmd(browser_exe, port, profile, width, height, stage_file.as_uri(), use_gpu),
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        if performance.background():
            performance.lower_priority(browser)
        async with aiohttp.ClientSession() as session:
            ws_url = None
            for _ in range(70):
                if browser.poll() is not None:
                    break
                try:
                    async with session.get(f"http://127.0.0.1:{port}/json", timeout=aiohttp.ClientTimeout(total=1.5)) as r:
                        tabs = await r.json()
                        for tab in tabs:
                            # Wait for file navigation instead of binding to a transient blank context.
                            if (tab.get("type") == "page" and tab.get("url", "").startswith("file:")
                                    and tab.get("webSocketDebuggerUrl")):
                                ws_url = tab["webSocketDebuggerUrl"]
                                break
                    if ws_url:
                        break
                except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
                    pass
                await asyncio.sleep(0.1)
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
                        msg = await ws.receive_json(timeout=60)
                        if msg.get("id") == cur:
                            if "error" in msg:
                                raise RuntimeError(f"Worker #{worker_id} CDP {method} 失败: {msg['error']}")
                            result = msg.get("result", {})
                            if "exceptionDetails" in result:
                                raise RuntimeError(f"CDP {method}: {result['exceptionDetails']}")
                            return result

                # The stage uses design pixels. Rasterize the whole viewport at
                # preview density instead of cropping its bottom and right edges.
                from ..config import ASPECT_DIMENSIONS, RENDER_PROFILES
                w, h = ASPECT_DIMENSIONS["16:9" if width > height else "9:16"]
                if width*h != height*w or min(width,height) not in {p[0] for p in RENDER_PROFILES.values()}:
                    w, h = width, height
                await cdp(
                    "Emulation.setDeviceMetricsOverride",
                    {"width": w, "height": h, "deviceScaleFactor": width/w, "mobile": False},
                )
                await cdp(
                    "Runtime.evaluate",
                    {
                        "expression": "new Promise((r, reject) => { const ok = () => typeof window.__renderAt === 'function' && window.__assetsReady; if (ok()) return Promise.resolve(window.__assetsReady).then(() => r(true), reject); const t = setInterval(() => { if (ok()) { clearInterval(t); Promise.resolve(window.__assetsReady).then(() => r(true), reject); } }, 20); })",
                        "awaitPromise": True,
                    },
                )
                await cdp("Runtime.evaluate", {"expression": "document.fonts.ready", "awaitPromise": True})
                adaptive = os.environ.get("CINELOOM_ADAPTIVE_BLUR", "1") != "0"
                await cdp("Runtime.evaluate", {
                    "expression": f"window.__configureExport?.({width},{height},{str(adaptive).lower()})"
                })
                if performance.background():
                    performance.lower_browser_children(browser)
                await performance.record_adapter(session, port, worker_id, use_gpu)
                await render(cdp)
                if os.environ.get("CINELOOM_RENDER_STATS") == "1":
                    metrics = await cdp("Runtime.evaluate", {
                        "expression": "window.__exportStats", "returnByValue": True,
                    })
                    print(f"Render worker {worker_id}: {metrics['result'].get('value')}")
                # Let Chromium release profile locks before removing its directory.
                try:
                    await ws.send_json({"id": mid + 1, "method": "Browser.close"})
                    browser.wait(timeout=1)
                except (OSError, RuntimeError, aiohttp.ClientError, subprocess.TimeoutExpired):
                    pass
    finally:
        if browser is not None:
            _stop_process(browser)
        shutil.rmtree(profile, ignore_errors=True)


async def _render_scene_batch_in_browser(
    worker_id, stage_html, entries, fps, width, height, jpeg_quality,
    ffmpeg_exe, browser_exe, on_tick, encoder, workers=1,
):
    global _GPU_FALLBACK_DISABLED
    preference = _resolve_gpu_preference()
    use_gpu = preference != "off" and not _GPU_FALLBACK_DISABLED
    if performance.background() or (performance.active_job.get() or {}).get("canvas_fallback"):
        use_gpu = False
    completed = reported = 0

    async def render(cdp):
        nonlocal completed, reported
        for entry in entries[completed:]:
            current = 0

            def tick(inc):
                nonlocal current, reported
                current += inc
                if current > reported:
                    on_tick(current - reported)
                    reported = current

            await _encode_scene(cdp, entry, fps, jpeg_quality, ffmpeg_exe, encoder, tick)
            completed += 1
            reported = 0

    try:
        await _browser_session(worker_id, stage_html, width, height, browser_exe, use_gpu, render)
    except _EncodeError:
        raise
    except (RuntimeError, aiohttp.ClientError, asyncio.TimeoutError, TypeError, ValueError, KeyError, OSError) as exc:
        if not use_gpu:
            raise
        # An unrelated web export must not inherit this job's driver failure.
        job = performance.active_job.get()
        if job is None:
            _GPU_FALLBACK_DISABLED = True
        else:
            job["canvas_fallback"] = str(exc)[:300]
        logging.warning("Worker %s: %s failed, resuming in software: %s", worker_id, "GPU" if use_gpu is True else use_gpu, exc)
        await _browser_session(worker_id, stage_html, width, height, browser_exe, False, render)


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
    encoder: str = "",
    workers: int = 1,
) -> Path:
    entry = SceneCacheEntry(worker_id, "", frame_start, frame_end, "", out_chunk_mp4)
    await _render_scene_batch_in_browser(
        worker_id, stage_html, [entry], fps, width, height, jpeg_quality,
        ffmpeg_exe, browser_exe, on_tick, encoder or detect_video_encoder(ffmpeg_exe)[0], workers,
    )
    return out_chunk_mp4


def _render_parallel_sync(
    stage_html: str,
    total_dur: float,
    total_frames: int,
    workers: int,
    voice_audio: Path | None,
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
    duck_bgm: bool = True,
    normalize_loudness: bool = True,
    encoder: str = "",
    micro_sfx_wav: Path | None = None,
    frame_offset: int = 0,
) -> Path:
    exe = find_browser_executable()
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    encoder = encoder or detect_video_encoder(ffmpeg_exe)[0]
    chunk_dir = out_mp4.parent / f"_chunks_{_find_free_port()}"
    chunk_dir.mkdir(parents=True, exist_ok=True)

    base_len = total_frames // workers
    rem = total_frames % workers
    slices: List[Tuple[int, int]] = []
    cur = frame_offset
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
        if progress_cb and (snap % step_report < inc or snap == total_frames):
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
                encoder=encoder, workers=workers,
            )
        )

    try:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = [pool.submit(copy_context().run, _run_worker, wi, s, e) for wi, (s, e) in enumerate(slices)]
            chunk_paths = [fut.result() for fut in futures]

        return _concat_and_mix_chunks(
            chunk_paths=chunk_paths,
            total_dur=total_dur,
            voice_audio=voice_audio,
            soundscape_wav=soundscape_wav,
            out_mp4=out_mp4,
            bgm_volume=bgm_volume,
            bgm_start_sec=bgm_start_sec,
            quote_ranges=quote_ranges,
            duck_bgm=duck_bgm,
            normalize_loudness=normalize_loudness,
            micro_sfx_wav=micro_sfx_wav,
            work_dir=chunk_dir,
            ffmpeg_exe=ffmpeg_exe,
        )
    finally:
        shutil.rmtree(chunk_dir, ignore_errors=True)


def _concat_and_mix_chunks(
    chunk_paths: Sequence[Path],
    total_dur: float,
    voice_audio: Path | None,
    soundscape_wav: Path | None,
    out_mp4: Path,
    bgm_volume: float,
    bgm_start_sec: float,
    quote_ranges: Sequence[Tuple[float, float]],
    duck_bgm: bool,
    normalize_loudness: bool,
    work_dir: Path,
    ffmpeg_exe: str,
    micro_sfx_wav: Path | None = None,
) -> Path:
    concat_list = work_dir / f"concat_{_find_free_port()}.txt"
    concat_lines = [f"file '{str(p.resolve()).replace(chr(92), '/')}'" for p in chunk_paths]
    concat_list.write_text("\n".join(concat_lines), encoding="utf-8")

    has_voice = bool(voice_audio and voice_audio.exists())
    fc, has_bgm = _build_audio_filter_complex(
        total_dur,
        soundscape_wav,
        bgm_volume,
        bgm_start_sec,
        quote_ranges,
        duck_bgm=duck_bgm,
        normalize_loudness=normalize_loudness,
        has_voice=has_voice,
        has_micro_sfx=micro_sfx_wav is not None,
    )
    merge_cmd = [
        ffmpeg_exe, "-y",
        "-f", "concat", "-safe", "0", "-i", str(concat_list),
    ]
    if has_voice and voice_audio:
        merge_cmd.extend(["-i", str(voice_audio)])
    if has_bgm and soundscape_wav:
        merge_cmd.extend(["-i", str(soundscape_wav)])
    if micro_sfx_wav is not None:
        merge_cmd.extend(["-i", str(micro_sfx_wav)])
    merge_cmd.extend([
        "-filter_complex", fc,
        "-map", "0:v", "-map", "[aout]",
        "-c:v", "copy",
        "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
        "-movflags", "+faststart",
        "-t", f"{total_dur:.3f}",
        str(out_mp4),
    ])
    try:
        res = subprocess.run(merge_cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
        if res.returncode != 0 or not out_mp4.exists():
            raise RuntimeError(f"FFmpeg 分片合并混音失败: {res.stderr[-800:]}")
        return out_mp4
    finally:
        try:
            concat_list.unlink()
        except OSError:
            pass


def _render_scene_cached_sync(
    stage_html: str,
    scene_entries: Sequence[SceneCacheEntry],
    force_scenes: Set[int],
    total_dur: float,
    total_frames: int,
    workers: int,
    voice_audio: Path | None,
    soundscape_wav: Path | None,
    out_mp4: Path,
    fps: int,
    bgm_volume: float,
    bgm_start_sec: float,
    width: int,
    height: int,
    jpeg_quality: int,
    quote_ranges: Sequence[Tuple[float, float]],
    duck_bgm: bool,
    normalize_loudness: bool,
    progress_cb: Optional[Callable[[int, int, str], None]],
    cache_stats: Optional[Dict[str, Any]],
    micro_sfx_wav: Path | None = None,
) -> Path:
    """按分幕级内容哈希命中缓存：仅并行渲染未命中或显式指定重渲的分幕，再无损拼接混音。"""
    exe = find_browser_executable()
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

    encoder = scene_entries[0].video_encoder
    if any(e.video_encoder != encoder for e in scene_entries):
        raise ValueError("Mixed video encoders in scene cache")

    hits: List[SceneCacheEntry] = []
    misses: List[SceneCacheEntry] = []
    for entry in scene_entries:
        is_hit = (
            entry.scene_index not in force_scenes
            and entry.cache_path.exists()
            and entry.cache_path.stat().st_size > 1024
        )
        if is_hit:
            hits.append(entry)
        else:
            misses.append(entry)

    cached_frames = sum(e.frame_count for e in hits)
    done_frames = cached_frames
    lock = threading.Lock()
    step_report = max(12, total_frames // 20)

    if progress_cb and hits:
        progress_cb(
            done_frames,
            total_frames,
            f"缓存命中 {len(hits)}/{len(scene_entries)} 幕，仅重渲 {len(misses)} 幕",
        )

    def _on_tick(inc: int) -> None:
        nonlocal done_frames
        with lock:
            done_frames += inc
            snap = done_frames
        if progress_cb and (snap % step_report < inc or snap >= total_frames):
            progress_cb(
                min(snap, total_frames),
                total_frames,
                f"增量渲染 ({len(hits)} 幕复用缓存 · {snap}/{total_frames} 帧)",
            )

    job = performance.active_job.get()
    if job is not None:
        job["workers"] = min(len(misses), workers)
    if misses:
        batches = partition_scene_entries(misses, workers)

        def run_batch(wi, batch):
            asyncio.run(_render_scene_batch_in_browser(
                wi, stage_html, batch, fps, width, height, jpeg_quality,
                ffmpeg_exe, exe, _on_tick, encoder, len(batches),
            ))

        with ThreadPoolExecutor(max_workers=len(batches)) as pool:
            futures = [pool.submit(copy_context().run, run_batch, i, batch) for i, batch in enumerate(batches)]
            for future in futures:
                future.result()

    if cache_stats is not None:
        cache_stats.update(
            {
                "enabled": True,
                "video_encoder": encoder,
                "total_scenes": len(scene_entries),
                "cache_hits": len(hits),
                "cache_misses": len(misses),
                "cached_scenes": [e.scene_index + 1 for e in hits],
                "rendered_scenes": [e.scene_index + 1 for e in misses],
            }
        )

    ordered_chunks = [e.cache_path for e in scene_entries]
    return _concat_and_mix_chunks(
        chunk_paths=ordered_chunks,
        total_dur=total_dur,
        voice_audio=voice_audio,
        soundscape_wav=soundscape_wav,
        out_mp4=out_mp4,
        bgm_volume=bgm_volume,
        bgm_start_sec=bgm_start_sec,
        quote_ranges=quote_ranges,
        duck_bgm=duck_bgm,
        normalize_loudness=normalize_loudness,
        micro_sfx_wav=micro_sfx_wav,
        work_dir=out_mp4.parent,
        ffmpeg_exe=ffmpeg_exe,
    )


def render_stage_to_mp4(
    stage_html: str,
    total_dur: float,
    voice_audio: Path | None,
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
    duck_bgm: bool = True,
    normalize_loudness: bool = True,
    scene_cache_entries: Sequence[SceneCacheEntry] | None = None,
    force_scenes: Set[int] | None = None,
    cache_stats: Optional[Dict[str, Any]] = None,
    micro_sfx_wav: Path | None = None,
    video_encoder: str = "",
    frame_offset: int | None = None,
    render_mode: str = "balanced",
    diagnostics: dict | None = None,
) -> Path:
    """同步入口：支持分幕增量缓存重渲、N 路并行分片渲染 + 侧链闪避与 -14 LUFS 响度标准化输出 MP4。"""
    # Absolute seeks keep keyframes and shutter samples on the original clock.
    # Range callers mux a finished soundtrack separately after rendering.
    if frame_offset is not None and (frame_offset < 0 or scene_cache_entries or
                                     voice_audio or soundscape_wav or micro_sfx_wav):
        raise ValueError("frame_offset requires a nonnegative offset and an uncached silent render")
    total_frames = max(1 if frame_offset is not None else int(fps), int(round(total_dur * fps)))
    details = diagnostics if diagnostics is not None else {}
    eff_workers = performance.worker_budget(
        render_mode, workers, resolve_worker_count(workers, total_frames), details)
    details.update(mode=render_mode, workers=eff_workers)
    if scene_cache_entries:
        video_encoder = scene_cache_entries[0].video_encoder
    elif not video_encoder:
        video_encoder = detect_video_encoder(imageio_ffmpeg.get_ffmpeg_exe())[0]
    details["encoder"] = video_encoder

    common = dict(
        stage_html=stage_html, total_dur=total_dur, total_frames=total_frames,
        workers=eff_workers, voice_audio=voice_audio, soundscape_wav=soundscape_wav,
        micro_sfx_wav=micro_sfx_wav,
        out_mp4=out_mp4, fps=fps, bgm_volume=bgm_volume, bgm_start_sec=bgm_start_sec,
        width=width, height=height, jpeg_quality=jpeg_quality, quote_ranges=quote_ranges,
        progress_cb=progress_cb, duck_bgm=duck_bgm, normalize_loudness=normalize_loudness,
    )
    if frame_offset is not None:
        common["frame_offset"] = frame_offset
    token = performance.active_job.set(details)
    try:
        if scene_cache_entries:
            return _render_scene_cached_sync(
                **common, scene_entries=scene_cache_entries,
                force_scenes=force_scenes or set(), cache_stats=cache_stats,
            )
        return _render_parallel_sync(**common, encoder=video_encoder)
    except _HardwareEncodeError as exc:
        # Rebuild the entire stream outside the hardware cache, including any hits.
        logging.warning("Hardware encoding failed, retrying with libx264: %s", exc)
        if cache_stats is not None:
            cache_stats.update(enabled=False, encoder_fallback="libx264")
        details.update(encoder="libx264", encoder_fallback=str(exc)[:300], workers=eff_workers)
        return _render_parallel_sync(**common, encoder="libx264")
    finally:
        performance.active_job.reset(token)
