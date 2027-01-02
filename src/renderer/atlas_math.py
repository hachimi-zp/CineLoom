"""Absolute-time equivalents of core.js and spatial_atlas.js for the GPU compositor."""
import math
import re
from functools import lru_cache


@lru_cache(maxsize=256)
def _curve(spec):
    spec = {"ae_snap": "100/100", "ae_charge": "100/33", "ae_glide": "33/100",
            "ae_cue_out": "0/100", "ae_drop_in": "100/0"}.get(spec, spec)
    pair = re.fullmatch(r"(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)", spec.strip())
    if pair:
        a, b = map(float, pair.groups())
        if max(a, b) <= 100:
            return a/100, 0, 1-b/100, 1
    css = re.fullmatch(r"cubic-bezier\(([^()]+)\)", spec.strip())
    if css:
        try:
            x, y, u, v = map(float, css[1].split(","))
            if 0 <= x <= 1 and 0 <= u <= 1 and math.isfinite(y) and math.isfinite(v):
                return x, y, u, v
        except ValueError:
            pass


def apply_ease(t, spec):
    t = max(0, min(1, t))
    if t in (0, 1) or spec == "linear":
        return t
    if spec == "ease_in":
        return t**3
    if spec == "ease_out":
        return 1-(1-t)**3
    if spec == "ease_out_back":
        return 1+2.65*(t-1)**3+1.65*(t-1)**2
    curve = _curve(spec or "")
    if not curve:
        return 2*t*t if t < .5 else 1-2*(1-t)**2
    x, y, u, v = curve

    def at(s, a, b):
        return 3*s*(1-s)*((1-s)*a+s*b)+s*s*s

    if x == 1 and u == 0:
        return at(.5+math.copysign((abs(t-.5)/4)**(1/3), t-.5), y, v)
    lo, hi, s = 0, 1, t
    for i in range(48):
        e = at(s, x, u)-t
        if e == 0 or hi-lo < 1e-12:
            break
        if e < 0:
            lo = s
        else:
            hi = s
        d = 3*((1-s)**2*x+2*s*(1-s)*(u-x)+s*s*(1-u))
        nxt = s-e/d if d > 1e-9 and i < 10 else -1
        s = nxt if lo < nxt < hi else (lo+hi)/2
    return at(s, y, v)


def shot_pose(atlas, k, w, h):
    k = {field: value for field, value in k.items() if value is not None}
    vertical = h > w
    ids = (vertical and k.get("portrait_focus")) or k.get("focus_node") or []
    if isinstance(ids, str):
        ids = [ids]
    nodes = [n for n in atlas["nodes"] if n["id"] in ids] if ids else []
    tilt = math.radians(k.get("tilt_x_deg", 34))
    yaw = math.radians(k.get("yaw_deg", -12))
    x, y, z = k.get("cam_x"), k.get("cam_y"), k.get("zoom", 1)
    if nodes:
        l = min(n["wx"]-n["w"]/2 for n in nodes)
        r = max(n["wx"]+n["w"]/2 for n in nodes)
        top = min(n["wy"]-n["h"]*(1.15 if n["kind"] == "character_standee" else .5) for n in nodes)
        bot = max(n["wy"]+(95 if n["kind"] == "character_standee" else n["h"]/2) for n in nodes)
        if x is None:
            x = (l+r)/2
        if y is None:
            y = (top+bot)/2
        c, s = abs(math.cos(yaw)), abs(math.sin(yaw))
        bw = max(120, (r-l)*c+(bot-top)*s)
        bh = max(120, ((bot-top)*c+(r-l)*s)*max(.48, math.cos(tilt)))
        fit = min(w*(.92 if vertical else .8)/bw, h*(.66 if vertical else .68)/bh)
        z = fit*(min(1.06, max(.95, z)) if vertical else z)
    elif vertical:
        z *= atlas.get("portrait_zoom", 1)
    return dict(x=x or 0, y=y or 0, z=z, tilt=tilt, yaw=yaw, lens=k.get("lens", 1.48))


