"""CineLoom V11 Spatial Atlas compiler: compiles consecutive atlas_stage scenes into one seekable 3D camera track."""

from __future__ import annotations

from math import isfinite
from .atlas_direction import add_results, bind_layer, compile_props, compile_panels

ATLAS_THEMES = {"atlas_light", "paper_studio", "slate_lab", "engineering", "night_desk", "blueprint"}
CAMERA_MOVES = {"glide", "sweep", "rebound", "orbit", "dive", "follow"}
LAB_PROPS = {"tokens", "library", "puzzle", "distill", "multimodal", "agent", "reasoning"}

ATLAS_NODE_KINDS = {
    "lab_prop",
    "model_card",
    "voxel_stack",
    "gpu_prop",
    "memory_module",
    "journey_prop",
    "bracket_node",
    "leaderboard",
    "prompt_showcase",
    "character_standee",
    "card",
}

ATLAS_EDGE_STYLES = {"orthogonal", "bracket", "dashed", "straight"}


ACTION_TARGETS = {
    "read": {"card", "model_card", "bracket_node", "leaderboard"},
    "explode": {"voxel_stack", "gpu_prop"},
    "resize": {"voxel_stack"},
    "gesture": {"character_standee"},
}


def _compile_actions(items, nodes, motions, to_abs_time, scene_end):
    by_id = {n["id"]: n for n in nodes}
    for raw in items:
        if not isinstance(raw, dict):
            raise ValueError("atlas_stage 动作需要对象")
        kind, target = raw.get("type"), raw.get("target")
        node = by_id.get(target)
        if not node or node["kind"] not in ACTION_TARGETS.get(kind, set()):
            raise ValueError(f"atlas_stage 动作或目标无效 {kind} / {target}")
        start = to_abs_time(raw)
        length = float(raw.get("duration", 1.5))
        end = start + length
        if not isfinite(length) or length <= 0 or start < node["enter"] - 1e-6 or end > scene_end + 1e-6:
            raise ValueError(f"atlas_stage 动作时段无效 {target}")
        for prev in motions:
            if prev["type"] == kind and (kind == "read" or prev["target"] == target):
                if start < prev["end"] - 1e-6 and end > prev["start"] + 1e-6:
                    raise ValueError(f"atlas_stage 动作重叠 {target}")
        action = {**raw, "start": start, "end": end}
        if kind in ("read", "explode"):
            ramp = float(raw.get("ramp", min(.58, length / 2)))
            if not 0 < ramp <= length / 2:
                raise ValueError("atlas_stage ramp 应在半个动作时长以内")
            action["ramp"] = ramp
        if kind == "resize":
            scale = float(raw["scale"])
            if not 0 < scale <= 8:
                raise ValueError("atlas_stage scale 无效")
            action["scale"] = scale
        if kind == "gesture" and raw.get("gesture", "nod") not in ("wave", "nod", "talk"):
            raise ValueError("atlas_stage 手势无效")
        if kind == "gesture":
            node["rigged"] = True
        motions.append(action)
    motions.sort(key=lambda m: m["start"])


