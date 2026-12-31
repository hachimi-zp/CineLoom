"""Editorial checks, alternate cuts and local release observations."""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path


def select_cut(project, cut="full"):
    if cut not in ("full", "short"):
        raise ValueError("cut 必须为 full 或 short")
    result = deepcopy(project)
    scenes = result.get("scenes") or []
    if not scenes or any(not isinstance(s, dict) for s in scenes):
        raise ValueError("剪辑需要非空的场景列表")
    for scene in scenes:
        if "cuts" in scene and (not isinstance(scene["cuts"], list) or
                               any(c not in ("full","short") for c in scene["cuts"])):
            raise ValueError("cuts 必须是 full / short 的列表")
    marked = any(s.get("mobile_cut") is True or "short" in (s.get("cuts") or []) for s in scenes)
    selected = []
    for scene in scenes:
        if "cuts" in scene:
            if cut not in scene["cuts"]:
                continue
        elif cut == "short" and not scene.get("mobile_cut", not marked):
            continue
        if cut == "short":
            for key in ("lines", "composition", "sfx_events", "duration_sec"):
                if "mobile_" + key in scene:
                    scene[key] = scene["mobile_" + key]
            if "mobile_headline" in scene:
                scene["composition"]["atlas_stage"]["headline"] = scene["mobile_headline"]
        selected.append(scene)
    if not selected:
        raise ValueError("所选剪辑没有可用场景")
    result.update(scenes=selected, cut=cut)
    return result


def impact_color(cover):
    color = str(cover.get("impact_color", ""))
    return color if re.fullmatch("#[0-9a-fA-F]{6}", color) else "#DC2626"


def evaluate(topic, lines):
    """Checklist points, not a prediction of platform performance."""
    def check(text):
        hits = {
            "具体数量": r"\d|[一二三四五六七八九十百千万]+[年月日秒万亿张次元人倍条家]",
            "反差或选择": r"还是|却|竟|居然|反而|凭什么|为什么|怎么|这么|出局|没有|对比| VS ",
            "观众利害": r"你|钱|成本|贵|风险|工单|隐私|省|错|扣款|代价|工作|薪|时间|出局",
            "提问": r"[？?]|吗|凭什么|为何|如何",
        }
        cues = [key for key, pattern in hits.items() if re.search(pattern, text, re.I)]
        advice = []
        if not cues:
            advice.append("补一个具体对象或能验证的代价")
        if len(text) > 32:
            advice.append("拆成两句，先说结果")
        if re.match("大家好|今天我们|在过去|欢迎|本期视频", text):
            advice.append("删掉寒暄，从冲突开始")
        return dict(text=text, cues=cues, advice=advice,
                    score=max(0, min(100, 10 + 30*len(cues)) - 30*len(advice)))
    return {"topic": check(topic), "first_three": [check(t) for t in lines[:3]]}


def manifest(project, scenes, subtitles, duration):
    from ..audio.aligner import strip_markers
    lines = [{"start": sub.start_sec, "end": sub.end_sec, "text": strip_markers(sub.raw_text),
              "scene": sub.scene_index + 1} for sub in subtitles]
    title = str(project.get("title", ""))
    chapters, shots = [], []
    for sc in scenes:
        atlas = (sc.composition or {}).get("atlas_stage") or {}
        chapters.append(dict(index=sc.index+1, start=sc.start_sec, end=sc.end_sec, name=sc.chapter))
        for shot in atlas.get("track", []):
            # A compiled world may carry stops for other scenes in both directions.
            if sc.start_sec <= shot["start"] < sc.end_sec:
                shots.append({k: shot[k] for k in ("start", "end", "move", "focus_node", "portrait_focus", "cue")
                              if k in shot})
    bridges = [line["start"] for line in lines if re.search(r"[？?]", line["text"])]
    marks = [0, *bridges, duration]
    from .atlas_review import review_timeline
    review = review_timeline(scenes, lines)
    first = review["payoff"]
    if first:
        review["late_payoff"] = first[0]["at"] > 12
    return dict(atlas_review=review, title=title, cut=project.get("cut", "full"), duration=duration,
                cover=project.get("cover", {}).get("title"), chapters=chapters,
                shots=shots, lines=lines, check=evaluate(title, [l["text"] for l in lines]),
                question_gaps_over_30s=[[a,b] for a,b in zip(marks,marks[1:]) if b-a > 30])


