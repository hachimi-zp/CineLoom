"""Timing checks for compiled atlas worlds and the encoded master."""
from __future__ import annotations

import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np

from .director_review import source_complete
from .living_cards import CHART_KINDS


def review_timeline(scenes, lines):
    empty, still, payoff, sources, missing_poses = [], [], [], [], []
    seen_gaps = set()
    for sc in scenes:
        atlas = (sc.composition or {}).get("atlas_stage")
        if not atlas or atlas.get("take"):
            continue
        a, b = sc.start_sec, sc.end_sec
        spans, moves = [], []
        for n in atlas.get("nodes", []):
            t = n["enter"]
            end = min(b, n.get("leave", b), n.get("hook_end", b))
            if t >= b or end <= a:
                continue
            spans.append((max(t, a), end))
            if a <= t < b:
                if n.get("payoff"):
                    payoff.append(dict(id=n["id"], at=t))
                if n["kind"] in CHART_KINDS and n.get("illustrative") is not True and not source_complete(n):
                    sources.append(n["id"])
            if n.get("fast_hook"):
                moves.append((t, end))
            elif not n.get("present"):
                moves.append((t, t+.52))
            for field in ("graphics", "steps", "paper_marks", "ink_marks"):
                moves.extend((k["start"], k["end"]) for k in n.get(field, []))
            for mark in n.get("ink_marks", []):
                if mark.get("fade_out"):
                    moves.append((mark["end_at"] - mark["fade_out"], mark["end_at"]))
        for x in atlas.get("edges", []):
            moves.append((x["enter"], x["enter"]+x.get("flow", 0)))
        for x in atlas.get("motion", []) + atlas.get("track", []):
            moves.append((x["start"], x["end"]))
        for turn in (atlas.get("dialogue") or {}).get("turns", []):
            moves.append((turn["start"], turn["end"]))
        for gap in atlas.get("missing_poses", []):
            key = (gap.get("target"), gap.get("pose"), gap.get("at"))
            if key not in seen_gaps:
                seen_gaps.add(key)
                missing_poses.append(gap)

        def gaps(intervals, limit):
            last = a
            for left, right in sorted(intervals) + [(b, b)]:
                if left > b or right < a:
                    continue
                if left-last >= limit:
                    yield [round(last, 3), round(left, 3)]
                last = max(last, right)
        if not atlas.get("allow_empty") and not atlas.get("panels") and not atlas.get("prop_tracks"):
            empty.extend(gaps(spans, .15))
        for lo, hi in gaps(moves, 6):
            count = sum(line["start"] < hi and line["end"] > lo for line in lines)
            if count >= 2:
                still.append(dict(start=lo, end=hi, lines=count))
    out = dict(empty_intervals=empty, review_holds=still, payoff=sorted(payoff, key=lambda x: x["at"]),
               check_chart_sources=sources)
    if missing_poses:
        out["missing_poses"] = missing_poses
    return out


def _scan_batches(batches, fps):
    """Carry one image over each batch boundary. Store only flags for long films."""
    flat, still = [], []
    previous = None
    for batch in batches:
        if not len(batch):
            continue
        region = batch[:, 8:76, 5:-5].astype(np.int16)
        flat.extend(region.std(axis=(1, 2)) < 7)
        if previous is not None:
            region = np.concatenate([previous, region])
        previous = region[-1:].copy()
        still.extend((np.abs(np.diff(region, axis=0)) > 20).mean(axis=(1, 2)) < .003)

    result = {"near_empty": [], "low_motion": []}
    for mask, key, limit in ((flat, "near_empty", .2), (still, "low_motion", 6)):
        edges = np.flatnonzero(np.diff(np.r_[False, mask, False]))
        for left, right in edges.reshape(-1, 2):
            if right-left >= limit*fps:
                result[key].append([left/fps, right/fps])
    return {"sampled_seconds": len(flat)/fps, **result}


def frame_risks(gray, fps=10):
    """Heuristic only. Exclude captions/edge badges, report near-empty or static runs."""
    checks = _scan_batches((gray[i:i+64] for i in range(0, len(gray), 64)), fps)
    checks.pop("sampled_seconds")
    return checks


def review_master(path):
    command = [imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", str(path), "-an",
               "-vf", "fps=10,scale=160:90:flags=fast_bilinear", "-pix_fmt", "gray", "-f", "rawvideo", "-"]

    def batches(stream):
        while data := stream.read(64*90*160):
            yield np.frombuffer(data, np.uint8).reshape(-1, 90, 160)

    try:
        with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as process:
            checks = _scan_batches(batches(process.stdout), 10)
        if not process.returncode and checks["sampled_seconds"]:
            return checks
    except (ValueError, OSError):
        pass
    return {"error": "无法检查 " + Path(path).name}