def compile_atlases(scenes, subtitles=()):
    """Compile consecutive `composition.atlas_stage` scenes sharing a `world` into one absolute-time 3D world."""
    active_world = None
    nodes = edges = spines = keys = motions = None
    ids = None
    style = None

    from .takes import compile_take
    axis = {}
    for sc in scenes:
        atlas = (sc.composition or {}).get("atlas_stage")
        if atlas is None:
            axis.clear()
            active_world = None
            continue
        if not isinstance(atlas, dict):
            raise ValueError("atlas_stage 需要对象")

        world = str(atlas.get("world", "default"))
        if active_world != world or active_world is None:
            nodes, edges, spines, keys, ids, motions = [], [], [], [], set(), []
            style = {k: atlas[k] for k in ("theme", "colors", "caption_style", "portrait_zoom", "finish") if k in atlas}
            active_world = world
            live, results = {}, {}
        else:
            # Seamless shared-world camera handoff unless explicit momentum cut requested
            if sc.transition in ("crossfade", "light_leak", "dip_black", "horizontal_wipe"):
                sc.transition = "none"

        start, dur = sc.start_sec, max(0.05, sc.end_sec - sc.start_sec)

        compile_take(atlas, dur, axis)
        marks = {}
        for word in atlas.get("word_marks", []):
            sec = float(word["t"])
            if not word["text"] or not 0 <= sec < dur:
                raise ValueError("atlas_stage 词时间戳无效")
            marks.setdefault(word["text"], []).append(sec)
        for times in marks.values():
            times.sort()
        if "portrait_zoom" in atlas and not 0 < float(atlas["portrait_zoom"]) <= 4:
            raise ValueError("atlas_stage portrait_zoom 无效")

        def to_abs_time(item, default_at=0.0):
            if "on_word" in item:
                word = item["on_word"]
                occurrence = item.get("occurrence", 1)
                if type(occurrence) is not int or not 1 <= occurrence <= len(marks.get(word, [])):
                    raise ValueError(f"atlas_stage 未命中词时间戳 {word}")
                sec = marks[word][occurrence - 1] + float(item.get("offset", 0))
            elif "on_keyword" in item or "on_line" in item:
                from .timeline import _resolve_trigger_time, _dialogue_subtitles
                subs = [s for s in subtitles if s.scene_index == sc.index] or _dialogue_subtitles([sc])
                if not subs:
                    raise ValueError("atlas_stage 关键词触发需要字幕")
                sec = _resolve_trigger_time(item, start, start + dur, subs, default_at) - start
            elif "t" in item:
                sec = float(item["t"])
            else:
                sec = float(item.get("at", default_at)) * dur
            if not -1e-6 <= sec <= dur + 1e-6:
                raise ValueError(f"atlas_stage 事件时间 {sec:.2f}s 超出本幕时长 {dur:.2f}s")
            return start + max(0.0, min(dur, sec))

        if atlas.get("finish", "flat") not in ("flat", "studio"):
            raise ValueError("atlas_stage finish 无效")
        if atlas.get("theme", "atlas_light") not in ATLAS_THEMES:
            raise ValueError("atlas_stage 主题无效")

        compile_props(atlas, live, to_abs_time, start, start+dur)
        compile_panels(atlas, to_abs_time, start+dur)
        add_results(results, atlas)
        for raw in atlas.get("nodes", []):
            if not isinstance(raw, dict):
                raise ValueError("atlas_stage 节点必须为对象")
            nid = raw.get("id")
            kind = raw.get("kind", "card")
            if not nid or nid in ids or kind not in ATLAS_NODE_KINDS:
                raise ValueError(f"atlas_stage 节点 id 缺失、重复或 kind 无效: {nid!r} / {kind!r}")
            if kind == "character_standee" and not raw.get("src"):
                raise ValueError(f"character_standee({nid}) 需要 src")

            defaults = {
                "model_card": (420, 260),
                "voxel_stack": (240, 220),
                "gpu_prop": (320, 180),
                "memory_module": (480, 180),
                "bracket_node": (200, 235),
                "leaderboard": (680, 390),
                "prompt_showcase": (980, 620),
                "character_standee": (380, 600),
                "card": (480, 300),
            }
            dw, dh = defaults.get(kind, (440, 280))
            node = {
                "kind": kind,
                "wx": 0.0,
                "wy": 0.0,
                "wz": 0.0,
                "w": dw,
                "h": dh,
                **raw,
                "enter": to_abs_time(raw, 0.0),
            }
            if "lifetime" in raw:
                lifetime = raw["lifetime"]
                if kind not in ("card", "model_card", "character_standee", "lab_prop") or (
                    type(lifetime) not in (int, float) or not isfinite(lifetime) or lifetime <= 0
                ):
                    raise ValueError("atlas_stage lifetime 需为正秒数并用于卡片、立牌或实验道具")
                node["leave"] = node["enter"] + lifetime
            if "graphics" in raw:
                graphics = raw["graphics"]
                if kind not in ("model_card", "card") or not isinstance(graphics, list):
                    raise ValueError("atlas_stage graphics 仅支持卡片上的图层数组")
                layers = []
                for layer in graphics:
                    if not isinstance(layer, dict) or layer.get("type") not in (
                        "text", "number", "box", "circle", "underline", "strike", "check", "stamp", "bar", "answer"
                    ):
                        raise ValueError("atlas_stage graphics 未知图层")
                    layer = bind_layer(layer, results)
                    if layer["type"] == "answer" and "bind" not in layer:
                        raise ValueError("answer 需要 bind")
                    at = to_abs_time(layer, max(0, node["enter"]-start)/dur)
                    length = float(layer.get("duration", .45))
                    if at < node["enter"]-1e-6 or not 0 < length <= start+dur-at+.001:
                        raise ValueError("atlas_stage graphics 动画时间无效")
                    for field in ("x", "y", "w", "h", "size", "angle", "value", "from", "weight", "radius"):
                        if field in layer and (type(layer[field]) not in (int, float) or not isfinite(layer[field])):
                            raise ValueError("atlas_stage graphics 参数无效")
                    if any(layer.get(f, 1) <= 0 for f in ("w", "h", "size")):
                        raise ValueError("atlas_stage graphics 尺寸无效")
                    layers.append({**layer, "start": at, "end": at+length})
                node["graphics"] = layers
            if kind == "lab_prop":
                if raw.get("prop") not in LAB_PROPS:
                    raise ValueError("atlas_stage 未知道具")
                if "words" in raw:
                    words = raw["words"]
                    if not isinstance(words, list) or not 1 <= len(words) <= 6 or not all(
                            isinstance(w, str) and 1 <= len(w) <= 2 for w in words):
                        raise ValueError("atlas_stage tokens 需要 1~6 个短词，每个最多两字")
                cycle = float(raw.get("duration", 3))
                if not .1 <= cycle <= 120:
                    raise ValueError("atlas_stage 道具时长无效")
                node.update(duration=cycle)
            if kind == "journey_prop":
                if raw.get("prop") not in ("keyboard", "earth", "servers", "tokens", "attention",
                                           "decode", "stream", "timing", "letter"):
                    raise ValueError("atlas_stage 未知的旅程道具")
                times = [float(x) for x in raw.get("beats", [])]
                if any(not 0 <= x <= dur for x in times) or times != sorted(times):
                    raise ValueError("atlas_stage 道具节拍无效")
                if raw.get("paper_story") and (
                    raw["prop"] not in ("tokens", "letter") or len(times) < 3 or times[2] <= 2.05
                ):
                    raise ValueError("atlas_stage 纸飞机叙事需要分词或回信道具及三个有效节拍")
                node.update(beats=times, origin=start, span=dur)
            if "bit_groups" in raw and (type(raw["bit_groups"]) is not int or raw["bit_groups"] not in (1, 2, 4, 8)):
                raise ValueError("atlas_stage bit_groups 仅支持 1、2、4、8")
            if "eliminated_at" in raw:
                node["eliminated_abs"] = start + max(0.0, min(dur, float(raw["eliminated_at"]) * dur))
            elif "eliminated_t" in raw:
                node["eliminated_abs"] = start + max(0.0, min(dur, float(raw["eliminated_t"])))

            for field in ("wx", "wy", "wz", "w", "h"):
                v = node[field] = float(node[field])
                if not isfinite(v) or (field in ("w", "h") and v <= 0):
                    raise ValueError(f"atlas_stage 节点 {nid} 的 {field} 无效")
            ids.add(nid)
            nodes.append(node)

        _compile_actions(atlas.get("actions", []), nodes, motions, to_abs_time, start + dur)

        for sp in atlas.get("timeline_spines", []):
            if not isinstance(sp, dict):
                raise ValueError("timeline_spines 项必须为对象")
            spines.append({
                "x1": float(sp.get("x1", -1200)),
                "y1": float(sp.get("y1", 0)),
                "x2": float(sp.get("x2", 1200)),
                "y2": float(sp.get("y2", 0)),
                "color": sp.get("color"),
                "label": sp.get("label", ""),
                "ticks": list(sp.get("ticks") or []),
                "enter": to_abs_time(sp, 0.0),
            })

        for ed in atlas.get("edges", []):
            if not isinstance(ed, dict):
                raise ValueError("atlas_stage 连线必须为对象")
            est = ed.get("style", "orthogonal")
            if est not in ATLAS_EDGE_STYLES:
                raise ValueError(f"atlas_stage 连线样式无效: {est}")
            has_from = "from" in ed
            has_to = "to" in ed
            if has_from and ed["from"] not in ids:
                raise ValueError(f"atlas_stage 连线引用未知起点节点: {ed['from']}")
            if has_to and ed["to"] not in ids:
                raise ValueError(f"atlas_stage 连线引用未知终点节点: {ed['to']}")
            if not has_from and not ("x1" in ed and "y1" in ed):
                raise ValueError("atlas_stage 连线需要 from 或 (x1, y1)")
            if not has_to and not ("x2" in ed and "y2" in ed):
                raise ValueError("atlas_stage 连线需要 to 或 (x2, y2)")
            edge = {**ed, "style": est, "enter": to_abs_time(ed, 0.0)}
            if "flow" in ed:
                edge["flow"] = float(ed["flow"])
                if not 0 < edge["flow"] <= start + dur - edge["enter"] + 1e-6:
                    raise ValueError("atlas_stage flow 时长无效")
            edges.append(edge)

        for cap in atlas.get("timed_captions", []):
            if not 0 <= float(cap["start"]) < float(cap["end"]) <= dur + .001:
                raise ValueError("atlas_stage 字幕时间越界或时长无效")
        stops = atlas.get("camera_stops") or [atlas]
        for stop in stops:
            opts = {
                k: stop.get(k, atlas.get(k))
                for k in ("focus_node", "cam_x", "cam_y", "zoom", "tilt_x_deg", "yaw_deg", "ease")
            }
            move = stop.get("move", "glide")
            if move not in CAMERA_MOVES:
                raise ValueError(f"atlas_stage 未知运镜 {move}")
            if move != "glide":
                opts["move"] = move
            if move == "orbit" and "orbit_node" not in stop:
                raise ValueError("atlas_stage orbit 需要 orbit_node")
            if move == "follow":
                flight = atlas.get("flight") or {}
                if not all(isfinite(float(flight.get(k, "nan"))) for k in ("x1", "x2", "y1", "y2", "arc")):
                    raise ValueError("atlas_stage follow 需要 flight 坐标")
                if not 0 < float(flight.get("duration", 0)) <= dur:
                    raise ValueError("atlas_stage flight 时长无效")
                opts["flight"] = {k: float(flight[k]) for k in ("x1", "x2", "y1", "y2", "arc", "duration")}
            if "orbit_node" in stop:
                target = next((n for n in nodes if n["id"] == stop["orbit_node"]), None)
                if not target:
                    raise ValueError("atlas_stage 绕行目标不存在")
                opts["pivot"] = [target["wx"], target["wy"]]
            for field, lo, hi in (("lens", .85, 3), ("arc", -2000, 2000), ("dolly", .35, 2.5)):
                if field in stop:
                    value = float(stop[field])
                    if not lo <= value <= hi:
                        raise ValueError(f"atlas_stage 镜头参数 {field} 无效")
                    opts[field] = value
            focus = opts["focus_node"] or []
            focus_list = focus if isinstance(focus, list) else [focus]
            if not set(focus_list) <= ids:
                missing = sorted(set(focus_list) - ids)
                raise ValueError(f"atlas_stage 镜头引用未知节点: {missing}")
            for field in ("cam_x", "cam_y", "zoom", "tilt_x_deg", "yaw_deg"):
                if opts[field] is not None:
                    v = opts[field] = float(opts[field])
                    if not isfinite(v) or (field == "zoom" and v <= 0):
                        raise ValueError(f"atlas_stage 镜头参数 {field} 无效")
            length = float(stop.get("duration", .95)) if keys else 0.0
            if not isfinite(length) or (keys and length <= 0):
                raise ValueError("atlas_stage 镜头时长无效")
            if "arrive_on" in stop:
                if not keys:
                    raise ValueError("atlas_stage 首个机位没有出发点，请从第二个机位使用 arrive_on")
                # Match the subtitle onset, or a supplied word mark for sub-line accuracy.
                cue = stop["arrive_on"]
                if isinstance(cue, str) and cue:
                    matches = [float(c["start"]) for c in atlas.get("timed_captions", []) if cue in c["text"]]
                    occurrence = stop.get("occurrence", 1)
                    if type(occurrence) is not int or not 1 <= occurrence <= len(matches):
                        raise ValueError(f"atlas_stage 未命中落点字幕 {cue}")
                    arrival = start + matches[occurrence - 1]
                elif isinstance(cue, dict) and "on_word" in cue:
                    arrival = to_abs_time(cue)
                else:
                    raise ValueError("atlas_stage arrive_on 需要字幕关键词或 on_word")
                earliest = max(start, keys[-1]["end"] if keys else start)
                t_stop = max(earliest, arrival - length)
                length = arrival - t_stop
                opts["cue"] = cue
            else:
                t_stop = to_abs_time(stop, 0.0)
                length = min(length, start + dur - t_stop)
            if move == "follow" and (abs(t_stop-start) > .001 or abs(length-float(flight["duration"])) > .001):
                raise ValueError("atlas_stage follow 须与 flight 同时起止")
            if keys and (length <= 0 or t_stop < keys[-1]["end"] - 1e-6):
                raise ValueError("atlas_stage 镜头时段重叠或时长无效")
            keys.append({**opts, "start": t_stop, "end": t_stop + length})

        atlas.update({
            **style,
            **atlas,
            "nodes": nodes,
            "edges": edges,
            "timeline_spines": spines,
            "track": keys,
            "motion": motions,
            "scene_start": start,
        })
