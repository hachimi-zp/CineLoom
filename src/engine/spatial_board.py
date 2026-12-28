"""Compile consecutive board scenes to one seekable, absolute-time camera track."""
from math import isfinite

KINDS = {"card", "timeline_node", "character_standee", "bar_3d", "curve_plot"}


def compile_boards(scenes):
    active = None
    for sc in scenes:
        b = (sc.composition or {}).get("spatial_board")
        if b is None:
            active = None
            continue
        if not isinstance(b, dict):
            raise ValueError("spatial_board 需要对象")
        world = b.get("world", "default")
        if active != world or active is None:
            nodes, edges, keys, ids = [], [], [], set()
            style = {k: b[k] for k in ("theme", "colors") if k in b}
            active = world
        else:
            sc.transition = "none"
        start, dur = sc.start_sec, sc.end_sec - sc.start_sec

        def time(item):
            sec = float(item["t"]) if "t" in item else float(item.get("at", 0))*dur
            if not 0 <= sec <= dur:
                raise ValueError("spatial_board 事件超出本幕时长")
            return start + sec

        if b.get("theme", "paper_studio") not in ("paper_studio", "slate_lab"):
            raise ValueError("spatial_board 主题无效")
        for n in b.get("nodes", []):
            if not n.get("id") or n["id"] in ids or n.get("kind", "card") not in KINDS:
                raise ValueError("spatial_board 节点 id 缺失、重复或 kind 无效")
            if n.get("kind") == "character_standee" and not n.get("src"):
                raise ValueError("character_standee 需要 src")
            if n.get("kind") == "bar_3d" and not all(float(v) >= 0 for v in n.get("values", [])):
                raise ValueError("bar_3d 数值必须非负")
            node = {"kind": "card", "wx": 0, "wy": 0, "w": 460, "h": 320, **n, "enter": time(n)}
            for field in ("wx", "wy", "w", "h"):
                v = node[field] = float(node[field])
                if not isfinite(v) or (field in ("w", "h") and v <= 0):
                    raise ValueError("spatial_board 尺寸或坐标无效")
            ids.add(node["id"])
            nodes.append(node)
        for e in b.get("edges", []):
            if not {e["from"], e["to"]} <= ids:
                raise ValueError("spatial_board 连线引用未知节点")
            edges.append(dict(e, enter=time(e)))
        stops = b.get("camera_stops") or [b]
        for stop in stops:
            opts = {k: stop.get(k, b.get(k)) for k in
                    ("focus_node", "cam_x", "cam_y", "zoom", "tilt_x_deg", "yaw_deg", "ease")}
            focus = opts["focus_node"] or []
            if not set(focus if isinstance(focus, list) else [focus]) <= ids:
                raise ValueError("spatial_board 镜头引用未知节点")
            for field in ("cam_x", "cam_y", "zoom", "tilt_x_deg", "yaw_deg"):
                if opts[field] is not None:
                    v = opts[field] = float(opts[field])
                    if not isfinite(v) or (field == "zoom" and v <= 0):
                        raise ValueError("spatial_board 镜头参数无效")
            t = time(stop)
            length = min(float(stop.get("duration", .95)), start+dur-t) if keys else 0
            if keys and (length <= 0 or t < keys[-1]["end"] - 1e-8):
                raise ValueError("spatial_board 镜头时段重叠或时长无效")
            keys.append(dict(opts, start=t, end=t+length))
        b.update({**style, **b, "nodes": nodes, "edges": edges, "track": keys})
