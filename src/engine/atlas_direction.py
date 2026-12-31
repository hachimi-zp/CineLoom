"""Seekable prop ownership, storyboard data and reaction cuts for the spatial atlas."""
from __future__ import annotations

from math import isfinite
import re


def number(value, name):
    if type(value) not in (int, float) or not isfinite(value):
        raise ValueError(f"{name} 必须是有限数字")
    return value


def rows(source, field):
    items = source.get(field, [])
    if not isinstance(items, list) or any(not isinstance(r, dict) for r in items):
        raise ValueError(f"{field} 需要对象列表")
    return items


def add_results(results, atlas):
    """Materialize typed measurements. No eval, file reads, model or network calls."""
    for raw in rows(atlas, "experiments"):
        key, rule = raw.get("id"), raw.get("rule")
        if not isinstance(key, str) or not key or key in results:
            raise ValueError("experiment id 缺失或重复")
        if "variant_of" in raw:
            parent = raw["variant_of"]
            base = results.get(parent) if isinstance(parent, str) else None
            if base is None:
                raise ValueError("variant_of 需要先定义原始实验")
            rule = base["rule"]
            field = "reply" if rule == "last_choice" else "value"
            if set(raw) != {"id", "variant_of", field}:
                raise ValueError(f"单变量实验只允许更改 {field}")
            raw = {**base["input"], "id": key, field: raw[field]}
        if rule == "last_choice":
            reply, answer = raw.get("reply"), raw.get("answer")
            if not isinstance(reply, str) or answer not in ("A", "B", "C", "D"):
                raise ValueError("last_choice 需要 reply 和 A-D 标准答案")
            letters = list(re.finditer("[A-D]", reply))
            if not letters:
                raise ValueError("last_choice 未找到 A-D")
            match = letters[-1]
            correct = match.group() == answer
            points = number(raw.get("points", 1), "points")
            if points <= 0:
                raise ValueError("points 应为正数")
            score = points if correct else 0
            results[key] = dict(rule=rule, input=raw, scale=[answer, points],
                                reply=reply, letter=match.group(), index=match.start(),
                                score=score, label=f"{score:g} 分", ratio=score/points,
                                color="#006D5C" if correct else "#C43824")
        elif rule == "measurement":
            value = number(raw.get("value"), "value")
            maximum = number(raw.get("max"), "max")
            if not 0 <= value <= maximum or maximum <= 0:
                raise ValueError("measurement 需要 0 ≤ value ≤ max 且 max > 0")
            results[key] = dict(rule=rule, input=raw, scale=[maximum],
                                label=f"{value:g}", value=value, ratio=value/maximum)
        else:
            raise ValueError(f"未知实验规则 {rule}")


def bind_layer(layer, results):
    if "bind" not in layer:
        return layer
    data = results.get(layer["bind"]) if isinstance(layer["bind"], str) else None
    if data is None:
        raise ValueError("graphics.bind 未找到实验数据")
    layer = dict(layer)
    kind = layer.get("type")
    if kind == "bar":
        layer["ratio"] = data["ratio"]
    elif kind == "number":
        layer["value"] = data["value"] if "value" in data else data["score"]
    elif "reply" in data and kind in ("stamp", "text", "answer"):
        if kind == "answer":
            layer.update(text=data["reply"], index=data["index"], ink=data["color"])
        elif kind == "stamp":
            layer.update(text=data["label"], color=data["color"])
        elif layer.get("field") == "letter":
            layer.update(text=layer.get("prefix", "")+data["letter"], color=data["color"])
        else:
            layer["text"] = data["reply"]
    else:
        raise ValueError("graphics.bind 与图层类型不匹配")
    return layer


