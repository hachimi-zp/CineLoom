"""Opt-in, fail-closed spatial atlas renderer. ModernGL is an optional dependency."""
from __future__ import annotations

import asyncio
import base64
from bisect import bisect_right
from contextlib import ExitStack, contextmanager
from io import BytesIO
import json
import logging
import math
from pathlib import Path
import subprocess
import tempfile
import time
import zlib

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw

from . import atlas_shaders as shaders, video
from .atlas_math import apply_ease, camera_at, make_projector, moving, shot_pose
from .browser import find_browser_executable


def _context():
    import moderngl
    return moderngl.create_standalone_context(require=330)


def _features(project, scenes):
    if not scenes or project.get("space"):
        return "仅支持纯 atlas_stage 工程"
    if project.get("hud") and not project["hud"].get("minimal"):
        return "尚未验证非精简 HUD"
    for i, sc in enumerate(scenes):
        comp = sc.composition or {}
        a = comp.get("atlas_stage")
        if not a or set(comp)-{"atlas_stage", "post_fx", "force_blur"}:
            return f"第 {i+1} 幕不是纯 atlas_stage 或混用了其他图层"
        if i and (sc.transition or sc.params.get("transition") or project.get("default_transition", "crossfade")) != "none":
            return "尚未适配跨幕转场"
        for fx in (project.get("post_fx"), comp.get("post_fx")):
            if fx and (not isinstance(fx, dict) or set(fx)-{"grain", "vignette"} or float(fx.get("grain", 0)) > .05):
                return "尚未验证复杂 post_fx"
        for name in ("take", "panels", "flight", "edges", "timeline_spines", "dialogue", "headline",
                     "timed_captions", "caption", "clip_vertical", "bridge", "ink_marks", "paper_marks", "folio"):
            if a.get(name):
                return f"未适配图谱特性 {name}"
        for k in [*a.get("track", ()), *a.get("camera_stops", ())]:
            if k.get("bridge") or k.get("flight"):
                return f"未验证的镜头桥接 {k.get('bridge') or 'flight'}"
            if k.get("move") not in (None, "glide", "sweep", "dive", "rebound", "orbit"):
                return f"未验证运镜 {k['move']}"
        for tr in [*a.get("prop_tracks", ()), *a.get("prop_cues", ())]:
            if tr.get("kind") != "ruler":
                return f"未验证道具 {tr.get('kind')}"
        for m in a.get("motion", ()):
            if (m.get("type") != "perform" or m.get("bubble") or
                    m.get("marker") not in (None, "none", "question", "spark") or
                    m.get("action") not in ("lean", "rebound", "speak", "enter", "exit", "breath", "react")):
                return "尚未验证的动作、气泡或反应符号"
        if not a.get("nodes"):
            return "空图谱未适配"
        for n in a["nodes"]:
            if n.get("kind") not in ("card", "character_standee"):
                return f"未验证节点 {n.get('kind')}"
            for field in ("graphics", "rigged", "paper_marks", "ink_marks", "study_sheet",
                          "comparison", "eliminated_abs", "morph_chart", "dialogue"):
                if n.get(field):
                    return f"未验证节点特性 {field}"
            # reloj_46 is itself built entirely from seven CineReloj card templates.
            # No other folio or arbitrary Canvas program enters this path.
            f = n.get("folio")
            if f:
                required = {"question": 4, "line": 2, "proof": 2, "lean": 2, "test": 4, "both": 1, "history": 2}
                if (f not in required or n["kind"] != "card" or len(n.get("steps", ())) != required[f]
                        or (f == "history" and n.get("year") not in (1900, 1914, 1950, 2000))):
                    return f"未验证的 folio 模板 {f}"
    return ""


def gpu_backend_support(project, timed_scenes):
    try:
        reason = _features(project, timed_scenes)
        if reason:
            return False, reason
        ctx = _context()
        try:
            if ctx.info["GL_MAX_TEXTURE_SIZE"] < 2048:
                return False, "OpenGL 最大纹理尺寸不足"
        finally:
            ctx.release()
        return True, ""
    except Exception as exc:
        return False, f"ModernGL / OpenGL 3.3 或图谱检查不可用：{exc}"