def make_projector(cam, w, h):
    c, s = math.cos(cam["yaw"]), math.sin(cam["yaw"])
    ct, st = math.cos(cam["tilt"]), math.sin(cam["tilt"])
    f, z = max(w, h)*cam["lens"], cam["z"]

    def project(x, y, height=0):
        x, y, dz = (x-cam["x"])*z, (y-cam["y"])*z, height*z
        rx, ry = x*c-y*s, y*c+x*s
        depth = ry*st + dz*ct
        q = f/max(.22*f, f-depth)
        return w/2+rx*q, h*(.475 if h > w else .495)+(ry*ct-dz*st)*q, depth, z*q
    return project


def camera_at(atlas, t, w, h):
    track = atlas.get("track") or [atlas]
    prev = track[0]
    for k in track[1:]:
        if t <= k["start"]:
            break
        if t >= k["end"]:
            prev = k
            continue
        a, b = shot_pose(atlas, prev, w, h), shot_pose(atlas, k, w, h)
        u = (t-k["start"])/(k["end"]-k["start"])
        move = k.get("move")
        p = apply_ease(u, k.get("ease") or ("56/70" if move else "100/100"))
        arch = 4*p*(1-p)
        dx, dy = b["x"]-a["x"], b["y"]-a["y"]
        dist = math.hypot(dx, dy)
        bend = k.get("arc", min(310, .21*dist) if move == "sweep" else 0)*arch/(dist or 1)
        cur = {j: a[j]+(b[j]-a[j])*p for j in a}
        cur["x"] -= dy*bend
        cur["y"] += dx*bend
        cur["z"] *= 1+(k.get("dolly", {"dive": .48, "sweep": .87}.get(move, 1))-1)*arch
        if move == "rebound":
            kick = math.sin(math.pi*u)**2*max(0, u-.34)**2
            cur["x"] += dx*.85*kick
            cur["y"] += dy*.85*kick
            cur["z"] *= 1+.7*kick
        if move == "orbit":
            cur["yaw"] += arch*.34
        if pivot := k.get("pivot"):
            i = make_projector(a, w, h)(*pivot)
            j = make_projector(b, w, h)(*pivot)
            sx = i[0]+(j[0]-i[0])*p-w/2
            sy = i[1]+(j[1]-i[1])*p-h*(.475 if h > w else .495)
            cs = math.cos(cur["tilt"])
            den = cs+sy*math.sin(cur["tilt"])/(max(w, h)*cur["lens"])
            if min(cs, den) > .05:
                rx, ry = sx*cs/den, sy/den
                c, s = math.cos(cur["yaw"]), math.sin(cur["yaw"])
                cur["x"] = pivot[0]-(rx*c+ry*s)/cur["z"]-dy*bend
                cur["y"] = pivot[1]-(ry*c-rx*s)/cur["z"]+dx*bend
        return cur
    return shot_pose(atlas, prev, w, h)


def moving(atlas, t):
    def active(k):
        return k["start"] <= t < k["end"]
    if any(active(k) for tr in atlas.get("prop_tracks", ()) for k in tr["keys"]):
        return True
    if any(active(k) for k in atlas.get("track", [])[1:]):
        return True
    for n in atlas["nodes"]:
        if any(active(k) for key in ("steps", "graphics") for k in n.get(key, ())):
            return True
        if not n.get("present") and n["enter"] <= t < n["enter"]+(.52 if n["kind"] == "character_standee" else .48):
            return True
        if n.get("eliminated_abs") is not None and n["eliminated_abs"] <= t < n["eliminated_abs"]+.36:
            return True
    return any(active(m) and (not m.get("ramp") or min(t-m["start"], m["end"]-t) < m["ramp"])
               for m in atlas.get("motion", ()))
