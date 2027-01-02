"""CineLoom V11 Spatial Atlas compiler: compiles consecutive atlas_stage scenes into one seekable 3D camera track."""

from __future__ import annotations

from graphlib import CycleError, TopologicalSorter
from math import isfinite
from .living_cards import compile_ink, compile_morph, mark_rect, mark_style
from .atlas_direction import add_results, bind_layer, compile_props, compile_panels
from .atlas_performance import (
    ACTION_PRESETS,
    compile_dialogue,
    compile_dialogue_camera_stops,
    compile_perform_action,
)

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
    "chart_card",
    "radar_card",
    "morph_chart",
    "layer_tower",
    "card",
}

ATLAS_EDGE_STYLES = {"orthogonal", "bracket", "dashed", "straight"}


ACTION_TARGETS = {
    "read": {"card", "model_card", "bracket_node", "leaderboard", "chart_card", "radar_card", "morph_chart"},
    "explode": {"voxel_stack", "gpu_prop", "layer_tower"},
    "resize": {"voxel_stack"},
    "gesture": {"character_standee"},
    "perform": {"character_standee"},
}


BRIDGES = {"through", "match", "whip", "wipe", "rack", "pullback"}


def compile_bridge(spec, nodes, start, end):
    """Resolve card-local marks once, before camera sampling in the stage."""
    if not isinstance(spec, dict) or not isinstance(spec.get("kind"), str) or spec["kind"] not in BRIDGES:
        raise ValueError("atlas_stage bridge 未知转场")
    kind = spec["kind"]
    result = {"kind": kind}
    if kind == "wipe" and "label" in spec:
        if not isinstance(spec["label"], str):
            raise ValueError("bridge.label 需要文字")
        result["label"] = spec["label"]
    if kind not in ("through", "match"):
        return result
    cut = spec.get("cut", .5)
    if type(cut) not in (float, int) or not .25 <= cut <= .75:
        raise ValueError("bridge.cut 需在 0.25 至 0.75 之间")
    result["cut"] = cut
    for key in ("from", "to"):
        mark = spec.get(key)
        if not isinstance(mark, list) or len(mark) != 3:
            raise ValueError(f"bridge.{key} 需要 [卡片 ID, x, y]")
        name, x, y = mark
        node = next((n for n in nodes if n["id"] == name), None)
        if not node or node["kind"] not in ("card", "model_card") or node["wz"] != 0:
            raise ValueError(f"bridge.{key} 需要桌面卡片")
        ready = node["enter"] + (0 if node.get("present") else .48)
        if ready > start or node.get("leave", float("inf")) < end:
            raise ValueError(f"bridge.{key} 卡片需在转场期间持续可见")
        if not all(type(v) in (float, int) and 0 <= v <= node[d]
                   for v, d in ((x, "w"), (y, "h"))):
            raise ValueError(f"bridge.{key} 锚点超出卡面")
        result[key] = [node["wx"] + x - node["w"]/2, node["wy"] + y - node["h"]/2]
    return result


def _asset_exists(src: str) -> bool:
    if not src:
        return False
    if src.startswith("data:"):
        return True
    from .stage_builder import resolve_asset_path
    return resolve_asset_path(src) is not None


def _compile_actions(items, nodes, motions, to_abs_time, scene_end, *, preset_lib=None, missing_poses=None):
    by_id = {n["id"]: n for n in nodes}
    lib = preset_lib if preset_lib is not None else ACTION_PRESETS
    gaps = missing_poses if missing_poses is not None else []
    for raw in items:
        if not isinstance(raw, dict):
            raise ValueError("atlas_stage 动作需要对象")
        kind, target = raw.get("type"), raw.get("target")
        node = by_id.get(target)
        if not node or node["kind"] not in ACTION_TARGETS.get(kind, set()):
            raise ValueError(f"atlas_stage 动作或目标无效 {kind} / {target}")
        if kind == "perform":
            motions.append(
                compile_perform_action(
                    raw, node, motions, to_abs_time, scene_end, lib, gaps, _asset_exists
                )
            )
            continue
        start = to_abs_time(raw)
        length = float(raw.get("duration", 1.5))
        if not isfinite(length) or length <= 0 or start < node["enter"] - 1e-6:
            raise ValueError(f"atlas_stage 动作时段无效 {target}")
        if ("on_keyword" in raw or "on_line" in raw) and start + length > scene_end and scene_end - start >= 0.15:
            length = max(0.15, scene_end - start)
        end = start + length
        if end > scene_end + 1e-6:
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


