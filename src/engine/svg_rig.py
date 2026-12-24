"""CineLoom P2-1 局部部件分层 SVG 骨骼解析器（Layered SVG Rig）。

约定极简语义分组规范：
在任意纯黑剪影 SVG 中，只要把需要独立微动的部件放进带语义 ID 的 `<g>` 分组，引擎会自动将其与主体拆分，
在保持原 `viewBox` 像素级严丝合缝的前提下，为每个部件施加专属电影动效：
  - `cloak` / `flag` / `sail`  : 迎风起伏、布料切变飘动
  - `foliage`                  : 树冠/枝叶随风摇曳
  - `flame` / `exhaust`        : 烛火/灯芯/尾焰高频闪烁 + 自动叠加局部暖光晕
  - `wheel`                    : 车轮/星仪轨道匀速旋转
  - `wing`                     : 羽翼/翼帆节律扇动
  - `pendulum`                 : 钟摆/吊灯优雅摆动

支持在 `<g>` 上通过 `data-pivot="0.5,0.4"`（归一化 0~1）手动指定轴心；未指定时自动按图形坐标质心估算。
"""

from __future__ import annotations

import base64
import copy
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

RIG_ROLES = (
    "cloak",
    "flag",
    "sail",
    "foliage",
    "flame",
    "exhaust",
    "wheel",
    "wing",
    "pendulum",
    "accent",
    "scarf",
    # V7.0 / V7.1 扁平与 VTracer 角色骨骼分层角色
    "hair_flow",
    "hair_back",
    "hair_front",
    "ribbon",
    "accessory",
    "prop",
    "head",
    "arm_left",
    "arm_right",
    "tail",
)
_BACK_Z_ROLES = {"hair_flow", "hair_back", "tail"}
_SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", _SVG_NS)


def _match_rig_role(gid: str) -> Optional[str]:
    clean = (gid or "").strip().lower()
    if not clean:
        return None
    for role in RIG_ROLES:
        if clean == role or clean.startswith(role + "_") or clean.startswith(role + "-"):
            return role
    return None


def _parse_viewbox(root: ET.Element) -> Tuple[float, float, float, float]:
    vb = root.attrib.get("viewBox") or root.attrib.get("viewbox") or ""
    nums = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", vb)]
    if len(nums) >= 4 and nums[2] > 0 and nums[3] > 0:
        return nums[0], nums[1], nums[2], nums[3]
    w = float(re.sub(r"[^0-9.]", "", root.attrib.get("width", "400")) or 400)
    h = float(re.sub(r"[^0-9.]", "", root.attrib.get("height", "480")) or 480)
    return 0.0, 0.0, max(1.0, w), max(1.0, h)


def _estimate_group_pivot(elem: ET.Element, vb: Tuple[float, float, float, float], role: str) -> Tuple[float, float]:
    raw_pivot = elem.attrib.get("data-pivot", "").strip()
    if raw_pivot:
        nums = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", raw_pivot)]
        if len(nums) >= 2:
            px = nums[0] if nums[0] <= 1.0 else (nums[0] - vb[0]) / vb[2]
            py = nums[1] if nums[1] <= 1.0 else (nums[1] - vb[1]) / vb[3]
            return round(max(0.0, min(1.0, px)), 4), round(max(0.0, min(1.0, py)), 4)

    xs: List[float] = []
    ys: List[float] = []
    for node in elem.iter():
        tag = node.tag.split("}")[-1].lower()
        if tag in ("circle", "ellipse"):
            cx = float(node.attrib.get("cx", 0) or 0)
            cy = float(node.attrib.get("cy", 0) or 0)
            xs.append(cx)
            ys.append(cy)
        elif tag == "rect":
            x = float(node.attrib.get("x", 0) or 0)
            y = float(node.attrib.get("y", 0) or 0)
            w = float(node.attrib.get("width", 0) or 0)
            h = float(node.attrib.get("height", 0) or 0)
            xs.extend([x, x + w])
            ys.extend([y, y + h])
        elif tag == "path":
            d = node.attrib.get("d", "")
            # 提取绝对坐标对 (M/L/Q/C 后的数字对) 估算包围盒
            pairs = re.findall(r"(-?\d+(?:\.\d+)?)[,\s]+(-?\d+(?:\.\d+)?)", d)
            for a, b in pairs[:40]:
                vx, vy = float(a), float(b)
                if vb[0] - vb[2] <= vx <= vb[0] + vb[2] * 2 and vb[1] - vb[3] <= vy <= vb[1] + vb[3] * 2:
                    xs.append(vx)
                    ys.append(vy)
        elif tag in ("polygon", "polyline"):
            pairs = re.findall(r"(-?\d+(?:\.\d+)?)[,\s]+(-?\d+(?:\.\d+)?)", node.attrib.get("points", ""))
            for a, b in pairs[:40]:
                xs.append(float(a))
                ys.append(float(b))

    if not xs or not ys:
        return 0.5, 0.5

    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    # 按物理连接点选取更自然的旋转轴心（如旗帜/披风偏顶部边缘、火焰偏底部灯芯、车轮取正中心）
    if role in ("cloak", "flag", "sail"):
        px, py = (min_x + max_x) * 0.5, min_y + (max_y - min_y) * 0.22
    elif role in ("flame", "foliage"):
        px, py = (min_x + max_x) * 0.5, max_y
    elif role == "exhaust":
        px, py = (min_x + max_x) * 0.5, min_y
    elif role == "pendulum":
        px, py = (min_x + max_x) * 0.5, min_y
    else:
        px, py = (min_x + max_x) * 0.5, (min_y + max_y) * 0.5

    nx = max(0.0, min(1.0, (px - vb[0]) / vb[2]))
    ny = max(0.0, min(1.0, (py - vb[1]) / vb[3]))
    return round(nx, 4), round(ny, 4)


