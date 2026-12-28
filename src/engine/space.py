"""Validate the shared spatial timeline before inlining offline assets."""
import html
import json
import math
from pathlib import Path
import struct

from ..config import ASSETS_DIR


def model_path(src: str) -> Path:
    root = ASSETS_DIR.resolve()
    if not isinstance(src, str) or Path(src).is_absolute():
        raise ValueError("model 需要 assets 下的相对路径")
    path = (root / src).resolve()
    if path.suffix.lower() != ".glb" or root not in path.parents or not path.is_file():
        raise ValueError("model 必须是 assets 内的本地 GLB")
    return path


def portrait_paths(space):
    root = ASSETS_DIR.resolve()
    result = {}
    for node in space.get("nodes", []):
        if node.get("kind") != "portraits":
            continue
        for src in node["images"]:
            path = (root / src).resolve()
            if (Path(src).is_absolute() or root not in path.parents or not path.is_file()
                    or path.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp")):
                raise ValueError("space.nodes.images 需要 assets 下的本地角色图片")
            result[src] = path
    return result


def check_glb(src):
    path = model_path(src)
    with path.open("rb") as f:
        magic, version, length, size, kind = struct.unpack("<4sIII4s", f.read(20))
        if (magic != b"glTF" or version != 2 or length != path.stat().st_size
                or size > length-20 or kind != b"JSON"):
            raise ValueError("GLB 2.0 文件头无效")
        data = json.loads(f.read(size))
    if not isinstance(data, dict) or not data.get("meshes") or data.get("extensionsRequired"):
        raise ValueError("需要含网格的无扩展 GLB 2.0")
    if any("uri" in item for k in ("buffers", "images") for item in data.get(k, [])):
        raise ValueError("GLB 须内嵌所有资源")


def number(v):
    return type(v) in (int, float) and math.isfinite(v)


def validate_space(space):
    if not isinstance(space, dict):
        return ["space 必须为对象"]
    keys, nodes = space.get("keys"), space.get("nodes")
    if not isinstance(keys, list) or not keys or not isinstance(nodes, list) or not nodes:
        return ["space.keys 和 nodes 不能为空"]
    last = -1
    for k in keys:
        if (not isinstance(k, dict) or not all(number(k.get(f)) for f in ("t","x","z","zoom","yaw","tilt"))
                or not 0 <= k["t"] or k["t"] <= last or not .03 <= k["zoom"] <= 4 or not 0 <= k["tilt"] <= 80):
            return ["space.keys 需要递增时间和有效相机参数"]
        if "via" in k and not (isinstance(k["via"], list) and len(k["via"]) == 4 and all(map(number,k["via"]))):
            return ["space.keys.via 需要两组控制点坐标"]
        last = k["t"]
    names = set()
    for n in nodes:
        if (not isinstance(n, dict) or not isinstance(n.get("id"),str) or not n["id"] or n["id"] in names
                or not isinstance(n.get("label"),str) or not all(number(n.get(f)) for f in ("x","z","at"))
                or n["at"] < 0 or n.get("kind") not in ("bars","cards","tree","model","portraits")):
            return ["space.nodes 需要唯一 id、类型、标签、坐标和入场时间"]
        names.add(n["id"])
        if n["kind"] == "model":
            if (not space.get("model") or not all(number(n.get(k)) for k in ("open","close"))
                    or not n["at"] <= n["open"] < n["close"]
                    or not all(number(n.get(k,0)) for k in ("spin","spread"))):
                return ["space.model 需配置模型及拆解、复原时间"]
            continue
        count = 4 if n["kind"] == "tree" else 3
        if n["kind"] == "portraits":
            images = n.get("images")
            if not isinstance(images, list) or not 1 <= len(images) <= 3 or not all(isinstance(x,str) for x in images):
                return ["space.nodes.images 需要一至三张图片"]
            count = len(images)
            try:
                portrait_paths({"nodes":[n]})
            except (ValueError, OSError) as exc:
                return [str(exc)]
        items = n.get("items")
        if not isinstance(items,list) or len(items)!=count or not all(isinstance(x,str) for x in items):
            return [f"space.nodes.items 需要 {count} 个文字标签"]
        if n["kind"] == "bars":
            values=n.get("values")
            if not isinstance(values,list) or len(values)!=count or not all(number(x) and x>0 for x in values):
                return ["space.nodes.values 需要三个正数"]
    links=space.get("links")
    if not isinstance(links,list) or any(not isinstance(v,list) or len(v)!=3 or not number(v[2])
            or v[2]<0 or not all(isinstance(x,str) and x in names for x in v[:2]) for v in links):
        return ["space.links 引用未知节点或无效时间"]
    sound=space.get("sound",{})
    if (not isinstance(sound,dict) or not isinstance(sound.get("enabled", False),bool)
            or not number(sound.get("gain",1)) or not 0 <= sound.get("gain",1) <= 1):
        return ["space.sound 需要布尔开关及 0 到 1 的增益"]
    if "model" in space:
        try:
            check_glb(space["model"])
        except (ValueError, OSError, struct.error, TypeError) as exc:
            return [f"space.model 无效 {exc}"]
    return []


def poster_html(cov):
    title, sub = [html.escape(str(cov.get(k,""))) for k in ("title","sub")]
    return f"""<!doctype html><meta charset="utf-8"><style>
    body{{margin:0;text-align:center;background:#f5f5ed;color:#103c40;font:800 48px sans-serif;
    background-image:linear-gradient(#18383610 2px,transparent 2px),linear-gradient(90deg,#18383610 2px,transparent 2px);
    background-size:64px 64px;padding-top:246px}}
    h1{{font-size:95px;margin:30px 0}} b{{color:#008779}}
    main{{margin:220px auto;width:505px;height:505px;background:#103c40;border:22px solid #008779;
    box-shadow:26px 30px #062d35,64px 70px #ffae46;transform:scaleY(.67) rotate(-38deg);
    display:grid;grid-template-columns:repeat(6,1fr);padding:32px;gap:14px}}
    i{{background:#60dabc;border-radius:7px;box-shadow:6px 6px #087567}} i:nth-child(5n){{background:#ffbf69}}
    </style><h1>{title}</h1><b>{sub}</b><main>{'<i></i>'*36}</main>"""
