"""Render an absolute frame range using the preview timeline and an optional finished mix."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import imageio_ffmpeg

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.engine.stage_builder import build_master_stage_html
from src.engine.timeline import build_preview_timeline
from src.renderer.video import render_stage_to_mp4


def frame_span(start, end, duration, fps):
    if not 0 <= start < end <= duration or fps <= 0:
        raise ValueError(f"区间需在 0 至 {duration:g} 秒内，帧率须为正")
    # Include sample times in [start, end), tolerating floating point noise.
    first, stop = (math.ceil(t*fps - 1e-7) for t in (start, end))
    if first >= stop:
        raise ValueError("区间内没有可渲染的帧")
    return first, stop


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("script", type=Path)
    parser.add_argument("start", type=float)
    parser.add_argument("end", type=float)
    parser.add_argument("output", type=Path)
    parser.add_argument("--mix", type=Path, help="与时间轴起点对齐的完整音轨或原片")
    parser.add_argument("--aspect", choices=["9:16", "16:9"], default="9:16")
    parser.add_argument("--fps", type=int, default=60)
    parser.add_argument("--workers", type=int, default=0)
    parser.add_argument("--render-mode", choices=("balanced", "fast", "background"), default="balanced")
    parser.add_argument("--backend", choices=("chromium", "gpu"), default="chromium")
    return parser


def main():
    started = time.perf_counter()
    parser = build_parser()
    args = parser.parse_args()
    out = args.output
    if out.suffix.lower() != ".mp4" or (args.mix and (
            not args.mix.is_file() or args.mix.resolve() == out.resolve())):
        parser.error("请指定有效的音轨路径与独立的 .mp4 输出文件")
    project = json.loads(args.script.read_text("utf-8-sig"))
    duration, scenes, subtitles = build_preview_timeline(project)
    try:
        first, stop = frame_span(args.start, args.end, duration, args.fps)
    except ValueError as exc:
        parser.error(str(exc))
    html = build_master_stage_html(project, scenes, subtitles, duration, args.fps, args.aspect)
    width, height = (1080, 1920) if args.aspect == "9:16" else (1920, 1080)
    length = (stop-first)/args.fps
    print(f"[{first}, {stop}) / {args.fps} fps  →  {out}", flush=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    report = {}
    with tempfile.TemporaryDirectory(dir=out.parent) as folder:
        video = Path(folder)/"slice.mp4"
        options = dict(stage_html=html, total_dur=length, out_mp4=video, fps=args.fps,
                       width=width, height=height, frame_offset=first,
                       progress_cb=lambda _, __, msg: print(msg, flush=True))
        rendered = False
        if args.backend == "gpu" and args.render_mode != "background":
            from src.renderer.atlas_gpu import try_gpu
            rendered = try_gpu(project, scenes, subtitles, report, **options)
        if not rendered:
            report.setdefault("render_backend", "chromium")
            render_stage_to_mp4(voice_audio=None, soundscape_wav=None, workers=args.workers,
                                 render_mode=args.render_mode, diagnostics=report, **options)
        mux = time.perf_counter()
        if args.mix:
            mixed = Path(folder)/"mixed.mp4"
            subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", str(video),
                            "-ss", str(first/args.fps), "-i", str(args.mix), "-t", str(length),
                            "-map", "0:v", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
                            "-b:a", "256k", "-movflags", "+faststart", str(mixed)], check=True)
            video = mixed
        video.replace(out)
    if report:
        elapsed = time.perf_counter()-started
        report.update(total_sec=elapsed, effective_fps=(stop-first)/elapsed,
                      mux_sec=time.perf_counter()-mux, first_frame=first, end_frame=stop)
        out.with_suffix(".manifest.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
