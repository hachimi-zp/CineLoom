"""Conservative, continuous visibility test for settled atlas cards.

Bounds enclose the entire move, not a fixed number of samples. Unknown paths,
raised cards, auto-fit and portrait compositions retain their dependencies.
"""
import math


def outside_card(node, keys, start, width, height):
    if (not keys or width <= height or node["kind"] not in ("card", "model_card")
            or node.get("wz") or node["enter"]+.6 > start):
        return False

    def val(k, name, default=0):
        return k[name] if k.get(name) is not None else default

    # Include the incoming segment and the last held pose before this shutter.
    first = max((i for i,k in enumerate(keys) if k["end"] <= start), default=0)
    for i in range(first, len(keys)):
        b = keys[i]
        a = keys[i-1] if i > first else b
        if a.get("focus_node") or b.get("focus_node") or b.get("pivot"):
            return False
        move = b.get("move", "glide")
        if move not in ("glide", "sweep", "rebound", "dive"):
            return False
        yaw = max(abs(val(k,"yaw_deg",-12)) for k in (a,b))
        tilt = max(abs(val(k,"tilt_x_deg",34)) for k in (a,b))
        if yaw > 45 or tilt > 70:
            return False
        yaw, tilt = math.radians(yaw), math.radians(tilt)
        x0, x1 = val(a,"cam_x"), val(b,"cam_x")
        y0, y1 = val(a,"cam_y"), val(b,"cam_y")
        span = math.hypot(x1-x0,y1-y0)
        bend = abs(val(b,"arc", min(310,.21*span) if move=="sweep" else 0))
        # rebound: .85 * sin²(pi*u) * max(0,u-.34)² <= .371
        margin = bend + (.38*span if move=="rebound" else 0) + 32
        dx = abs(node["wx"]-(x0+x1)/2)
        dy = abs(node["wy"]-(y0+y1)/2)
        rx = (node["w"]+abs(x1-x0))/2 + margin
        ry = (node["h"]+abs(y1-y0))/2 + margin
        ca, sa = math.cos(yaw), math.sin(yaw)
        # Minimum absolute rotated distance on each axis for the swept box.
        x = max(0, (dx-rx)*ca - (dy+ry)*sa)
        y = max(0, (dy-ry)*ca - (dx+rx)*sa)
        dolly = val(b,"dolly",{"sweep":.87, "dive":.48}.get(move,1))
        zoom = min(val(k,"zoom",1) for k in (a,b))*min(1,dolly)
        focal = width * min(val(k,"lens",1.48) for k in (a,b))
        if min(zoom,focal) <= 0:
            return False
        depth = (dy+ry+(dx+rx)*sa)*math.sin(tilt)
        scale = zoom/(1+depth*zoom/focal)
        if x*scale <= width*.5+110 and y*scale*math.cos(tilt) <= height*.505+110:
            return False
    return True
