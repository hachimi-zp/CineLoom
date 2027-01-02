"""CineLoom P1-3 剪影 SVG 自动体检器与规范化工具（SVG Quality Auditor）。

供 `cineloom.py --audit-svg`、`validate_project` 与 Agent Skill 闭环调用：
- 校验 XML 合法性、根标签 `<svg>`、`xmlns`、`viewBox` 与合理宽高比；
- 拦截危险标签（`<script>` / `<foreignObject>` / `on*=` 事件 / 外链 `http(s)` 图像）；
- 识别非纯黑杂色填充或过度复杂路径，支持一键 `--fix` 规范化清洗为单色电影剪影；
- 自动扫描并报告 P2-1 局部部件分层骨骼（`cloak` / `flame` / `wheel` / `flag` / `sail` / `foliage` / `wing` / `exhaust`）。
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List

if __name__ == "__main__" and not __package__:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    __package__ = "src.engine"

from ..config import CHARACTERS_DIR, SILHOUETTES_DIR
from .svg_rig import detect_svg_rig_parts

_SAFE_MONOCHROME_VALUES = {"", "none", "transparent", "#000", "#000000", "black", "currentcolor"}
_GRAPHIC_TAGS = {"path", "circle", "ellipse", "rect", "polygon", "polyline", "line"}


@dataclass
class SvgAuditResult:
    name: str
    ok: bool
    has_viewbox: bool = False
    shape_count: int = 0
    rig_parts: List[Dict[str, str]] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "ok": self.ok,
            "has_viewbox": self.has_viewbox,
            "shape_count": self.shape_count,
            "rig_parts": self.rig_parts,
            "errors": self.errors,
            "warnings": self.warnings,
        }


def audit_svg_text(svg_text: str, name: str = "inline.svg") -> SvgAuditResult:
    errors: List[str] = []
    warnings: List[str] = []
    raw = str(svg_text or "").strip()

    if not raw:
        return SvgAuditResult(name=name, ok=False, errors=["SVG 内容为空"])

    if re.search(r"<script\b|<foreignObject\b", raw, flags=re.I):
        errors.append("包含不安全标签（<script> 或 <foreignObject>）")
    if re.search(r"\son[a-z]+\s*=", raw, flags=re.I) or re.search(r"javascript\s*:", raw, flags=re.I):
        errors.append("包含内联事件处理器或 javascript: 协议")
    if re.search(r"<image\b[^>]+https?://", raw, flags=re.I):
        errors.append("禁止在 SVG 中嵌入外部 HTTP 图片链接")

    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        errors.append(f"XML 语法解析失败: {exc}")
        return SvgAuditResult(name=name, ok=False, errors=errors, warnings=warnings)

    root_tag = root.tag.split("}")[-1].lower()
    if root_tag != "svg":
        errors.append(f"根节点不是 <svg>，而是 <{root_tag}>")

    vb_raw = root.attrib.get("viewBox") or root.attrib.get("viewbox") or ""
    vb_nums = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", vb_raw)]
    has_vb = len(vb_nums) == 4 and vb_nums[2] > 0 and vb_nums[3] > 0
    if not has_vb:
        errors.append("缺少有效的 viewBox=\"minX minY width height\"")
    else:
        ratio = vb_nums[2] / vb_nums[3]
        if ratio < 0.15 or ratio > 6.5:
            warnings.append(f"viewBox 宽高比异常 ({ratio:.2f})，可能造成拉伸或留白过多")

    is_flat_character = (root.attrib.get("data-cineloom-style") or "").strip().lower() == "flat_character"
    rig_engine = (root.attrib.get("data-rig-engine") or "").strip().lower()
    is_vtracer_rig = rig_engine == "vtracer"
    is_hd_layered = rig_engine == "hd_layered"

    shape_count = 0
    colored_vals: List[str] = []
    for node in root.iter():
        tag = node.tag.split("}")[-1].lower()
        if tag in _GRAPHIC_TAGS or (is_hd_layered and tag == "image"):
            shape_count += 1
        for attr in ("fill", "stroke"):
            val = (node.attrib.get(attr) or "").strip().lower()
            if val and val not in _SAFE_MONOCHROME_VALUES and not val.startswith("url("):
                if val not in colored_vals:
                    colored_vals.append(val)

    max_shapes = 1800 if is_vtracer_rig else (260 if is_flat_character else 120)
    if shape_count == 0:
        errors.append("未找到任何矢量图形元素（path/circle/rect 等）")
    elif shape_count > max_shapes:
        warnings.append(f"矢量元素数量较多（{shape_count} 个），建议精简以保持电影剪影利落度")

    if colored_vals and not is_flat_character:
        warnings.append(f"检测到非纯黑填充/描边（{', '.join(colored_vals[:4])}），引擎虽会统一着色但建议规范为 #000")

    rig_parts = detect_svg_rig_parts(raw)
    return SvgAuditResult(
        name=name,
        ok=len(errors) == 0,
        has_viewbox=has_vb,
        shape_count=shape_count,
        rig_parts=rig_parts,
        errors=errors,
        warnings=warnings,
    )


def normalize_svg_text(svg_text: str, force_monochrome: bool = True) -> str:
    """自动修复并规范化 SVG：剥离不安全脚本/事件、补齐 xmlns & viewBox，并可选统一纯黑单色。"""
    s = str(svg_text or "").strip()
    m = re.search(r"<svg\b[^>]*>.*</svg>", s, re.S | re.I)
    if not m:
        raise ValueError("无效的 SVG 内容（缺少 <svg>...</svg>）")
    s = m.group(0)
    s = re.sub(r"<script\b[^>]*>.*?</script>", "", s, flags=re.S | re.I)
    s = re.sub(r"<foreignObject\b[^>]*>.*?</foreignObject>", "", s, flags=re.S | re.I)
    s = re.sub(r"\son[a-z]+\s*=\s*(['\"]).*?\1", "", s, flags=re.I)
    s = re.sub(r"javascript\s*:", "", s, flags=re.I)
    if "xmlns=" not in s.lower():
        s = re.sub(r"<svg\b", '<svg xmlns="http://www.w3.org/2000/svg"', s, count=1, flags=re.I)
    if "viewbox=" not in s.lower():
        s = re.sub(r"<svg\b", '<svg viewBox="0 0 400 480"', s, count=1, flags=re.I)

    if force_monochrome:
        def _clean_color(match: re.Match) -> str:
            attr, quote, val = match.group(1), match.group(2), match.group(3)
            if val.strip().lower() in _SAFE_MONOCHROME_VALUES:
                return match.group(0)
            return f"{attr}={quote}#000{quote}"

        s = re.sub(r'\b(fill|stroke)\s*=\s*(["\'])([^"\']+)\2', _clean_color, s, flags=re.I)
    return s


def audit_svg_file(path: Path) -> SvgAuditResult:
    if not path.exists():
        return SvgAuditResult(name=path.name, ok=False, errors=[f"文件不存在: {path}"])
    return audit_svg_text(path.read_text(encoding="utf-8", errors="ignore"), name=path.name)


def audit_silhouettes_dir(directory: Path | None = None, fix: bool = False, include_characters: bool = True) -> Dict[str, Any]:
    target = directory or SILHOUETTES_DIR
    results: List[Dict[str, Any]] = []
    failed = 0
    fixed_files: List[str] = []
    rigged_count = 0

    dirs_to_scan = [target]
    if include_characters and directory is None and CHARACTERS_DIR.exists():
        dirs_to_scan.append(CHARACTERS_DIR)

    for scan_dir in dirs_to_scan:
        is_char_dir = scan_dir.resolve() == CHARACTERS_DIR.resolve()
        for svg_file in sorted(scan_dir.glob("*.svg")):
            raw = svg_file.read_text(encoding="utf-8", errors="ignore")
            label_name = f"characters/{svg_file.name}" if is_char_dir else svg_file.name
            res = audit_svg_text(raw, name=label_name)
            if fix and not is_char_dir and (not res.ok or res.warnings):
                try:
                    norm = normalize_svg_text(raw, force_monochrome=True)
                    if norm != raw:
                        svg_file.write_text(norm + "\n", encoding="utf-8")
                        fixed_files.append(label_name)
                        res = audit_svg_text(norm, name=label_name)
                except ValueError:
                    pass
            if not res.ok:
                failed += 1
            if res.rig_parts:
                rigged_count += 1
            results.append(res.to_dict())

    return {
        "ok": failed == 0,
        "total_svgs": len(results),
        "failed_count": failed,
        "rigged_count": rigged_count,
        "fixed_files": fixed_files,
        "items": results,
    }


if __name__ == "__main__":
    report = audit_silhouettes_dir()
    total, failed = report["total_svgs"], report["failed_count"]
    print(f"SVG {total - failed}/{total} 通过，失败 {failed}")
    for item in report["items"]:
        if not item["ok"]:
            print(item)
    raise SystemExit(int(not report["ok"]))