_MARKER_SOURCES = {"t", "at", "beat", "on_keyword", "on_line", "on_word", "at_marker"}


def _marker_number(value):
    if type(value) not in (int, float) or not isfinite(value):
        raise ValueError(f"atlas_stage marker 需要有限数值: {value!r}")
    return float(value)


def _compile_markers(specs, resolved, relative_time, start):
    """Resolve forward references once, without recursing through long chains."""
    if not isinstance(specs, dict):
        raise ValueError("atlas_stage markers 需要名称到时间的映射")
    graph = TopologicalSorter()
    for name, spec in specs.items():
        if not isinstance(name, str) or not name.strip():
            raise ValueError("atlas_stage marker 名称不能为空")
        graph.add(name)
        if isinstance(spec, dict):
            if len(_MARKER_SOURCES.intersection(spec)) != 1:
                raise ValueError(f"atlas_stage marker {name!r} 需要唯一时间来源")
            if "at_marker" in spec:
                parent = spec["at_marker"]
                if not isinstance(parent, str) or parent not in specs:
                    raise ValueError(f"atlas_stage marker {name!r} 引用未知 marker {parent!r}")
                graph.add(name, parent)
    try:
        order = list(graph.static_order())
    except CycleError as exc:
        raise ValueError("atlas_stage markers 循环引用: " + " -> ".join(exc.args[1])) from exc
    for name in order:
        spec = specs[name]
        if not isinstance(spec, dict):
            spec = {"t": spec}
        try:
            for key in ("t", "at", "offset", "offset_sec"):
                if key in spec:
                    _marker_number(spec[key])
            for key in ("on_keyword", "on_word"):
                if key in spec and (not isinstance(spec[key], str) or not spec[key].strip()):
                    raise ValueError(f"{key} 需要非空字符串")
            if "on_line" in spec and type(spec["on_line"]) is not int:
                raise ValueError("on_line 需要整数")
            t = relative_time(spec, marker=True)
        except (ValueError, TypeError, OverflowError) as exc:
            raise ValueError(f"atlas_stage marker {name!r}: {exc}") from exc
        resolved[name] = {"t": t, "abs": start + t}


