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
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

import aiohttp
import imageio_ffmpeg

from .browser import find_browser_executable
from .scene_cache import SceneCacheEntry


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
        "[1:a]aformat=channel_layouts=stereo,highpass=f=85,equalizer=f=220:width_type=o:width=1.2:g=2.4,"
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
    duck_bgm: bool = True,
    normalize_loudness: bool = True,
    has_voice: bool = True,
) -> Tuple[str, bool]:
    fade_out_st = max(0.0, total_dur - 1.8)
    master_chain = "loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.95" if normalize_loudness else "alimiter=limit=0.95"

    if not has_voice:
        if soundscape_wav and soundscape_wav.exists() and bgm_volume > 0.001:
            fc = (
                f"[1:a]aformat=channel_layouts=stereo,atrim=start={max(0.0, bgm_start_sec):.2f}:duration={total_dur:.3f},asetpts=PTS-STARTPTS,"
                f"afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out_st:.2f}:d=1.8,volume={max(0.35, min(1.5, bgm_volume * 2.4)):.3f},"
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
                "[v]asplit=2[vmain][vsc];"
                f"[2:a]atrim=start={max(0.0, bgm_start_sec):.2f}:duration={total_dur:.3f},asetpts=PTS-STARTPTS,"
                f"{bgm_eq}afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out_st:.2f}:d=1.8,volume={bgm_volume:.3f}[bgraw];"
                "[bgraw][vsc]sidechaincompress=threshold=0.03:ratio=4:attack=35:release=320:makeup=1[bg];"
                f"[vmain][bg]amix=inputs=2:duration=longest:dropout_transition=2,{master_chain}[aout]"
            )
        else:
            fc = (
                f"{voice_chain};"
                f"[2:a]atrim=start={max(0.0, bgm_start_sec):.2f}:duration={total_dur:.3f},asetpts=PTS-STARTPTS,"
                f"{bgm_eq}afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out_st:.2f}:d=1.8,volume={bgm_volume:.3f}[bg];"
                f"[v][bg]amix=inputs=2:duration=longest:dropout_transition=2,{master_chain}[aout]"
            )
        return fc, True

    return f"{voice_chain};[v]{master_chain}[aout]", False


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
    stage_file = profile / "stage.html"
    stage_file.write_text(stage_html, encoding="utf-8")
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
            stage_file.as_uri(),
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
                await cdp(
                    "Runtime.evaluate",
                    {
                        "expression": "new Promise(r => { const ok = () => typeof window.__renderAt === 'function' && window.__assetsReady; if (ok()) return Promise.resolve(window.__assetsReady).then(() => r(true)); const t = setInterval(() => { if (ok()) { clearInterval(t); Promise.resolve(window.__assetsReady).then(() => r(true)); } }, 20); })",
                        "awaitPromise": True,
                    },
                )
                await cdp("Runtime.evaluate", {"expression": "document.fonts.ready", "awaitPromise": True})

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
) -> Path:
    exe = find_browser_executable()
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    port = _find_free_port()
    profile = out_mp4.parent / f"_cdp_{port}"
    profile.mkdir(parents=True, exist_ok=True)
    stage_file = profile / "stage.html"
    stage_file.write_text(stage_html, encoding="utf-8")
    log_path = out_mp4.parent / f"_ff_{port}.log"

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
    )
    ff_cmd = [
        ffmpeg_exe, "-y",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(fps), "-i", "pipe:0",
    ]
    if has_voice and voice_audio:
        ff_cmd.extend(["-i", str(voice_audio)])
    if has_bgm and soundscape_wav:
        ff_cmd.extend(["-i", str(soundscape_wav)])
    ff_cmd.extend([
        "-filter_complex", fc,
        "-map", "0:v", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k", "-movflags", "+faststart", "-t", f"{total_dur:.3f}",
        str(out_mp4),
    ])

    browser = subprocess.Popen(
        [
            exe, "--headless=new", "--disable-gpu", "--no-sandbox", "--disable-dev-shm-usage",
            "--hide-scrollbars", f"--remote-debugging-port={port}", f"--user-data-dir={profile}",
            f"--window-size={width},{height}", stage_file.as_uri(),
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
                await cdp(
                    "Runtime.evaluate",
                    {
                        "expression": "new Promise(r => { const ok = () => typeof window.__renderAt === 'function' && window.__assetsReady; if (ok()) return Promise.resolve(window.__assetsReady).then(() => r(true)); const t = setInterval(() => { if (ok()) { clearInterval(t); Promise.resolve(window.__assetsReady).then(() => r(true)); } }, 20); })",
                        "awaitPromise": True,
                    },
                )
                await cdp("Runtime.evaluate", {"expression": "document.fonts.ready", "awaitPromise": True})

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
    )
    merge_cmd = [
        ffmpeg_exe, "-y",
        "-f", "concat", "-safe", "0", "-i", str(concat_list),
    ]
    if has_voice and voice_audio:
        merge_cmd.extend(["-i", str(voice_audio)])
    if has_bgm and soundscape_wav:
        merge_cmd.extend(["-i", str(soundscape_wav)])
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
) -> Path:
    """按分幕级内容哈希命中缓存：仅并行渲染未命中或显式指定重渲的分幕，再无损拼接混音。"""
    exe = find_browser_executable()
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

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
        if progress_cb and (snap % step_report == 0 or snap >= total_frames):
            progress_cb(
                min(snap, total_frames),
                total_frames,
                f"增量渲染 ({len(hits)} 幕复用缓存 · {snap}/{total_frames} 帧)",
            )

    def _render_entry(wi: int, entry: SceneCacheEntry) -> Path:
        entry.cache_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_mp4 = entry.cache_path.with_suffix(f".tmp_{_find_free_port()}.mp4")
        try:
            asyncio.run(
                _render_frame_slice_to_video_only(
                    worker_id=wi,
                    stage_html=stage_html,
                    frame_start=entry.start_frame,
                    frame_end=entry.end_frame,
                    fps=fps,
                    width=width,
                    height=height,
                    jpeg_quality=jpeg_quality,
                    out_chunk_mp4=tmp_mp4,
                    ffmpeg_exe=ffmpeg_exe,
                    browser_exe=exe,
                    on_tick=_on_tick,
                )
            )
            os.replace(tmp_mp4, entry.cache_path)
            return entry.cache_path
        finally:
            if tmp_mp4.exists():
                try:
                    tmp_mp4.unlink()
                except OSError:
                    pass

    if misses:
        pool_workers = max(1, min(workers, len(misses)))
        with ThreadPoolExecutor(max_workers=pool_workers) as pool:
            futs = [pool.submit(_render_entry, wi, ent) for wi, ent in enumerate(misses)]
            for fut in futs:
                fut.result()

    if cache_stats is not None:
        cache_stats.update(
            {
                "enabled": True,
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
) -> Path:
    """同步入口：支持分幕增量缓存重渲、N 路并行分片渲染 + 侧链闪避与 -14 LUFS 响度标准化输出 MP4。"""
    total_frames = max(int(fps), int(round(total_dur * fps)))
    eff_workers = resolve_worker_count(workers, total_frames)

    if scene_cache_entries:
        return _render_scene_cached_sync(
            stage_html=stage_html,
            scene_entries=scene_cache_entries,
            force_scenes=force_scenes or set(),
            total_dur=total_dur,
            total_frames=total_frames,
            workers=max(1, eff_workers),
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
            duck_bgm=duck_bgm,
            normalize_loudness=normalize_loudness,
            progress_cb=progress_cb,
            cache_stats=cache_stats,
        )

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
            duck_bgm=duck_bgm,
            normalize_loudness=normalize_loudness,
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
        duck_bgm=duck_bgm,
        normalize_loudness=normalize_loudness,
    )
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()
