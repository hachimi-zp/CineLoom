"""Compile card-local ink and chart keyframes on the atlas clock."""
from math import isfinite

STROKES = ("highlight", "circle", "underline", "bracket", "strike")
CHART_KINDS = ("chart_card", "radar_card", "morph_chart")


def _number(v):
    return type(v) in (int, float) and isfinite(v)


def _text(v):
    return isinstance(v, str) and bool(v.strip())


def _time(cue, to_abs_time, default_at):
    for key in ("t", "at", "offset", "offset_sec"):
        if key in cue and not _number(cue[key]):
            raise ValueError(f"atlas_stage {key} 需要有限数值")
    try:
        return to_abs_time(cue, default_at)
    except (TypeError, ValueError, KeyError, OverflowError) as exc:
        raise ValueError(f"atlas_stage 触发时间无效 {exc}") from exc


def _window(cue, node, to_abs_time, start, end, default):
    at = _time(cue, to_abs_time, (node["enter"] - start) / (end - start))
    duration = cue.get("duration", default)
    if (not _number(duration) or at + duration <= at or at < node["enter"] - 1e-6
            or at + duration > min(end, node.get("leave", end)) + 1e-6):
        raise ValueError("atlas_stage 动画时间无效，须在本幕和卡片可见期内")
    return at, at + duration


def mark_rect(mark, node, name):
    rect = mark.get("rect") if isinstance(mark, dict) else None
    if not isinstance(rect, list) or len(rect) != 4 or not all(map(_number, rect)):
        raise ValueError(f"atlas_stage {name}.rect 需要 [x,y,w,h]")
    x, y, w, h = rect
    if not (0 <= x < x+w <= node["w"] and 0 <= y < y+h <= node["h"]):
        raise ValueError(f"atlas_stage {name}.rect 超出卡面")
    return rect


def mark_style(mark, field):
    if field in mark and mark[field] not in STROKES:
        raise ValueError(f"atlas_stage {field} 未知笔触")
    if "color" in mark and not _text(mark["color"]):
        raise ValueError("atlas_stage 批注颜色无效")
    return {k: mark[k] for k in (field, "color") if k in mark}


def compile_ink(node, to_abs_time, start, end):
    marks = node["ink_marks"]
    if node["kind"] not in ("card", "model_card", *CHART_KINDS) or not isinstance(marks, list):
        raise ValueError("atlas_stage ink_marks 需要卡片上的数组")
    compiled = []
    for mark in marks:
        rect = mark_rect(mark, node, "ink_marks")
        if "type" not in mark:
            raise ValueError("atlas_stage ink_marks 缺少 type")
        at, drawn = _window(mark, node, to_abs_time, start, end, .42)
        cue = dict(rect=rect, start=at, end=drawn, **mark_style(mark, "type"))
        width = mark.get("width", 1)
        if (not _number(width) or width <= 0 or type(mark.get("seed", 0)) is not int
                or mark.get("side", "right") not in ("left", "right", "both")
                or not isinstance(mark.get("note", ""), str)):
            raise ValueError("atlas_stage ink_marks 笔触参数无效")
        for k in ("width", "side", "note", "seed"):
            if k in mark:
                cue[k] = mark[k]
        if "end_at" in mark or "fade_out" in mark:
            # Numeric end_at is scene-local seconds. A cue object may reference a marker.
            ref = mark.get("end_at", min(end, node.get("leave", end)) - start)
            until = _time(ref if isinstance(ref, dict) else {"t": ref}, to_abs_time, 0)
            fade = mark.get("fade_out", 0)
            if (not _number(fade) or fade < 0 or until - fade < drawn - 1e-6
                    or until > node.get("leave", end) + 1e-6):
                raise ValueError("atlas_stage ink_marks.end_at / fade_out 无效")
            cue.update(end_at=until, fade_out=fade)
        if mark.get("sfx") == "paper_slide":
            gain = mark.get("sfx_gain", .1)
            if not _number(gain) or gain < 0:
                raise ValueError("atlas_stage ink_marks.sfx_gain 无效")
            cue.update(sfx="paper_slide", sfx_gain=min(.14, gain))
        compiled.append(cue)
    node["ink_marks"] = compiled


def compile_morph(node, to_abs_time, start, end):
    items, steps = node.get("items"), node.get("steps")
    if not _text(node.get("title")) or not isinstance(items, list) or not 2 <= len(items) <= 8:
        raise ValueError("atlas_stage morph_chart 需要标题和 2–8 个项目")
    ids = set()
    for item in items:
        if (not isinstance(item, dict) or not _text(item.get("id")) or item["id"] in ids
                or not _text(item.get("label")) or ("color" in item and not _text(item["color"]))):
            raise ValueError("atlas_stage morph_chart.items 需要唯一 id、label 和可选颜色")
        ids.add(item["id"])
    if not isinstance(steps, list) or not steps:
        raise ValueError("atlas_stage morph_chart.steps 需要非空数组")
    if any(k in node and not isinstance(node[k], str) for k in ("subtitle", "tag", "unit", "source", "as_of")):
        raise ValueError("atlas_stage morph_chart 文本字段无效")
    if "illustrative" in node and type(node["illustrative"]) is not bool:
        raise ValueError("atlas_stage morph_chart.illustrative 需要布尔值")
    compiled = []
    for step in steps:
        if not isinstance(step, dict) or step.get("mode") not in ("bar", "stacked", "line", "compare"):
            raise ValueError("atlas_stage morph_chart.mode 无效")
        at, last = _window(step, node, to_abs_time, start, end, .72)
        if compiled and (at <= compiled[-1]["start"] or at < compiled[-1]["end"] - 1e-6):
            raise ValueError("atlas_stage morph_chart.steps 时间不能重叠或倒序")
        for k in ("values", "values_b"):
            if k == "values_b" and step["mode"] != "compare" and k not in step:
                continue
            v = step.get(k)
            if not isinstance(v, list) or len(v) != len(items) or not all(map(_number, v)):
                raise ValueError(f"atlas_stage morph_chart.{k} 需要与项目等长的有限数值数组")
        focus = step.get("highlight")
        if "highlight" in step and not ((type(focus) is int and 0 <= focus < len(items))
                                        or (isinstance(focus, str) and focus in ids)):
            raise ValueError("atlas_stage morph_chart.highlight 需要项目 id 或索引")
        cap = step.get("max_value", 1)
        if not _number(cap) or cap <= 0 or any(
                k in step and not isinstance(step[k], str) for k in ("headline", "caption", "unit", "ease")):
            raise ValueError("atlas_stage morph_chart 步骤参数无效")
        fields = ("mode", "values", "values_b", "headline", "caption", "unit", "highlight", "max_value")
        compiled.append(dict(start=at, end=last, ease=step.get("ease", "56/78"),
                             **{k: step[k] for k in fields if k in step}))
    node["steps"] = compiled