def _schedule(project, scenes, times, w, h, fps):
    starts = [s.start_sec for s in scenes]
    angle = max(0, min(360, project.get("shutter_angle") or 0))
    samples = max(3, min(8, round(project.get("shutter_samples") or 5)))
    plan, offsets = [], [0]
    for t in times:
        index = max(0, bisect_right(starts, t)-1)
        sc = scenes[index]
        atlas = sc.composition["atlas_stage"]
        blur = angle and (project.get("force_blur") or sc.params.get("force_blur")
                          or sc.composition.get("force_blur") or moving(atlas, t))
        n = samples if blur else 1
        for j in range(n):
            at = t if n == 1 else max(sc.start_sec, min(sc.end_sec-1e-9, t+angle/(360*fps)*(j/(n-1)-.5)))
            plan.append((index, at, math.floor(t*fps+.5), camera_at(atlas, at, w, h)))
        offsets.append(len(plan))
    return plan, offsets


async def _evaluate(cdp, expr):
    result = await cdp("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True})
    return result["result"]["value"]


async def _bake_atlas_assets(html, plan, width, height, limit):
    # Expose internals only in the private file:// worker copy. Never edit or
    # fingerprint web/stage files and never transport the HTML through CDP.
    hooks = {
        "return { stepState, standeeState,": "return { THEMES,renderCardTexture,drawStandee,drawStandeeCallout,stepState,standeeState,",
        "const rawImageMap = new Map();": "const rawImageMap = window.__gpuImages = new Map();",
        "    drawFilmGrain,": "    getGrainTile, drawFilmGrain,",
    }
    for old, new in hooks.items():
        if html.count(old) != 1:
            raise RuntimeError("舞台接口已变更，需重新验证烘焙器")
        html = html.replace(old, new)
    js = Path(__file__).with_name("atlas_bake.js").read_text("utf-8")
    baked = {}

    async def bake(cdp):
        density = 1 if min(width, height) == 540 else 2
        schedule = json.dumps(plan, separators=(",", ":"), allow_nan=False)
        baked.update(await _evaluate(cdp, f"({js})({schedule},{limit},{density})"))
        baked["data"] = zlib.decompress(base64.b64decode(baked.pop("binary")))
        baked["pages"] = []
        for i in range(baked["count"]):
            uri = await _evaluate(cdp, f"__gpuPages[{i}].toDataURL()")
            with Image.open(BytesIO(base64.b64decode(uri.split(",")[1]))) as im:
                baked["pages"].append(im.convert("RGBA").tobytes())

    await video._browser_session(0, html, width, height, find_browser_executable(), False, bake)
    return baked


def _html(project, scenes, subtitles, duration, width, height, fps):
    from ..engine.stage_builder import build_master_stage_html
    return build_master_stage_html(project, scenes, subtitles, duration, fps, "9:16" if height > width else "16:9")


def _rgb(code):
    return tuple(v/255 for v in bytes.fromhex(code.removeprefix("#")))


@contextmanager
def _renderer(project, scenes, subtitles, duration, times, width, height, fps, stats, html=None):
    from ..config import ASPECT_DIMENSIONS
    start = time.perf_counter()
    reason = _features(project, scenes)
    if reason or (subtitles and any(sc.composition["atlas_stage"].get("sync_subtitles", True) for sc in scenes)):
        raise ValueError(reason or "字幕尚未通过 GPU 像素验证")
    w, h = ASPECT_DIMENSIONS["9:16" if height > width else "16:9"]
    if w*height != h*width:
        raise ValueError("仅支持原生 9:16 或 16:9 画幅")
    with ExitStack() as stack:
        def own(obj):
            stack.callback(obj.release)
            return obj

        ctx = own(_context())
        limit = min(4096, 16384, ctx.info["GL_MAX_TEXTURE_SIZE"])
        plan, offsets = _schedule(project, scenes, times, w, h, fps)
        html = html or _html(project, scenes, subtitles, duration, width, height, fps)
        baked = asyncio.run(_bake_atlas_assets(html, plan, width, height, limit))
        stats.update(gpu=ctx.info["GL_RENDERER"], bake_sec=time.perf_counter()-start,
                     pages=baked["count"], samples=len(plan), readbacks=0, reused=0)
        atlas = own(ctx.texture_array((limit, limit, max(1, baked["count"])), 4))
        for i, page in enumerate(baked.pop("pages")):
            atlas.write(page, viewport=(0, 0, i, limit, limit, 1))
        atlas.filter = ctx.LINEAR, ctx.LINEAR
        ends = [0]+baked["ends"]
        data = memoryview(baked["data"])
        stride = 20*4
        if ends[-1]*stride != len(data) or len(ends) != 1+len(plan):
            raise ValueError("不完整的图谱绘制指令")
        grid = own(ctx.program(vertex_shader=shaders.FULL, fragment_shader=shaders.GRID))
        sprite = own(ctx.program(vertex_shader=shaders.VERT, fragment_shader=shaders.FRAG))
        average = own(ctx.program(vertex_shader=shaders.FULL, fragment_shader=shaders.ACCUMULATE))
        grid_vao = own(ctx.vertex_array(grid, []))
        mean_vao = own(ctx.vertex_array(average, []))
        stream = own(ctx.buffer(reserve=max(stride, max(b-a for a,b in zip(ends, ends[1:]))*stride), dynamic=True))
        vao = own(ctx.vertex_array(sprite, [(stream, "4f 4f 4f 4f 4f /i", "originX", "axisY", "rect", "style", "bounds")]))
        size = (width, height)
        tex = own(ctx.texture(size, 4))
        frame = own(ctx.framebuffer([tex]))
        combined = own(ctx.framebuffer([own(ctx.texture(size, 4))]))
        grid["size"].value = sprite["size"].value = (w, h)
        grid["outputSize"].value = size
        sprite["atlas"].value = 0
        average["sampleImage"].value = 1
        atlas.use(0)
        tex.use(1)
        stats["setup_sec"] = time.perf_counter()-start-stats["bake_sec"]
        last_scene = None

        def draw(i, count, j):
            nonlocal last_scene
            sc, _, _, cam = plan[i]
            if sc != last_scene:
                p = baked["palettes"][sc]
                for name, key in (("innerColor", "bgCenter"), ("outerColor", "bgEdge"),
                                  ("minorColor", "grid"), ("majorColor", "gridMajor")):
                    grid[name].value = _rgb(p[key])
                grid["lamp"].value = _rgb(p["light"]) if p.get("light") else (-1, -1, -1)
                grid["grid"].value = scenes[sc].composition["atlas_stage"].get("show_grid", True)
                last_scene = sc
            for prog in (grid, sprite):
                prog["camera"].value = cam["x"], cam["y"], cam["z"], max(w, h)*cam["lens"]
                prog["basis"].value = (math.cos(cam["yaw"]), math.sin(cam["yaw"]),
                                       math.cos(cam["tilt"]), math.sin(cam["tilt"]))
            frame.use()
            ctx.disable(ctx.BLEND)
            grid_vao.render(vertices=3)
            ctx.enable(ctx.BLEND)
            ctx.blend_func = ctx.SRC_ALPHA, ctx.ONE_MINUS_SRC_ALPHA, ctx.ONE, ctx.ONE_MINUS_SRC_ALPHA
            a, b = ends[i:i+2]
            if b > a:
                stream.write(data[a*stride:b*stride])
                vao.render(ctx.TRIANGLE_STRIP, vertices=4, instances=b-a)
            if count > 1:
                combined.use()
                average["weight"].value = 1/(j+1)
                mean_vao.render(vertices=3)

        def frames():
            prev = pixels = None
            for begin, end in zip(offsets, offsets[1:]):
                count = end-begin
                # Compare all visible transforms and discrete texture states.
                # This also catches clocks that keep ticking outside a step.
                sc, _, _, cam = plan[begin]
                key = (sc, cam, data[ends[begin]*stride:ends[end]*stride]) if count == 1 else None
                if key is not None and key == prev:
                    stats["reused"] += 1
                else:
                    for i in range(begin, end):
                        draw(i, count, i-begin)
                    pixels = (frame if count == 1 else combined).read(components=4)
                    stats["readbacks"] += 1
                prev = key
                yield pixels
        yield frames()


def render_gpu_frames_at(project, timed_scenes, subtitles, total_dur, times, width, height, fps):
    times = list(times)
    if not times:
        return []
    with _renderer(project, timed_scenes, subtitles, total_dur, times, width, height, fps, {}) as frames:
        return list(frames)


def pixel_metrics(left, right):
    """RGB absolute/squared errors and local 11x11 luminance SSIM (valid windows)."""
    def mean(x):
        integral = np.pad(x, ((1, 0), (1, 0))).cumsum(0, dtype=np.float64).cumsum(1)
        return (integral[11:, 11:]-integral[11:, :-11]-integral[:-11, 11:]+integral[:-11, :-11])/121

    a, b = [np.asarray(im.convert("RGB"), dtype=np.float32) for im in (left, right)]
    delta = a-b
    mae, mse = float(np.abs(delta).mean()), float(np.square(delta).mean())
    luma = np.array([.299, .587, .114], dtype=np.float64)
    x, y = a@luma, b@luma
    mx, my = mean(x), mean(y)
    vx, vy, cov = mean(x*x)-mx*mx, mean(y*y)-my*my, mean(x*y)-mx*my
    c1, c2 = 2.55**2, 7.65**2
    ssim = ((2*mx*my+c1)*(2*cov+c2)/((mx*mx+my*my+c1)*(vx+vy+c2))).mean()
    return dict(ssim=float(ssim), mae=mae, mse=mse, psnr=10*math.log10(255**2/mse) if mse else math.inf)


def evaluate_gpu_parity(project, timed_scenes, subtitles, total_dur, times, width=1080, height=1920,
                        fps=60, output=None):
    """Compare before lossy encoding, explicitly pinning Chromium to the requested shutter count."""
    times = list(times)
    if not times:
        raise ValueError("请指定抽样时刻")
    html = _html(project, timed_scenes, subtitles, total_dur, width, height, fps)
    raw = render_gpu_frames_at(project, timed_scenes, subtitles, total_dur, times, width, height, fps)
    rows = []
    tw = min(width, 540)
    th = round(tw*height/width)
    sheet = Image.new("RGB", (tw*2, (th+36)*len(times)), "#162234") if output else None

    async def compare(cdp):
        for i, t in enumerate(times):
            expr = f"""(() => {{
                __renderShutterAt({float(t)},{math.floor(t*fps+.5)},undefined,{project.get('shutter_samples',5)});
                const c=document.createElement('canvas'); c.width={width}; c.height={height};
                c.getContext('2d').drawImage(document.getElementById('bgCanvas'),0,0,c.width,c.height);
                return c.toDataURL();
            }})()"""
            uri = await _evaluate(cdp, expr)
            left = Image.open(BytesIO(base64.b64decode(uri.split(",")[1])))
            right = Image.frombytes("RGBA", (width, height), raw[i])
            metrics = pixel_metrics(left, right)
            rows.append({"t": t, **metrics})
            if sheet:
                y = (th+36)*i
                label = f"{t:06.3f}s    Chromium    /    GPU                       SSIM {metrics['ssim']:.5f}      MAE {metrics['mae']:.3f}"
                ImageDraw.Draw(sheet).text((12, y+6), label, fill="white", font_size=19)
                for j, im in enumerate((left, right)):
                    sheet.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (j*tw, y+36))

    asyncio.run(video._browser_session(0, html, width, height, find_browser_executable(), False, compare))
    if output:
        sheet.save(output, quality=95, subsampling=0)
    scores = [r["ssim"] for r in rows]
    avg = sum(scores)/len(scores)
    return dict(frames=rows, mean_ssim=avg, min_ssim=min(scores), mean_mae=sum(r["mae"] for r in rows)/len(rows),
                passed=avg >= .96 and min(scores) >= .92)


