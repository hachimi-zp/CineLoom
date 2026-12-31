"""Compile timed, seekable edits. Experiments and diagrams share immutable results."""
from .atlas_direction import rows, number


def _result(key, results):
    if not isinstance(key, str) or key not in results:
        raise ValueError(f"未找到实验结果 {key}")
    return results[key]


def compile_steps(node, results, clock, scene_end):
    if "steps" not in node and "comparison" not in node:
        return
    kind = node["kind"]
    is_chart = kind in ("chart_card", "radar_card")
    compare = "comparison" in node
    if compare:
        cfg = node["comparison"]
        if kind != "card" or not isinstance(cfg, dict) or node.get("blank"):
            raise ValueError("comparison 仅用于非空白 card")
        pair = [_result(cfg.get(k), results) for k in ("control", "test")]
        if pair[0]["rule"] != pair[1]["rule"] or pair[0]["scale"] != pair[1]["scale"]:
            raise ValueError("对照实验应使用同一规则和量表")
        node["pair"] = pair
    elif is_chart:
        series = node.get("series") or [dict(values=node.get("values"))]
        axis = "axes" if kind == "radar_card" else "labels"
        labels = node.get(axis)
        if not isinstance(labels, list) or len(labels) < (3 if axis == "axes" else 2):
            raise ValueError(f"图表步骤需要 {axis}")
        if not isinstance(series, list) or any(
            not isinstance(s, dict) or not isinstance(s.get("values"), list)
            or len(s["values"]) != len(labels) for s in series
        ):
            raise ValueError("series 与标签数量不一致")
        node["series"] = [{**s, "values": [number(x, "图表数值") for x in s["values"]]} for s in series]
    elif kind != "card" or node.get("blank") or not isinstance(node.get("items"), list):
        raise ValueError("逐行更新需要含 items 的 card")

    end = node["enter"]
    steps = []
    pending = False
    for raw in rows(node, "steps"):
        start = clock(raw)
        duration = number(raw.get("duration", .42), "步骤时长")
        if start < end-1e-6 or duration <= 0 or start+duration > min(scene_end, node.get("leave", scene_end))+1e-6:
            raise ValueError(f'{node["id"]} 步骤重叠或越界')
        end = start + duration
        entry = dict(start=start, end=end)
        key = raw.get("bind")
        if compare:
            mode = raw.get("mode")
            if mode not in ("inspect", "replace", "reveal", "recap"):
                raise ValueError("comparison 步骤需要 inspect/replace/reveal/recap")
            if pending and mode != "reveal":
                raise ValueError("replace 后需要 reveal 显示重算结果")
            pending = mode == "replace"
            if pending:
                trial = _result(key, results)
                if trial["rule"] != pair[0]["rule"] or trial["scale"] != pair[0]["scale"]:
                    raise ValueError("替换条件不能改变判分规则")
                entry["trial"] = trial
            entry.update(mode=mode, note=str(raw.get("note", "")))
        else:
            index = raw.get("index")
            if type(index) is not int or not 0 <= index < len(labels if is_chart else node["items"]):
                raise ValueError("步骤 index 越界")
            entry["index"] = index
            if is_chart:
                si = raw.get("series", 0)
                if type(si) is not int or not 0 <= si < len(series):
                    raise ValueError("步骤 series 越界")
                entry["series"] = si
                if key is not None:
                    data = _result(key, results)
                    entry["value"] = data.get("score", data.get("value"))
                elif "value" in raw:
                    entry["value"] = number(raw["value"], "value")
            elif key is not None:
                data = _result(key, results)
                entry["text"] = str(raw.get("prefix", "")) + data["label"]
            elif "text" in raw:
                entry["text"] = str(raw["text"])
        steps.append(entry)
    if pending:
        raise ValueError("replace 后需要 reveal 显示重算结果")
    node["steps"] = steps