def compile_props(atlas, live, at, start, end):
    """Own each object once per world. Carry its last pose, never future commands."""
    tracks = {
        k: dict(
            id=k,
            kind=v["kind"],
            layer=v.get("layer", "midground"),
            parallax=v.get("parallax", 1.0),
            pass_during_move=v.get("pass_during_move", False),
            color=v["color"],
            initial=v["pose"],
            keys=[],
        )
        for k, v in live.items()
        if v["pose"][4] > 0
    }
    flight = atlas.get("flight") or {}
    cues = list(rows(atlas, "prop_cues"))
    if "prop_id" in flight:
        pid = flight["prop_id"]
        if pid not in tracks or tracks[pid]["kind"] != "plane":
            raise ValueError("flight.prop_id 需要上一幕的飞机")
        x, y, *_ = tracks[pid]["initial"]
        atlas["flight"] = {**flight, "x1": x, "y1": y}
        cues.insert(0, dict(id=pid, t=0, duration=flight["duration"], x=flight["x2"],
                            y=flight["y2"], z=65, arc=flight["arc"], lift=145,
                            angle=flight.get("angle", -12), ease="56/72", flight=True))
    for cue in cues:
        pid = cue.get("id")
        if not isinstance(pid, str) or not pid:
            raise ValueError("prop_cues 需要 id")
        t = at(cue)
        length = number(cue.get("duration", .45), "duration")
        if length <= 0 or t+length > end+.00001:
            raise ValueError("道具动作时长无效")
        if "kind" in cue:
            if pid in live or cue["kind"] not in ("plane", "pencil", "ruler", "clip") or cue.get("retire"):
                raise ValueError("道具重复创建或种类无效")
            layer = str(cue.get("layer", "midground") or "midground").strip()
            if layer not in ("midground", "foreground"):
                raise ValueError(f"道具层级 layer 无效: {layer!r}")
            parallax = number(cue.get("parallax", 1.22 if layer == "foreground" else 1.0), "parallax")
            if not 0.5 <= parallax <= 2.2:
                raise ValueError(f"道具视差 parallax 应在 0.5~2.2: {parallax}")
            pass_during_move = bool(cue.get("pass_during_move", False))
            initial = [number(cue.get(k, d), k) for k, d in
                       zip(("x", "y", "z", "angle"), (None, None, 65, -12))]
            tracks[pid] = dict(
                id=pid,
                kind=cue["kind"],
                layer=layer,
                parallax=float(parallax),
                pass_during_move=pass_during_move,
                initial=initial + [0],
                color=cue.get("color", "#C53927"),
                keys=[],
            )
            live[pid] = dict(
                kind=cue["kind"],
                layer=layer,
                parallax=float(parallax),
                pass_during_move=pass_during_move,
                pose=initial + [1],
                color=tracks[pid]["color"],
            )
        if pid not in tracks or live[pid]["pose"][4] == 0:
            raise ValueError("道具未创建或已退场")
        keys = tracks[pid]["keys"]
        if keys and keys[-1]["end"] > t+1e-6:
            raise ValueError("同一道具的动作重叠")
        dest = [number(cue.get(k, v), k) for k, v in
                zip(("x", "y", "z", "angle"), live[pid]["pose"])]
        dest.append(0 if cue.get("retire") else 1)
        keys.append(dict(
            start=t,
            end=t + length,
            dest=dest,
            ease=cue.get("ease", "60/76"),
            arc=number(cue.get("arc", 0), "arc"),
            lift=number(cue.get("lift", 0), "lift"),
            pass_only=bool(cue.get("pass_during_move", tracks[pid].get("pass_during_move", False))),
        ))
        live[pid]["pose"] = dest
    if tracks:
        if sum(p["kind"] == "plane" for p in tracks.values()) > 1 or (
            any(p["kind"] == "plane" for p in tracks.values()) and flight and "prop_id" not in flight
        ):
            raise ValueError("共享飞机不能与另一架飞机同时接管航程")
        atlas["prop_tracks"] = list(tracks.values())


def compile_panels(atlas, at, end):
    panels = []
    for p in rows(atlas, "panels"):
        t = at(p)
        d = number(p.get("duration"), "panel.duration")
        slot = p.get("slot", "left")
        if slot not in ("left", "right", "center") or d < .5 or t+d > end+.001:
            raise ValueError("漫画分格位置或时长无效")
        if not all(isinstance(p.get(k), str) and p[k].strip() for k in ("src", "line")):
            raise ValueError("漫画分格缺少立绘或台词")
        if p.get("action", "nod") not in ("nod", "bounce", "lean", "shock"):
            raise ValueError("漫画动作无效")
        if any(t < q["end"] and t+d > q["start"] and
               (q["slot"] == slot or "center" in (slot, q["slot"])) for q in panels):
            raise ValueError("漫画分格重叠")
        panels.append(dict(p, start=t, end=t+d, slot=slot))
    if panels:
        atlas["panels"] = panels
