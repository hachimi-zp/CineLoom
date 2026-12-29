"""CineLoom V11 Spatial Atlas compiler: compiles consecutive atlas_stage scenes into one seekable 3D camera track."""

from __future__ import annotations

from math import isfinite

ATLAS_NODE_KINDS = {
    "model_card",
    "voxel_stack",
    "gpu_prop",
    "bracket_node",
    "leaderboard",
    "prompt_showcase",
    "character_standee",
    "card",
}

ATLAS_EDGE_STYLES = {"orthogonal", "bracket", "dashed", "straight"}


def compile_atlases(scenes):
    """Compile consecutive `composition.atlas_stage` scenes sharing a `world` into one absolute-time 3D world."""
    active_world = None
    nodes = edges = spines = keys = None
    ids = None
    style = None

    for sc in scenes:
        atlas = (sc.composition or {}).get("atlas_stage")
        if atlas is None:
            active_world = None
            continue
        if not isinstance(atlas, dict):
            raise ValueError("atlas_stage 需要对象")

        world = str(atlas.get("world", "default"))
        if active_world != world or active_world is None:
            nodes, edges, spines, keys, ids = [], [], [], [], set()
            style = {k: atlas[k] for k in ("theme", "colors", "caption_style") if k in atlas}
            active_world = world
        else:
            # Seamless shared-world camera handoff unless explicit momentum cut requested
            if sc.transition in ("crossfade", "light_leak", "dip_black", "horizontal_wipe"):
                sc.transition = "none"

        start, dur = sc.start_sec, max(0.05, sc.end_sec - sc.start_sec)

        def to_abs_time(item, default_at=0.0):
            if "t" in item:
                sec = float(item["t"])
            else:
                sec = float(item.get("at", default_at)) * dur
            if not -1e-6 <= sec <= dur + 1e-6:
                raise ValueError(f"atlas_stage 事件时间 {sec:.2f}s 超出本幕时长 {dur:.2f}s")
            return start + max(0.0, min(dur, sec))

        if atlas.get("theme", "atlas_light") not in ("atlas_light", "paper_studio", "slate_lab"):
            raise ValueError("atlas_stage 主题无效")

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
            edges.append({**ed, "style": est, "enter": to_abs_time(ed, 0.0)})

        stops = atlas.get("camera_stops") or [atlas]
        for stop in stops:
            opts = {
                k: stop.get(k, atlas.get(k))
                for k in ("focus_node", "cam_x", "cam_y", "zoom", "tilt_x_deg", "yaw_deg", "ease")
            }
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
            t_stop = to_abs_time(stop, 0.0)
            length = min(float(stop.get("duration", 0.95)), start + dur - t_stop) if keys else 0.0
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
        })