def _ensure_svg_intrinsic_size(
    elem: ET.Element,
    vb: Tuple[float, float, float, float],
    target_long_edge: float = 1024.0,
) -> None:
    """确保 SVG 根节点具备显式整数 width/height（且长边不低于 target_long_edge），
    避免 Chromium 在无 width/height 属性时退回默认 300x150 导致高细节 SVG 发糊或裁切变形。"""
    vw = max(1.0, float(vb[2]))
    vh = max(1.0, float(vb[3]))
    if "viewBox" not in elem.attrib and "viewbox" not in elem.attrib:
        elem.attrib["viewBox"] = f"{vb[0]:g} {vb[1]:g} {vw:g} {vh:g}"
    scale = max(1.0, float(target_long_edge) / max(vw, vh))
    elem.attrib["width"] = str(max(16, int(round(vw * scale))))
    elem.attrib["height"] = str(max(16, int(round(vh * scale))))


def _svg_elem_to_data_uri(elem: ET.Element) -> str:
    raw = ET.tostring(elem, encoding="utf-8", xml_declaration=False)
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"


def detect_svg_rig_parts(svg_text: str) -> List[Dict[str, str]]:
    """快速检测 SVG 文本中声明的局部部件分层分组（供审计器与元数据盘点使用）。"""
    try:
        root = ET.fromstring(svg_text.strip())
    except ET.ParseError:
        return []
    found: List[Dict[str, str]] = []
    for node in root.iter():
        if node.tag.split("}")[-1].lower() == "g":
            gid = node.attrib.get("id", "")
            role = _match_rig_role(gid)
            if role:
                found.append({"id": gid, "role": role})
    return found


def extract_svg_rig_spec(svg_path: Path) -> Optional[Dict[str, Any]]:
    """
    若 SVG 文件包含带语义 ID 的可动 `<g>` 分组，拆分为：
    `{"base": data_uri, "parts": [{"id", "role", "pivot_x", "pivot_y", "uri"}]}`；
    否则返回 None（普通静态 SVG 走原路径，零额外开销）。
    """
    if svg_path.suffix.lower() != ".svg" or not svg_path.exists():
        return None
    try:
        raw_text = svg_path.read_text(encoding="utf-8", errors="ignore").strip()
        root = ET.fromstring(raw_text)
    except Exception:
        return None

    vb = _parse_viewbox(root)
    base_root = copy.deepcopy(root)

    # 收集并从 base_root 中剥离所有顶级/嵌套 rig <g>
    parts_payload: List[Dict[str, Any]] = []

    def _strip_rigs(parent: ET.Element) -> None:
        for child in list(parent):
            tag = child.tag.split("}")[-1].lower()
            gid = child.attrib.get("id", "")
            role = _match_rig_role(gid) if tag == "g" else None
            if role:
                px, py = _estimate_group_pivot(child, vb, role)
                z_order = (child.attrib.get("data-z") or "").strip().lower()
                if z_order not in ("back", "front"):
                    z_order = "back" if role in _BACK_Z_ROLES else "front"
                part_svg = ET.Element(root.tag, dict(root.attrib))
                _ensure_svg_intrinsic_size(part_svg, vb)
                part_svg.append(copy.deepcopy(child))
                parts_payload.append(
                    {
                        "id": gid,
                        "role": role,
                        "z": z_order,
                        "pivot_x": px,
                        "pivot_y": py,
                        "uri": _svg_elem_to_data_uri(part_svg),
                    }
                )
                parent.remove(child)
            else:
                _strip_rigs(child)

    _strip_rigs(base_root)
    if not parts_payload:
        return None

    _ensure_svg_intrinsic_size(base_root, vb)
    return {
        "base": _svg_elem_to_data_uri(base_root),
        "parts": parts_payload,
    }
