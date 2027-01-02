"""Read-only review of a compiled timeline, shared by the CLI and the studio."""
from __future__ import annotations

from datetime import date
from urllib.parse import urlsplit
import unicodedata

from .timeline import atlas_captions, build_preview_timeline
from .living_cards import CHART_KINDS


def review_shots(scene):
    """One still per camera hold plus the plateau of each read or explode."""
    atlas = (scene.composition or {}).get("atlas_stage") or {}
    start, end = scene.start_sec, scene.end_sec
    track = [k for k in atlas.get("track", ()) if k["start"] < end and k["end"] >= start]
    holds = []
    left = start
    for k in track:
        if k["start"] > left:
            holds.append((left, k["start"]))
        left = max(left, k["end"])
    if left < end:
        holds.append((left, end))

    shots = []

    def capture(t, reason):
        shots.append({"scene_index": scene.index, "chapter": scene.chapter,
                      "time_sec": round(t, 4), "reason": reason})

    for m in atlas.get("motion", ()):
        if m["type"] not in ("read", "explode") or not start <= m["start"] < end:
            continue
        a, b = m["start"] + m["ramp"], m["end"] - m["ramp"]
        safe = [(max(a, l), min(b, r)) for l, r in holds if l < b and r > a]
        if safe:
            a, b = max(safe, key=lambda interval: interval[1] - interval[0])
        capture((a + b) / 2, ("拆解" if m["type"] == "explode" else "读卡") + " · " + m["target"])

    opener = next((n for n in atlas.get("nodes", ()) if n.get("style") == "kinetic_trilogy"
                   and start <= n["enter"] < end), None)
    if opener:
        bounds = [start, start + float(opener.get("beat1_end", (end-start)*.4)),
                  start + float(opener.get("beat2_end", (end-start)*.7)), end]
        for a, b in zip(bounds, bounds[1:]):
            if start <= a < b <= end:
                capture(a + .71 * (b - a), "片头节拍")
    else:
        for n in atlas.get("nodes", ()):
            if n.get("paper_story") and n.get("prop") == "letter" and start <= n["enter"] < end:
                for offset, note in [(-.7, "信封"), (2.1, "回信")]:
                    t = start+n["beats"][2]+offset
                    if start < t < end:
                        capture(t, note)
        for a, b in holds:
            if b-a < .075 or any(a <= s["time_sec"] <= b for s in shots):
                continue
            # Keep away from entrances at the beginning of a long hold.
            capture(a + (b - a) * .56, "落稳" if track else "幕内")
    if not shots:
        # Continuous dolly without a hold. Stay just inside the cut, near ease-out.
        capture(end - min(.075, (end - start) / 3), "连续运镜")
    for n in atlas.get("nodes", ()):
        layers = n.get("graphics", ())
        if layers and start <= n["enter"] < end:
            last = max(l["end"] for l in layers)
            capture(min(last+.08, end-.001), "图形完成 · " + n["id"])
    for panel in atlas.get("panels", []):
        capture((panel["start"]+panel["end"])/2, "漫画 · "+panel["slot"])
    for track in atlas.get("prop_tracks", []):
        for key in track["keys"]:
            capture((key["start"]+key["end"])/2, "道具 · "+track["id"])
            capture(min(key["end"]+.04,end-.001), "落点 · "+track["id"])
    flight = atlas.get("flight")
    if flight:
        length = float(flight["duration"])
        landing = start + length
        margin = min(.08, length / 4)
        for t, label in ((start + length/2, "飞行中段"), (landing-margin, "交接前"),
                         (landing+min(.08, (end-landing)/2), "交接后")):
            if start <= t < end:
                capture(t, label)
    unique = {}
    for shot in shots:
        unique.setdefault(shot["time_sec"], shot)
    return [unique[t] for t in sorted(unique)]


def source_complete(node):
    try:
        url = urlsplit(str(node.get("source", "")))
        date.fromisoformat(str(node.get("as_of", "")))
        return bool(url.scheme in ("https", "http") and url.hostname)
    except ValueError:
        return False


def review_project(project, aspect="16:9", scenes=None):
    """Find editorial risks; metadata checks do not verify the underlying facts."""
    if scenes is None:
        _, scenes, _ = build_preview_timeline(project)
    shots, issues, assets = [], [], {}
    for sc in scenes:
        shots.extend(review_shots(sc))
        atlas = (sc.composition or {}).get("atlas_stage") or {}
        source = project["scenes"][sc.index]
        raw = (source.get("composition") or (source.get("params") or {}).get("composition") or {}).get("atlas_stage") or {}

        def flag(t, code, message):
            issues.append({"scene_index": sc.index, "time_sec": round(sc.start_sec+t, 3),
                           "code": code, "message": message})

        last = 0
        for c in atlas_captions(atlas, sc.end_sec - sc.start_sec):
            a, b, text = float(c["start"]), float(c["end"]), c["text"]
            if a < last - .001:
                flag(a, "overlap", "字幕重叠 · " + text)
            last = max(last, b)
            if b - a < .55:
                flag(a, "flash", "字幕不足 0.55 秒 · " + text)
            width = sum(1 if unicodedata.east_asian_width(ch) in ("W", "F") else .55 for ch in text)
            if width > (23 if aspect in ("9:16", "both") else 39):
                flag(a, "width", "字幕可能被压缩 · " + text)
            if width > 8 * (b - a) and b - a >= .55:
                flag(a, "speed", "阅读时间偏短 · " + text)
        for node in [*raw.get("nodes", ()), *raw.get("panels", ())]:
            # References come from each original scene, not the shared world's cumulative list.
            for ref in [node.get("src"), node.get("thumb"), *(node.get("gallery") or [])]:
                if isinstance(ref, str) and ref:
                    item = assets.setdefault(ref, {"src": ref, "scenes": [], "count": 0})
                    item["count"] += 1
                    if sc.index+1 not in item["scenes"]:
                        item["scenes"].append(sc.index+1)
            data = node.get("kind") in (*CHART_KINDS, "leaderboard") or node.get("requires_source") or any(
                node.get(k) is not None for k in ("price", "parameters", "score"))
            if data and node.get("illustrative") is not True and not source_complete(node):
                flag(float(node.get("t", 0)), "source", str(node.get("id")) + " 缺少来源网址或数据日期")
            if node.get("kind") == "character_standee":
                key = node["src"].split("/")[-1].split(".")[0]
                if key in ("claude_casual_coat", "gpt_school_smile", "hunyuan_school"):
                    flag(float(node.get("t", 0)), "cast", key + " 不在常用立绘范围内")
        for stop in atlas.get("track", ()):
            if not sc.start_sec <= stop["start"] < sc.end_sec:
                continue
            if 0 < stop["end"] - stop["start"] < .22:
                flag(stop["start"]-sc.start_sec, "cut", "移镜不足 0.22 秒")
    return {"shots": shots, "issues": issues, "assets": list(assets.values())}