def _encode(frames, target, width, height, fps, encoder, cb, start, total):
    """Bounded overlap: at most one previous pipe write is in flight."""
    from concurrent.futures import ThreadPoolExecutor
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y", "-f", "rawvideo",
           "-pixel_format", "rgba", "-video_size", f"{width}x{height}", "-framerate", str(fps),
           "-i", "pipe:0", *video._encoder_args(encoder), "-g", str(fps),
           "-video_track_timescale", "15360", str(target)]
    with tempfile.TemporaryFile() as log, subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=log) as proc:
        try:
            with ThreadPoolExecutor(max_workers=1) as pool:
                pending = None
                for i, frame in enumerate(frames, start+1):
                    if pending:
                        pending.result()
                    pending = pool.submit(proc.stdin.write, frame)
                    if cb and (i == total or i % max(30, total//20) == 0):
                        cb(i, total, f"GPU 合成 {i}/{total} 帧")
                if pending:
                    pending.result()
            proc.stdin.close()
            if proc.wait(timeout=120):
                raise OSError(encoder)
        except (OSError, subprocess.TimeoutExpired) as exc:
            log.seek(0)
            raise video._HardwareEncodeError(f"{encoder} {log.read().decode(errors='replace')[-500:]}") from exc
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()


def render_atlas_gpu_to_mp4(project, timed_scenes, subtitles, total_dur, out_mp4, fps=60,
                            width=1080, height=1920, *, stage_html=None, frame_offset=None,
                            voice_audio=None, soundscape_wav=None, micro_sfx_wav=None, bgm_volume=.22,
                            bgm_start_sec=0, quote_ranges=(), duck_bgm=True, normalize_loudness=True,
                            progress_cb=None, video_encoder="", scene_cache_entries=None,
                            force_scenes=None, cache_stats=None):
    from itertools import islice
    from .scene_cache import SceneCacheEntry
    start = time.perf_counter()
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    encoder = video_encoder or video.detect_video_encoder(ff, atlas_only=True)[0]
    if encoder == "webcodecs":
        encoder = "libx264"
        scene_cache_entries = None
    count = max(fps if frame_offset is None else 1, round(total_dur*fps))
    first = frame_offset or 0
    stats = dict(encoder=encoder, frames=count)
    out_mp4 = Path(out_mp4)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out_mp4.parent) as folder:
        work = Path(folder)
        uncached = [SceneCacheEntry(0, "", first, first+count, "", work/"video.mp4", encoder)]
        entries = scene_cache_entries or uncached
        for attempt in range(2):
            missing = [e for e in entries if e.scene_index in (force_scenes or ()) or not e.cache_path.is_file()]
            times = [f/fps for e in missing for f in range(e.start_frame, e.end_frame)]
            try:
                if times:
                    with _renderer(project, timed_scenes, subtitles, total_dur, times, width, height,
                                   fps, stats, stage_html) as frames:
                        compose = time.perf_counter()
                        for e in missing:
                            tmp = work/"encoding.mp4"
                            _encode(islice(frames, e.frame_count), tmp, width, height, fps, encoder,
                                    progress_cb, e.start_frame-first, count)
                            e.cache_path.parent.mkdir(parents=True, exist_ok=True)
                            tmp.replace(e.cache_path)
                        stats["compose_encode_sec"] = time.perf_counter()-compose
                break
            except video._HardwareEncodeError as exc:
                if encoder == "libx264" or attempt:
                    raise
                logging.warning("GPU 硬件编码失败，使用 libx264 重试：%s", exc)
                encoder = stats["encoder"] = "libx264"
                entries = uncached
        if cache_stats is not None and entries is not uncached:
            cache_stats.update(enabled=True, cache_hits=len(entries)-len(missing), total_scenes=len(entries),
                               rendered_scenes=[e.scene_index+1 for e in missing])
        mix = time.perf_counter()
        if frame_offset is not None:
            uncached[0].cache_path.replace(out_mp4)
        else:
            video._concat_and_mix_chunks([e.cache_path for e in entries], total_dur, voice_audio,
                                         soundscape_wav, work/"mix.mp4", bgm_volume, bgm_start_sec,
                                         quote_ranges, duck_bgm, normalize_loudness, work, ff, micro_sfx_wav)
            (work/"mix.mp4").replace(out_mp4)
        stats["mix_sec"] = time.perf_counter()-mix
    stats["elapsed_sec"] = time.perf_counter()-start
    stats["fps"] = count/stats["elapsed_sec"]
    return stats


def try_gpu(project, scenes, subtitles, report, **kwargs):
    """Return False on any unsupported feature or runtime failure, before publishing output."""
    ok, reason = gpu_backend_support(project, scenes)
    if ok and subtitles and any(sc.composition["atlas_stage"].get("sync_subtitles", True) for sc in scenes):
        ok, reason = False, "字幕尚未通过 GPU 像素验证"
    if ok:
        try:
            stats = render_atlas_gpu_to_mp4(project, scenes, subtitles, **kwargs)
            report.update(render_backend="gpu", render_stats=stats)
            return True
        except Exception as exc:
            reason = f"GPU 渲染失败（{type(exc).__name__}）：{str(exc)[:600]}"
    logging.warning("GPU 后端回退到 Chromium：%s", reason)
    report.update(render_backend="chromium_fallback", gpu_fallback_reason=reason)
    return False