def retention_drops(doc, rows):
    """Percentages are absolute. Retain both ends of irregularly sampled intervals."""
    drops = []
    prev = None
    for row in rows:
        t, pct = float(row["second"]), float(row["retention_pct"])
        if not (0 <= t <= doc["duration"] and 0 <= pct <= 100) or (prev and t <= prev[0]):
            raise ValueError("时间必须递增且位于片内，留存须为 0–100 的百分数")
        if prev and pct < prev[1]:
            scene = next((c for c in doc["chapters"] if c["start"] <= t < c["end"]), doc["chapters"][-1])
            shot = next((s for s in reversed(doc["shots"]) if scene["start"] <= s["start"] <= t), None)
            lines = [l["text"] for l in doc["lines"] if l["end"] > prev[0] and l["start"] <= t]
            drops.append(dict(start=prev[0], end=t, drop_pp=round(prev[1]-pct, 3),
                              scene=scene["name"], shot=shot, lines=lines))
        prev = t, pct
    return sorted(drops, key=lambda d: -d["drop_pp"])


def main():
    p = argparse.ArgumentParser(description="选题检查与本地发布实验记录")
    commands = p.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check")
    check.add_argument("topic")
    check.add_argument("lines", nargs="*")
    record = commands.add_parser("record")
    record.add_argument("manifest", type=Path)
    record.add_argument("--platform", choices=["bilibili","douyin","xiaohongshu","channels"], required=True)
    record.add_argument("--variant", required=True)
    record.add_argument("--window", required=True, help="相同观察窗口，如 24h")
    record.add_argument("--metrics", type=json.loads, required=True, help="实测指标 JSON，百分数用 _pct 后缀")
    record.add_argument("--retention", type=Path)
    record.add_argument("--log", type=Path, default=Path("output/experiments.jsonl"))
    args = p.parse_args()
    if args.command == "check":
        print(json.dumps(evaluate(args.topic, args.lines), ensure_ascii=False, indent=2))
        return
    doc = json.loads(args.manifest.read_text(encoding="utf-8"))
    metrics = args.metrics
    if not isinstance(metrics, dict) or not metrics or any(
            type(v) not in (float,int) or not math.isfinite(v) or v < 0 or (k.endswith("_pct") and v > 100)
            for k,v in metrics.items()):
        p.error("请填入真实的非负指标，百分数为 0–100")
    drops = []
    if args.retention:
        with args.retention.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        if len(rows) < 2 or not {"second","retention_pct"} <= rows[0].keys():
            p.error("留存 CSV 需 second,retention_pct 两列，至少两行")
        try:
            drops = retention_drops(doc, rows)
        except (ValueError, TypeError) as exc:
            p.error(str(exc))
    entry = dict(at=datetime.now(timezone.utc).isoformat(), platform=args.platform, window=args.window,
                 variant=args.variant, metrics=metrics, drops=drops,
                 **{key: doc[key] for key in ("title","cut","duration","cover","check")})
    args.log.parent.mkdir(parents=True, exist_ok=True)
    delta = {}
    if args.log.exists():
        for line in args.log.read_text(encoding="utf-8").splitlines():
            old = json.loads(line)
            if all(old[k] == entry[k] for k in ("platform","window","cut","title")) and old["variant"] != args.variant:
                delta = dict(previous_variant=old["variant"],
                             change={k:round(v-old["metrics"][k],4) for k,v in metrics.items() if k in old["metrics"]})
    with args.log.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(entry, ensure_ascii=False)+"\n")
    print(json.dumps(dict(comparison=delta, largest_drops=drops[:5]), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