def compile_atlases(scenes, subtitles=(), *, beat_clock=None):
    """Compile consecutive `composition.atlas_stage` scenes sharing a `world` into one absolute-time 3D world."""
    active_world = None
    nodes = edges = spines = keys = motions = None
    ids = None
    style = None

    from .takes import compile_take
    from .atlas_steps import compile_steps
    axis = {}
    hook_boundary = None
    for sc in scenes:
        atlas = (sc.composition or {}).get("atlas_stage")
        if atlas is None:
            hook_boundary = None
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
            missing_poses = []
            world_dialogue = None
        else:
            # Seamless shared-world camera handoff unless explicit momentum cut requested
            if sc.transition in ("crossfade", "light_leak", "dip_black", "horizontal_wipe"):
                sc.transition = "none"

        start, dur = sc.start_sec, max(0.05, sc.end_sec - sc.start_sec)

        # Following a full-screen opener, a time-zero subject must be visible
        # on the cut. Deliberate delayed entrances and explicit fades stay intact.
        catch_cut = hook_boundary == start and not atlas.get("allow_empty")
        hook_boundary = None
        compile_take(atlas, dur, axis)
        word_marks = {}
        for word in atlas.get("word_marks", []):
            sec = float(word["t"])
            if not word["text"] or not 0 <= sec < dur:
                raise ValueError("atlas_stage 词时间戳无效")
            word_marks.setdefault(word["text"], []).append(sec)
        for times in word_marks.values():
            times.sort()
        if "portrait_zoom" in atlas and not 0 < float(atlas["portrait_zoom"]) <= 4:
            raise ValueError("atlas_stage portrait_zoom 无效")

        def _scene_subs():
            from .timeline import _dialogue_subtitles
            return [s for s in subtitles if s.scene_index == sc.index] or _dialogue_subtitles([sc])

        def _offset_of(item):
            if "offset_sec" in item:
                return float(item["offset_sec"])
            return float(item.get("offset", 0.0))

        def _match_keyword_in_subs(kw, subs, occurrence=1, *, repeated=False):
            from ..audio.aligner import clean_for_count, strip_markers
            kw_s = str(kw or "").strip()
            kw_clean = clean_for_count(kw_s)
            hits = []
            for sub in subs:
                plain = strip_markers(sub.raw_text)
                if repeated and kw_clean:
                    # Markers count every occurrence, including repeats within a line.
                    cleaned = clean_for_count(plain)
                    pos = cleaned.find(kw_clean)
                    while pos >= 0:
                        frac = min(.95, pos / len(cleaned))
                        hits.append(sub.start_sec + (sub.end_sec - sub.start_sec) * frac)
                        pos = cleaned.find(kw_clean, pos + len(kw_clean))
                    continue
                pos = plain.find(kw_s)
                if pos >= 0:
                    prefix = len(clean_for_count(plain[:pos]))
                    total = max(1, len(clean_for_count(plain)))
                    frac = min(0.95, prefix / total)
                    hits.append(sub.start_sec + (sub.end_sec - sub.start_sec) * frac)
                elif kw_clean:
                    plain_clean = clean_for_count(plain)
                    cpos = plain_clean.find(kw_clean)
                    if cpos >= 0:
                        frac = min(0.95, cpos / max(1, len(plain_clean)))
                        hits.append(sub.start_sec + (sub.end_sec - sub.start_sec) * frac)
            if not hits or type(occurrence) is not int or not 1 <= occurrence <= len(hits):
                return None
            return hits[occurrence - 1]

        resolved = {}

        def relative_time(item, default_at=0.0, *, marker=False):
            if "at_marker" in item:
                name = item["at_marker"]
                if not isinstance(name, str) or name not in resolved:
                    raise ValueError(f"atlas_stage 未知 marker {name!r}")
                off = _marker_number(item.get("offset_sec", item.get("offset", 0.0)))
                sec = resolved[name]["t"] + off
            elif marker and "beat" in item:
                beat = _marker_number(item["beat"])
                if beat < 0 or beat_clock is None:
                    raise ValueError("beat 需要非负拍位和 bpm 或 beat_times")
                sec = beat_clock(start, beat) - start + _offset_of(item)
            else:
                sec = cue_seconds(item, default_at, marker)
            if not isfinite(sec) or not -1e-6 <= sec <= dur + 1e-6:
                raise ValueError(f"atlas_stage 事件时间 {sec:.2f}s 超出本幕时长 {dur:.2f}s")
            return max(0.0, min(dur, sec))

        def cue_seconds(item, default_at, marker):
            off = _offset_of(item)
            if "on_word" in item:
                word = item["on_word"]
                occurrence = item.get("occurrence", 1)
                if type(occurrence) is not int or not 1 <= occurrence <= len(word_marks.get(word, [])):
                    raise ValueError(f"atlas_stage 未命中词时间戳 {word}")
                sec = word_marks[word][occurrence - 1] + off
            elif "on_keyword" in item or "on_line" in item:
                subs = _scene_subs()
                if not subs:
                    raise ValueError("atlas_stage 关键词/行号触发需要字幕或台词 lines")
                if "on_keyword" in item and str(item.get("on_keyword", "")).strip():
                    hit = _match_keyword_in_subs(item["on_keyword"], subs, item.get("occurrence", 1), repeated=marker)
                    if hit is None and marker:
                        raise ValueError(f"未命中关键词 {item['on_keyword']}")
                    if hit is None:
                        from .timeline import _resolve_trigger_time
                        hit = _resolve_trigger_time({**item, "offset": 0.0}, start, start + dur, subs, default_at)
                    sec = (hit - start) + off
                else:
                    l_idx = int(item["on_line"])
                    if not 0 <= l_idx < len(subs):
                        raise ValueError(f"atlas_stage on_line={l_idx} 超出本幕句数 ({len(subs)})")
                    anchor = subs[l_idx].end_sec if item.get("end_of_line") else subs[l_idx].start_sec
                    sec = (anchor - start) + off
            elif "t" in item:
                sec = float(item["t"]) + off
            else:
                sec = float(item.get("at", default_at)) * dur + off
            return sec

        def to_abs_time(item, default_at=0.0):
            return start + relative_time(item, default_at)

        if "markers" in atlas:
            _compile_markers(atlas["markers"], resolved, relative_time, start)
            atlas["resolved_markers"] = resolved

        def resolve_ref_time(ref, offset_val=0.0, default_at=0.0):
            if isinstance(ref, str) and ref.strip():
                return to_abs_time({"on_keyword": ref.strip(), "offset": offset_val}, default_at)
            if isinstance(ref, int):
                return to_abs_time({"on_line": ref, "offset": offset_val}, default_at)
            if isinstance(ref, dict):
                merged = dict(ref)
                if offset_val and "offset" not in merged and "offset_sec" not in merged:
                    merged["offset"] = offset_val
                return to_abs_time(merged, default_at)
            raise ValueError(f"atlas_stage 声明式时间引用无效: {ref!r}")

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
                "chart_card": (560, 340),
                "radar_card": (460, 380),
                "morph_chart": (640, 480),
                "layer_tower": (340, 280),
                "card": (480, 300),
            }
            dw, dh = defaults.get(kind, (440, 280))
            if "enter_at_marker" in raw or "at_marker" in raw:
                name = raw.get("enter_at_marker", raw.get("at_marker"))
                offset = raw.get("enter_offset", raw.get("offset_sec", raw.get("offset", 0.0)))
                node_enter = to_abs_time({"at_marker": name, "offset": offset})
            elif "enter_on" in raw:
                node_enter = resolve_ref_time(raw["enter_on"], float(raw.get("enter_offset", 0.0)), 0.0)
            elif "enter_line" in raw:
                node_enter = resolve_ref_time(int(raw["enter_line"]), float(raw.get("enter_offset", 0.0)), 0.0)
            else:
                node_enter = to_abs_time(raw, 0.0)
            node = {
                "kind": kind,
                "wx": 0.0,
                "wy": 0.0,
                "wz": 0.0,
                "w": dw,
                "h": dh,
                **raw,
                "enter": node_enter,
            }
            if catch_cut and abs(node_enter-start) < 1e-6:
                node.setdefault("present", True)
            if kind == "prompt_showcase" and (raw.get("style") == "hook_slam" or raw.get("fast_hook")):
                hook_boundary = sc.end_sec
                length = min(4.0, max(2.5, dur))
                node.update(full_bleed=True, fast_hook=True, enter=start,
                            hook_end=start + dur, total_dur=length, beat1_end=min(1.8, length - .8))
            if "lifetime" in raw:
                lifetime = raw["lifetime"]
                if kind not in ("card", "model_card", "character_standee", "lab_prop") or (
                    type(lifetime) not in (int, float) or not isfinite(lifetime) or lifetime <= 0
                ):
                    raise ValueError("atlas_stage lifetime 需为正秒数并用于卡片、立牌或实验道具")
                node["leave"] = node["enter"] + lifetime
            if "paper_marks" in raw:
                marks = raw["paper_marks"]
                if (kind != "card" or not isinstance(marks, list) or not marks or
                        not raw.get("src") or raw.get("blank") or "study_sheet" in raw):
                    raise ValueError("paper_marks 需要带 src 的普通卡片和标注数组")
                node["paper_marks"] = []
                last = node_enter
                for mark in marks:
                    rect = mark_rect(mark, node, "paper_marks")
                    at = to_abs_time(mark, 0.0)
                    length = mark.get("duration", 1.2)
                    if (type(length) not in (int, float) or not isfinite(length) or
                            length <= 0 or at < last-1e-6 or at+length > start+dur+1e-6):
                        raise ValueError("paper_marks 时间需在幕内按顺序排列且不能重叠")
                    last = at + length
                    node["paper_marks"].append({"start": at, "end": last, "rect": rect,
                                                **mark_style(mark, "mark_style")})
            if "study_sheet" in raw:
                sheet = raw["study_sheet"]
                fields = ("subject", "title", "question", "formula", "condition", "coordinate", "value", "axis")
                if kind != "card" or not isinstance(sheet, dict) or not all(
                        isinstance(sheet.get(k), str) and sheet[k].strip() for k in fields):
                    raise ValueError("study_sheet 需要卡片和完整的图解标注")
                if type(sheet.get("x")) not in (int, float) or not .44 <= sheet["x"] <= .56:
                    raise ValueError("study_sheet.x 需在 0.44 至 0.56 之间以避开标注")
                node["study_sheet"] = {**sheet, "start": to_abs_time(sheet, 0.0)}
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
            if "eliminated_on" in raw:
                node["eliminated_abs"] = resolve_ref_time(
                    raw["eliminated_on"], float(raw.get("eliminated_offset", 0.0)), 0.5
                )
            elif "eliminated_line" in raw:
                node["eliminated_abs"] = resolve_ref_time(
                    int(raw["eliminated_line"]), float(raw.get("eliminated_offset", 0.0)), 0.5
                )
            elif "eliminated_at" in raw:
                node["eliminated_abs"] = start + max(0.0, min(dur, float(raw["eliminated_at"]) * dur))
            elif "eliminated_t" in raw:
                node["eliminated_abs"] = start + max(0.0, min(dur, float(raw["eliminated_t"])))

            for field in ("wx", "wy", "wz", "w", "h"):
                v = node[field] = float(node[field])
                if not isfinite(v) or (field in ("w", "h") and v <= 0):
                    raise ValueError(f"atlas_stage 节点 {nid} 的 {field} 无效")
            if "ink_marks" in node:
                compile_ink(node, to_abs_time, start, start + dur)
            if kind == "morph_chart":
                compile_morph(node, to_abs_time, start, start + dur)
            else:
                compile_steps(node, results, to_abs_time, start + dur)
            ids.add(nid)
            nodes.append(node)

        preset_lib = {**ACTION_PRESETS}
        if isinstance(atlas.get("action_presets"), dict):
            for pname, pdef in atlas["action_presets"].items():
                if not isinstance(pdef, dict):
                    raise ValueError(f"atlas_stage action_presets[{pname!r}] 需要对象")
                preset_lib[str(pname)] = pdef
        _compile_actions(
            atlas.get("actions", []),
            nodes,
            motions,
            to_abs_time,
            start + dur,
            preset_lib=preset_lib,
            missing_poses=missing_poses,
        )
        compiled_dialogue = compile_dialogue(
            atlas,
            nodes,
            motions,
            to_abs_time,
            start,
            start + dur,
            preset_lib,
            missing_poses,
            _asset_exists,
        )
        if compiled_dialogue is not None:
            world_dialogue = compiled_dialogue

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
            if "enter_on" in ed or "flow_on" in ed:
                edge_enter = resolve_ref_time(ed.get("enter_on", ed.get("flow_on")), _offset_of(ed), 0.0)
            elif "enter_line" in ed:
                edge_enter = resolve_ref_time(int(ed["enter_line"]), _offset_of(ed), 0.0)
            else:
                edge_enter = to_abs_time(ed, 0.0)
            edge = {**ed, "style": est, "enter": edge_enter}
            if "flow" in ed:
                edge["flow"] = float(ed["flow"])
                if not 0 < edge["flow"] <= start + dur - edge["enter"] + 1e-6:
                    raise ValueError("atlas_stage flow 时长无效")
            edges.append(edge)

        for cap in atlas.get("timed_captions", []):
            if not 0 <= float(cap["start"]) < float(cap["end"]) <= dur + .001:
                raise ValueError("atlas_stage 字幕时间越界或时长无效")
        stops = atlas.get("camera_stops")
        if not stops and compiled_dialogue and compiled_dialogue.get("auto_camera"):
            stops = compile_dialogue_camera_stops(compiled_dialogue, nodes)
        stops = stops or [atlas]
        for stop in stops:
            opts = {
                k: stop.get(k, atlas.get(k))
                for k in ("focus_node", "cam_x", "cam_y", "zoom", "tilt_x_deg", "yaw_deg", "ease")
            }
            if "revisit_stop" in stop:
                ref_idx = stop["revisit_stop"]
                if type(ref_idx) is not int or not 0 <= ref_idx < len(keys):
                    raise ValueError(f"atlas_stage revisit_stop={ref_idx!r} 越界 (当前共 {len(keys)} 个机位)")
                ref = keys[ref_idx]
                for rk in ("focus_node", "portrait_focus", "cam_x", "cam_y", "zoom", "tilt_x_deg", "yaw_deg", "lens"):
                    if rk not in stop and rk in ref:
                        opts[rk] = ref[rk]
                opts["revisit_stop"] = ref_idx
            if "revisit_node" in stop:
                rnid = stop["revisit_node"]
                rtarget = next((n for n in nodes if n["id"] == rnid), None)
                if not rtarget:
                    raise ValueError(f"atlas_stage revisit_node 节点不存在: {rnid!r}")
                roff = stop.get("revisit_offset") or [0.0, 0.0]
                if not isinstance(roff, (list, tuple)) or len(roff) != 2:
                    raise ValueError("atlas_stage revisit_offset 需要 [dx, dy]")
                if "cam_x" not in stop:
                    opts["cam_x"] = float(rtarget["wx"]) + float(roff[0])
                if "cam_y" not in stop:
                    opts["cam_y"] = float(rtarget["wy"]) + float(roff[1])
                opts["revisit_node"] = rnid
            if stop.get("portrait_focus"):
                focus = stop["portrait_focus"]
                if not isinstance(focus, list) or any(key not in ids for key in focus):
                    raise ValueError("portrait_focus 需要本世界节点 ID 列表")
                opts["portrait_focus"] = focus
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
                # Match timed_captions, voice-aligned scene subtitles, line index, or word mark.
                cue = stop["arrive_on"]
                if isinstance(cue, str) and cue:
                    occurrence = stop.get("occurrence", 1)
                    caps = atlas.get("timed_captions") or []
                    matches = [float(c["start"]) for c in caps if cue in c["text"]]
                    if matches:
                        if type(occurrence) is not int or not 1 <= occurrence <= len(matches):
                            raise ValueError(f"atlas_stage 未命中落点字幕 {cue}")
                        arrival = start + matches[occurrence - 1] + _offset_of(stop)
                    else:
                        subs = _scene_subs()
                        hit = _match_keyword_in_subs(cue, subs, occurrence) if subs else None
                        if hit is None:
                            raise ValueError(f"atlas_stage 未命中落点字幕 {cue}")
                        arrival = hit + _offset_of(stop)
                elif isinstance(cue, int):
                    arrival = resolve_ref_time(cue, _offset_of(stop))
                elif isinstance(cue, dict) and any(k in cue for k in ("on_word", "on_keyword", "on_line", "at_marker")):
                    arrival = to_abs_time(cue)
                else:
                    raise ValueError("atlas_stage arrive_on 需要字幕关键词、行号或 on_word/on_keyword/on_line/at_marker")
                earliest = max(start, keys[-1]["end"] if keys else start)
                t_stop = max(earliest, arrival - length)
                length = arrival - t_stop
                opts["cue"] = cue
            else:
                t_stop = float(stop["t"]) if stop.get("_abs_start") else to_abs_time(stop, 0.0)
                length = min(length, start + dur - t_stop)
            if move == "follow" and (abs(t_stop-start) > .001 or abs(length-float(flight["duration"])) > .001):
                raise ValueError("atlas_stage follow 须与 flight 同时起止")
            if keys and (length <= 0 or t_stop < keys[-1]["end"] - 1e-6):
                raise ValueError("atlas_stage 镜头时段重叠或时长无效")
            if "bridge" in stop:
                if not keys or move != "glide" or "pivot" in opts:
                    raise ValueError("bridge 仅用于非首帧的普通移镜")
                opts["bridge"] = compile_bridge(stop["bridge"], nodes, t_stop, t_stop + length)
            if "sfx" in stop:
                sfx_mode = str(stop["sfx"]).strip().lower()
                if sfx_mode not in ("auto", "none", "soft", "medium", "strong"):
                    raise ValueError(f"atlas_stage 镜头 sfx 模式无效: {sfx_mode!r}")
                opts["sfx"] = sfx_mode
            if "sfx_gain" in stop:
                sg = float(stop["sfx_gain"])
                if not isfinite(sg) or not 0.0 <= sg <= 0.36:
                    raise ValueError(f"atlas_stage 镜头 sfx_gain 应在 0~0.36: {sg}")
                opts["sfx_gain"] = sg
            extra_stop = {
                k: stop[k]
                for k in ("dialogue_shot", "speaker", "axis_order")
                if k in stop
            }
            keys.append({**opts, **extra_stop, "start": t_stop, "end": t_stop + length})

        compiled_silence = []
        for sw in atlas.get("sfx_silence_windows", []):
            if not isinstance(sw, dict):
                raise ValueError("atlas_stage sfx_silence_windows 项需要对象")
            sw_start = to_abs_time(sw) if any(k in sw for k in ("t", "at", "on_line", "on_keyword", "on_word", "at_marker")) else start + float(sw.get("start", 0.0))
            if "end" in sw:
                sw_end = start + float(sw["end"])
            else:
                sw_end = sw_start + float(sw.get("duration", 0.0))
            if not isfinite(sw_start) or not isfinite(sw_end) or sw_end <= sw_start or sw_start < start - 1e-6 or sw_end > start + dur + 1e-6:
                raise ValueError("atlas_stage sfx_silence_windows 时段无效")
            compiled_silence.append({
                "start": sw_start,
                "end": sw_end,
                "reason": str(sw.get("reason") or "silence_window"),
            })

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
        if compiled_silence:
            atlas["sfx_silence_windows"] = compiled_silence
        if world_dialogue is not None:
            atlas["dialogue"] = world_dialogue
        if missing_poses:
            atlas["missing_poses"] = list(missing_poses)
