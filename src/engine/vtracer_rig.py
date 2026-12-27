"""CineLoom V7.1 分层 VTracer 矢量化 + 防撕裂补边自动绑骨 + Multi-Pose 角色包引擎。

核心工程范式（解决“直接 VTracer 全彩碎裂”与“绑骨旋转露白缝”两大硬坑）：
  1. 预处理：智能去底（保留原生 Alpha / 四边泛洪去白底 / 自动清理角落 UI 按钮与淡水印）；
     支持三种风格预设：
       - `flat` : 3~5 色无眼扁平剪影图（超高还原、极轻 30~70 KB）
       - `cel`  : 社区全彩二次元二创图（保边平滑 + 8~14 色赛璐璐压色，100% 保留五官发型衣饰还原度且无渐变碎点）
       - `raw`  : 原图高保真直接 VTracer（最高细节，最多 24 色）
  2. 先在图像层拆骨，再分层进 VTracer（而非让 LLM 硬改几千行 SVG 路径）：
       - 自动识别独立悬浮饰品（如漂浮四角星 `accessory`）、外围飘逸长发/翼尾（`hair_back`，z="back"）、
         主体躯干（`base`），以及可选的颈部自动分割（`head`）；
       - 支持 `--layers-dir <目录>` 直接导入 SAM2 / PS 拆好的透明 PNG 分层（`hair_back.png` / `wings.png` / `body.png` / `head.png` / `arm_left.png` / `arm_right.png` / `hair_front.png` / `accessory.png`）；
  3. 抗撕裂色彩外扩补边（Occlusion Bleed-Pad）：
       - `hair_back` 与被遮挡层在交界处向主体内侧自动扩充 10~12px 同色像素；
       - 旋转、微风 14 带波浪或点头时，接缝处 **永不露白洞**；
  4. Multi-Pose 角色包协议（`assets/character_packs/<char_id>/`）：
       - 同一角色可存放多个姿态的分层骨骼 SVG（`stand.svg` / `hold_book.svg` / `climb_pick.svg` / `present.svg`）+ `pack.json`；
       - CineLoom 剧本中的 `actors[]` 与 `diagonal_split` 自动优先加载对应角色包，未安装角色包时无缝回退内置纯矢量小人。
"""

from __future__ import annotations

import base64
import io
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageFilter

from ..config import CHARACTER_PACKS_DIR, CHARACTERS_DIR
from .character_svg import (
    _binary_dilate,
    _binary_erode,
    _connected_components,
    _extract_foreground_mask,
    _quantize_palette,
    _rgb_to_hex,
    convert_image_to_character_svg,
)

try:
    import vtracer as _vtracer
except Exception:
    _vtracer = None

LAYER_Z_ORDER = {
    "wing_left": ("back", 0),
    "wing_right": ("back", 1),
    "wing": ("back", 2),
    "wings": ("back", 2),
    "tail": ("back", 3),
    "hair_back": ("back", 4),
    "hair_flow": ("back", 5),
    "cloak": ("back", 6),
    "base": ("base", 10),
    "body": ("base", 10),
    "torso": ("base", 10),
    "arm_left": ("front", 14),
    "arm_right": ("front", 15),
    "head": ("front", 18),
    "hair_front": ("front", 20),
    "ribbon": ("front", 22),
    "accessory": ("front", 24),
    "prop": ("front", 26),
}


def has_vtracer() -> bool:
    return _vtracer is not None


def _clean_corner_ui_icons(rgba: np.ndarray, fg: np.ndarray) -> np.ndarray:
    """自动剔除手机截图边缘常见的孤立圆形返回按钮等 UI 悬浮件（面积极小且紧贴角落）。"""
    h, w = fg.shape
    total_fg = max(1, int(np.sum(fg)))
    out_fg = fg.copy()
    comps = _connected_components(fg, min_area=12)
    if len(comps) <= 1:
        return out_fg

    for cmask, area, (x0, y0, x1, y1) in comps:
        ratio = area / total_fg
        if ratio > 0.045:
            continue
        bw = x1 - x0 + 1
        bh = y1 - y0 + 1
        aspect = bw / max(1, bh)
        # 紧贴左右下角且接近正圆/方形的暗色孤立按钮（如手机截图返回键）
        touches_edge = (x0 <= 3 or x1 >= w - 4) and (y0 >= int(h * 0.42))
        if touches_edge and 0.65 <= aspect <= 1.45:
            # 检查内部平均亮度：纯黑灰按钮而非鲜艳发饰/星星
            sub_rgb = rgba[y0 : y1 + 1, x0 : x1 + 1, :3][cmask].astype(np.float32)
            sat = float(np.mean((np.max(sub_rgb, axis=1) - np.min(sub_rgb, axis=1)) / np.maximum(1.0, np.max(sub_rgb, axis=1))))
            lum = float(np.mean(0.299 * sub_rgb[:, 0] + 0.587 * sub_rgb[:, 1] + 0.114 * sub_rgb[:, 2]))
            if sat < 0.22 and lum < 115.0:
                out_fg[y0 : y1 + 1, x0 : x1 + 1][cmask] = False
    return out_fg


def _cel_flatten_rgb(rgb: np.ndarray, fg: np.ndarray, max_colors: int = 10, smooth_strength: int = 1) -> np.ndarray:
    """保边赛璐璐预处理：保留五官/发丝清晰轮廓，同时压平噪点与柔光渐变，防止 VTracer 产生几千块碎色斑。"""
    pil = Image.fromarray(rgb.astype(np.uint8))
    if smooth_strength >= 2:
        pil = pil.filter(ImageFilter.MedianFilter(size=5)).filter(ImageFilter.ModeFilter(size=3))
    elif smooth_strength == 1:
        pil = pil.filter(ImageFilter.MedianFilter(size=3))
    s_rgb = np.array(pil, dtype=np.float32)

    k = max(3, min(18, int(max_colors)))
    # PIL MEDIANCUT 在全彩二次元立绘上对肤色/异瞳/发丝高光保真度极高
    fg_img = Image.fromarray(s_rgb.astype(np.uint8))
    quant = fg_img.quantize(colors=k, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")
    q_rgb = np.array(quant, dtype=np.uint8)
    out = rgb.copy().astype(np.uint8)
    out[fg] = q_rgb[fg]
    return out


def _smart_anime_matting_and_defringe(
    rgba: np.ndarray,
    *,
    bg_tol: float = 18.0,
    crop_watermark: bool = True,
    punch_interior_holes: bool = True,
    defringe: bool = True,
) -> Tuple[np.ndarray, np.ndarray]:
    """发丝级二次元智能抠图 + 封闭纯白空气洞剔除（严格保护白裙/白翼/银饰/眼高光）+ 2px 暗底抗白边去污。

    返回 `(matted_rgba, fg_bool_mask)`。
    """
    h, w, _ = rgba.shape
    out = rgba.copy()
    alpha_in = out[:, :, 3]
    rgb = out[:, :, :3].astype(np.float32)

    # 若原图已有清晰透明通道，直接保留原生透明通道
    border_alpha = np.concatenate([alpha_in[0, :], alpha_in[-1, :], alpha_in[:, 0], alpha_in[:, -1]])
    if float(np.mean(border_alpha < 180)) > 0.35:
        fg = alpha_in >= 128
        return out, fg

    fg = _extract_foreground_mask(out, bg_tol=bg_tol, crop_watermark=crop_watermark, punch_white_holes=False)
    fg = _clean_corner_ui_icons(out, fg)
    if not np.any(fg):
        return out, fg

    border_rgb = np.concatenate([rgb[0, :], rgb[-1, :], rgb[:, 0], rgb[:, -1]], axis=0)
    bg_color = np.median(border_rgb, axis=0)
    dist_bg = np.linalg.norm(rgb - bg_color[None, None, :], axis=2)
    sat = (np.max(rgb, axis=2) - np.min(rgb, axis=2)) / np.maximum(1.0, np.max(rgb, axis=2))
    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]

    # 1) 精准剔除卷发/双腿/衣袖间封闭纯白背景洞，同时保护白裙、白翼、白围裙、银玫瑰纹样与眼高光
    if punch_interior_holes:
        fys, fxs = np.nonzero(fg)
        body_y0, body_y1 = int(fys.min()), int(fys.max())
        body_x0, body_x1 = int(fxs.min()), int(fxs.max())
        body_h = max(1, body_y1 - body_y0 + 1)
        body_w = max(1, body_x1 - body_x0 + 1)
        body_cx = float(np.median(fxs))

        inner_pure_white = fg & (dist_bg <= 10.5) & (sat <= 0.045)
        hole_comps = _connected_components(inner_pure_white, min_area=14)
        for cmask, area, (x0, y0, x1, y1) in hole_comps:
            px0, py0 = max(0, x0 - 6), max(0, y0 - 6)
            px1, py1 = min(w - 1, x1 + 6), min(h - 1, y1 + 6)
            sub_m = np.zeros((py1 - py0 + 1, px1 - px0 + 1), dtype=np.bool_)
            sub_m[y0 - py0 : y1 - py0 + 1, x0 - px0 : x1 - px0 + 1] = cmask
            ring = _binary_dilate(sub_m, 5) & (~_binary_dilate(sub_m, 1))
            ring_fg = ring & fg[py0 : py1 + 1, px0 : px1 + 1]
            if int(np.sum(ring_fg)) < 10:
                continue
            r_lum = lum[py0 : py1 + 1, px0 : px1 + 1][ring_fg]
            r_sat = sat[py0 : py1 + 1, px0 : px1 + 1][ring_fg]
            med_lum = float(np.median(r_lum))
            p25_lum = float(np.percentile(r_lum, 25))
            med_sat = float(np.median(r_sat))
            dark_or_colored = float(np.mean((r_lum < 195.0) | (r_sat > 0.15)))

            is_bg_hole = (
                (dark_or_colored >= 0.52 and med_lum < 215.0)
                or (med_sat >= 0.16 and med_lum < 225.0)
                or (p25_lum < 135.0 and med_lum < 195.0)
            )
            if not is_bg_hole:
                continue

            cy_rel = (((y0 + y1) * 0.5) - body_y0) / body_h
            cx_off = abs(((x0 + x1) * 0.5) - body_cx) / body_w
            # 保护面部眼球高光/反光点
            if area < 160 and 0.06 <= cy_rel <= 0.28 and cx_off <= 0.18:
                continue
            # 保护白裙/白衣核心躯干上的银灰刺绣/白玫瑰花瓣/纽扣高光（面积小且外环低饱和）
            if area < 380 and 0.20 <= cy_rel <= 0.90 and cx_off <= 0.26 and med_sat < 0.11:
                continue

            hole_exp = _binary_dilate(sub_m, 1) & (dist_bg[py0 : py1 + 1, px0 : px1 + 1] <= 34.0)
            fg[py0 : py1 + 1, px0 : px1 + 1][hole_exp] = False

    alpha_f = fg.astype(np.float32)

    # 2) 2px 外边缘反白去污 + 柔滑 Alpha 抗锯齿（暗色舞台零白毛边）
    if defringe:
        edge_ring = fg & (~_binary_erode(fg, 2))
        ey, ex = np.nonzero(edge_ring)
        if len(ey) > 0:
            e_rgb = rgb[ey, ex]
            e_dist = dist_bg[ey, ex]
            outer_1px = fg & (~_binary_erode(fg, 1))
            o1 = outer_1px[ey, ex]
            soft_a = np.where(
                o1,
                np.clip((e_dist - 8.0) / 56.0, 0.0, 1.0),
                np.clip((e_dist - 6.0) / 36.0, 0.35, 1.0),
            )
            is_fringe = (lum[ey, ex] > 200.0) & (sat[ey, ex] < 0.25) & (e_dist < 68.0)
            eff_a = np.where(is_fringe, soft_a, 1.0)
            alpha_f[ey, ex] = eff_a
            decontam = np.clip(
                (e_rgb - (1.0 - eff_a[:, None]) * bg_color[None, :]) / np.maximum(0.18, eff_a[:, None]),
                0.0,
                255.0,
            )
            rgb[ey, ex] = np.where(is_fringe[:, None] & (eff_a[:, None] < 0.98), decontam, e_rgb)

    out[:, :, :3] = np.clip(np.round(rgb), 0, 255).astype(np.uint8)
    out[:, :, 3] = np.clip(np.round(alpha_f * 255.0), 0, 255).astype(np.uint8)
    return out, (alpha_f >= 0.35)


def _occlusion_bleed_pad(
    layer_rgba: np.ndarray,
    occluder_mask: np.ndarray,
    pad_px: int = 10,
) -> np.ndarray:
    """防撕裂核心算法：将底层部件（如 hair_back）在被上层遮挡的区域向内延展 `pad_px` 像素同色填充。

    这样当前端骨骼发生微风波浪或旋转偏移时，接缝下方永远有同色底衬，彻底消灭露白缝/露黑洞问题！
    """
    if pad_px <= 0:
        return layer_rgba
    out = layer_rgba.copy()
    orig_alpha_u8 = out[:, :, 3].copy()
    orig_mask = orig_alpha_u8 > 0
    alpha = orig_alpha_u8 > 127
    rgb = out[:, :, :3].copy()

    for _ in range(pad_px):
        # 仅向被上层遮挡且尚未填充的邻域扩散（绝不向外部透明背景溢出污染外轮廓！）
        grown = _binary_dilate(alpha, 1) & (~alpha) & occluder_mask
        if not np.any(grown):
            break
        gy, gx = np.nonzero(grown)
        h, w = alpha.shape
        for y, x in zip(gy.tolist(), gx.tolist()):
            # 寻找四邻域中已有像素的颜色
            for ny, nx in ((y, x - 1), (y, x + 1), (y - 1, x), (y + 1, x)):
                if 0 <= ny < h and 0 <= nx < w and alpha[ny, nx]:
                    rgb[y, x] = rgb[ny, nx]
                    alpha[y, x] = True
                    break

    out[:, :, :3] = rgb
    newly_grown = alpha & (~orig_mask)
    out[:, :, 3] = np.where(newly_grown, 255, orig_alpha_u8).astype(np.uint8)
    return out


def _rgba_to_vtracer_paths(
    rgba: np.ndarray,
    *,
    mode: str = "cel",
    max_colors: int = 10,
    filter_speckle: int = 6,
    layer_difference: int = 18,
    corner_threshold: int = 58,
    path_precision: int = 1,
) -> List[str]:
    """用原生 Rust VTracer 将单张透明 RGBA 图层直接转为平滑 `<path .../>` 列表。"""
    if _vtracer is None:
        raise RuntimeError("当前环境未安装 vtracer，请执行 `pip install vtracer`")

    h, w, _ = rgba.shape
    if int(np.sum(rgba[:, :, 3] > 127)) < 16:
        return []

    cfg_kwargs: Dict[str, Any] = {
        "clustering": "color-cluster",
        "hierarchical": "stacked",
        "mode": "spline",
        "filter_speckle": int(filter_speckle),
        "color_precision": 6 if mode == "flat" else 7,
        "layer_difference": int(layer_difference),
        "corner_threshold": int(corner_threshold),
        "length_threshold": 3.5 if mode == "flat" else 4.0,
        "splice_threshold": 45,
        "path_precision": int(path_precision),
        "max_colors": int(max_colors) if max_colors else None,
        "optimize": 1,
    }
    cfg = _vtracer.Config(**cfg_kwargs)
    svg_str = _vtracer.convert_pixels(rgba.tobytes(), w, h, cfg)

    try:
        root = ET.fromstring(svg_str.encode("utf-8"))
    except ET.ParseError:
        return []

    paths: List[str] = []
    for node in root:
        tag = node.tag.split("}")[-1].lower()
        if tag != "path":
            continue
        d = (node.attrib.get("d") or "").strip()
        fill = (node.attrib.get("fill") or "#000000").strip()
        tf = (node.attrib.get("transform") or "").strip()
        if not d:
            continue
        # 过滤 VTracer 偶发产生的极微小透明黑块
        if fill.lower() in ("none", "transparent"):
            continue
        tf_attr = f' transform="{tf}"' if tf else ""
        paths.append(f'<path d="{d}" fill="{fill}"{tf_attr}/>')
    return paths


def _detect_head_proportion(
    rgba: np.ndarray,
    fg: np.ndarray,
    crown_y: int,
    y_bot: int,
    cx: int,
) -> Dict[str, Any]:
    """基于面部光滑肤色连通域自动测量角色头高占比与脸宽占比，从而识别成女 / 少女 / Q版头身比。

    特点：
      - 零角色名硬编码，纯几何像素推导；
      - 同时结合 `head_height_ratio`（头顶发冠 → 下巴）与 `face_width_ratio`（脸颊 92 分位宽度），
        抵消宽发饰/窄尖下巴带来的误差；
      - 背面图、纯黑剪影或半身胸像未检测到合理正面脸部时安全回退 `proportion_scale = 1.0`。
    """
    fallback: Dict[str, Any] = {
        "head_detected": False,
        "head_height_ratio": 0.0,
        "face_width_ratio": 0.0,
        "head_scale": 0.0,
        "body_type": "standard",
        "proportion_scale": 1.0,
    }
    h, w = fg.shape
    span = max(1, y_bot - crown_y + 1)
    if span < 120 or h < int(w * 0.72):
        return fallback

    hy0 = max(0, crown_y + int(round(span * 0.03)))
    hy1 = min(h, crown_y + int(round(span * 0.21)))
    hx0 = max(0, cx - int(round(span * 0.08)))
    hx1 = min(w, cx + int(round(span * 0.08)))
    if hy1 - hy0 < 16 or hx1 - hx0 < 16:
        return fallback

    sub_rgb = rgba[hy0:hy1, hx0:hx1, :3].astype(np.float32)
    sub_fg = fg[hy0:hy1, hx0:hx1]
    r, g, b = sub_rgb[:, :, 0], sub_rgb[:, :, 1], sub_rgb[:, :, 2]
    maxc = np.maximum(np.maximum(r, g), b)
    minc = np.minimum(np.minimum(r, g), b)
    sat = (maxc - minc) / np.maximum(1.0, maxc)
    lum = 0.299 * r + 0.587 * g + 0.114 * b

    # 局部亮度梯度过滤发丝线稿、蕾丝与睫毛；要求 R-B >= 3 与 R >= G-2 以严格排除纯白/冷灰服饰与白发
    gx = np.abs(np.diff(lum, axis=1, prepend=lum[:, :1]))
    gy = np.abs(np.diff(lum, axis=0, prepend=lum[:1, :]))
    grad = np.hypot(gx, gy)

    skin = (
        sub_fg
        & (lum > 195.0)
        & ((r - b) >= 3.0)
        & (r >= g - 2.0)
        & (sat < 0.32)
        & (grad < 16.0)
    )
    min_area = max(48, int(span * span * 0.00035))
    comps = _connected_components(skin, min_area=min_area)
    if not comps:
        return fallback

    box_w = max(1.0, float(hx1 - hx0))
    box_cx = box_w * 0.5
    best_c: Optional[Tuple[np.ndarray, int, Tuple[int, int, int, int]]] = None
    best_score = -1.0
    for cm, area, (cx0, cy0, cx1, cy1) in comps:
        bw = cx1 - cx0 + 1
        bh = cy1 - cy0 + 1
        aspect = bw / max(1.0, float(bh))
        if aspect < 0.42 or aspect > 2.35:
            continue
        ccx = (cx0 + cx1) * 0.5
        ccy_abs = hy0 + (cy0 + cy1) * 0.5
        rel_y = (ccy_abs - crown_y) / float(span)
        if rel_y < 0.035 or rel_y > 0.21:
            continue
        dist_pen = abs(ccx - box_cx) / max(1.0, box_cx)
        score = float(area) / (1.0 + dist_pen * 2.5)
        if score > best_score:
            best_score = score
            best_c = (cm, area, (cx0, cy0, cx1, cy1))

    if best_c is None:
        return fallback

    cm, _, (cx0, cy0, cx1, cy1) = best_c
    full_face = np.zeros_like(skin)
    full_face[cy0 : cy1 + 1, cx0 : cx1 + 1] = cm
    row_ws: List[Tuple[int, int]] = []
    for ry in range(cy0, cy1 + 1):
        xs_r = np.nonzero(full_face[ry, :])[0]
        if len(xs_r) > 0:
            row_ws.append((ry, int(xs_r[-1] - xs_r[0] + 1)))
    if len(row_ws) < 6:
        return fallback

    ws_arr = np.array([rw for _, rw in row_ws], dtype=np.float32)
    face_w = float(np.percentile(ws_arr, 92))
    widest_ry = max(row_ws, key=lambda x: x[1])[0]
    chin_rel = widest_ry
    for ry, rw in row_ws:
        if ry >= widest_ry and rw >= 0.28 * face_w:
            chin_rel = ry
    chin_y = hy0 + chin_rel

    head_h_ratio = float(chin_y - crown_y) / float(span)
    face_w_ratio = float(face_w) / float(span)
    # 排除半身胸像或异常误检（正常全身人物头高占全身 7.5%~24%，脸宽占全身 3.8%~14%）
    if not (0.075 <= head_h_ratio <= 0.24 and 0.038 <= face_w_ratio <= 0.14):
        return fallback

    head_scale = float(np.sqrt(head_h_ratio * face_w_ratio))
    ref_head_scale = 0.098
    proportion_scale = max(0.76, min(1.22, float((ref_head_scale / head_scale) ** 0.88)))
    if head_scale <= 0.095:
        body_type = "adult"
    elif head_scale <= 0.125:
        body_type = "teen"
    else:
        body_type = "chibi"

    return {
        "head_detected": True,
        "head_height_ratio": round(head_h_ratio, 4),
        "face_width_ratio": round(face_w_ratio, 4),
        "head_scale": round(head_scale, 4),
        "body_type": body_type,
        "proportion_scale": round(proportion_scale, 4),
    }


def _measure_character_stature(
    fg: np.ndarray,
    rgba: Optional[np.ndarray] = None,
    *,
    is_bust: bool = False,
) -> Dict[str, Any]:
    """测量角色真实「头顶发冠 → 鞋底」视觉身高占比，并自动识别成女/少女头身比！

    - 自动排除呆毛/龙角/猫耳等顶部尖突，定位真实头顶发冠与鞋底基准线；
    - 当提供完整全身 `rgba` 时，自动检测脸部比例并输出 `body_type` 与 `proportion_scale`，
      使成女体型（如 7.5~8.5 头身）与少女体型（如 6~6.8 头身）同台时脸宽/肩宽/体格自然一致，
      成女自然比少女高挑，不再出现成女被硬压矮而显得过细的问题！
    """
    h, w = fg.shape
    ys, xs = np.nonzero(fg)
    if len(ys) == 0:
        return {
            "body_span_ratio": 0.90,
            "feet_pad_ratio": 0.025,
            "crown_y_ratio": 0.075,
            "head_detected": False,
            "body_type": "standard",
            "proportion_scale": 1.0,
        }

    y_top, y_bot = int(ys.min()), int(ys.max())
    fg_h = max(1, y_bot - y_top + 1)

    # 使用上半身 [4%..26%] 的水平中位数作为头部中轴 cx，避免宽裙摆/长尾拉偏中心
    uy0 = min(y_bot, y_top + int(round(fg_h * 0.04)))
    uy1 = min(h, y_top + int(round(fg_h * 0.26)) + 1)
    _, uxs = np.nonzero(fg[uy0:uy1, :])
    cx = int(round(float(np.median(uxs)))) if len(uxs) > 16 else int(round(float(np.median(xs))))

    # 优先沿头部中轴检测「连续 4 行跨越 cx 且宽 >= 0.048 * fg_h」的实心头顶弧冠
    # （精准贴合圆润头冠最高点，同时跳过细呆毛、双龙角和双猫耳！）
    min_apex_run = max(10, int(round(fg_h * 0.048)))
    center_tol = max(2, int(round(fg_h * 0.022)))
    search_end = min(y_bot, y_top + int(round(fg_h * 0.26)))
    crown_y: Optional[int] = None

    def _center_run_width(ry: int) -> int:
        if ry < 0 or ry >= h:
            return 0
        row = fg[ry, :]
        # 若 cx 正中心偶有 1~2px 缝隙，允许在 ±center_tol 内找最近实心点
        seed = -1
        if row[cx]:
            seed = cx
        else:
            for d in range(1, center_tol + 1):
                if cx - d >= 0 and row[cx - d]:
                    seed = cx - d
                    break
                if cx + d < w and row[cx + d]:
                    seed = cx + d
                    break
        if seed < 0:
            return 0
        lx = seed
        while lx > 0 and row[lx - 1]:
            lx -= 1
        rx = seed
        while rx < w - 1 and row[rx + 1]:
            rx += 1
        return rx - lx + 1

    for ry in range(y_top, max(y_top, search_end - 3) + 1):
        if all(_center_run_width(ry + k) >= min_apex_run for k in range(4)):
            crown_y = ry
            break

    # 回退：在较宽中轴带内搜索连续实心宽头颅线
    if crown_y is None:
        band_half = max(12, int(round(fg_h * 0.14)))
        bx0 = max(0, cx - band_half)
        bx1 = min(w, cx + band_half + 1)
        min_crown_run = max(10, int(round(fg_h * 0.092)))
        crown_y = y_top
        for ry in range(y_top, search_end + 1):
            row = fg[ry, bx0:bx1]
            if int(np.sum(row)) < min_crown_run:
                continue
            best_run = 0
            cur_run = 0
            for val in row.tolist():
                if val:
                    cur_run += 1
                    if cur_run > best_run:
                        best_run = cur_run
                else:
                    cur_run = 0
            if best_run >= min_crown_run:
                crown_y = ry
                break

    body_span = max(float(fg_h) * 0.65, float(y_bot - crown_y + 1))
    result: Dict[str, Any] = {
        "body_span_ratio": round(max(0.50, min(0.99, body_span / max(1, h))), 4),
        "feet_pad_ratio": round(max(0.0, min(0.25, float(h - 1 - y_bot) / max(1, h))), 4),
        "crown_y_ratio": round(max(0.0, min(0.45, float(crown_y) / max(1, h))), 4),
    }
    if rgba is not None and not is_bust:
        result.update(_detect_head_proportion(rgba, fg, crown_y, y_bot, cx))
    else:
        result.update(
            {
                "head_detected": False,
                "head_height_ratio": 0.0,
                "face_width_ratio": 0.0,
                "head_scale": 0.0,
                "body_type": "standard",
                "proportion_scale": 1.0,
            }
        )
    return result


def _estimate_mask_pivot(mask: np.ndarray, role: str) -> Tuple[float, float]:
    """根据部件掩膜几何包围盒与解剖学连接点自动推算归一化 pivot (0~1)。"""
    h, w = mask.shape
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return 0.5, 0.5
    x0, x1 = float(xs.min()), float(xs.max())
    y0, y1 = float(ys.min()), float(ys.max())
    cx = (x0 + x1) * 0.5
    cy = (y0 + y1) * 0.5

    if role in ("hair_back", "hair_flow"):
        # 发丝波浪锚定在头部下方约 40% 位置，头皮零位移，发梢自然摆动
        px, py = cx, y0 + (y1 - y0) * 0.36
    elif role == "head":
        # 头部围绕底部颈部连接点微倾
        px, py = cx, y1 - (y1 - y0) * 0.08
    elif role in ("ribbon", "cloak", "hair_front"):
        px, py = cx, y0 + (y1 - y0) * 0.14
    elif role == "wing_left":
        px, py = x1 - (x1 - x0) * 0.08, cy
    elif role == "wing_right":
        px, py = x0 + (x1 - x0) * 0.08, cy
    elif role == "arm_left":
        px, py = x1 - (x1 - x0) * 0.18, y0 + (y1 - y0) * 0.16
    elif role == "arm_right":
        px, py = x0 + (x1 - x0) * 0.18, y0 + (y1 - y0) * 0.16
    else:
        px, py = cx, cy

    return round(max(0.0, min(1.0, px / max(1, w))), 4), round(max(0.0, min(1.0, py / max(1, h))), 4)


def _segment_character_layers(
    rgba: np.ndarray,
    fg: np.ndarray,
    *,
    mode: str = "cel",
    split_head: bool = False,
) -> Tuple[Dict[str, np.ndarray], Dict[str, Tuple[float, float]]]:
    """在图像像素阶段智能拆出可动骨骼层（先拆层、再补边、最后分层 VTracer）。

    返回 `(layer_rgba_dict, pivot_dict)`，保证所有层叠加后 100% 像素级还原原角色：
      - `accessory` : 独立悬浮饰品（如漂浮四角星、外侧发饰星芒）
      - `hair_back` : 外侧与下方垂落的长发/飘带翼尾（含 10px 向内防撕裂补边！）
      - `head`      : （可选 `split_head=True` 时）通过颈部收窄检测拆出的可微倾头部（带颈部补边）
      - `base`      : 稳固的核心身躯、五官、衣领与服饰主体
    """
    h, w, _ = rgba.shape
    total_fg = max(1, int(np.sum(fg)))
    comps = _connected_components(fg, min_area=max(16, int(total_fg * 0.00025)))
    comps.sort(key=lambda c: c[1], reverse=True)

    main_mask = np.zeros((h, w), dtype=np.bool_)
    detached_acc_mask = np.zeros((h, w), dtype=np.bool_)

    if comps:
        # 最大连通域作为主身体
        mx0, my0, mx1, my1 = comps[0][2]
        main_mask[my0 : my1 + 1, mx0 : mx1 + 1] |= comps[0][0]
        # 次级独立悬浮连通域（例如 Gemini 周围漂浮的四角星、飞散花瓣/发丝）自动归入 accessory 独立浮动层！
        for cmask, area, (bx0, by0, bx1, by1) in comps[1:]:
            if area / total_fg < 0.08:
                detached_acc_mask[by0 : by1 + 1, bx0 : bx1 + 1] |= cmask
            else:
                main_mask[by0 : by1 + 1, bx0 : bx1 + 1] |= cmask
    else:
        main_mask = fg.copy()

    # 计算主体水平重心与纵轴宽度轮廓
    mys, mxs = np.nonzero(main_mask)
    y_top, y_bot = int(mys.min()), int(mys.max())
    x_left, x_right = int(mxs.min()), int(mxs.max())
    body_h = max(1, y_bot - y_top + 1)
    body_w = max(1, x_right - x_left + 1)
    cx = int(round(float(np.median(mxs))))

    # 识别自然颜色边界的飘动长发/尾翼层（绝不用硬直矩形横切画面，彻底消灭竖直拼接缝！）
    hair_back_mask = np.zeros((h, w), dtype=np.bool_)
    ribbon_mask = np.zeros((h, w), dtype=np.bool_)

    yy, xx = np.ogrid[:h, :w]

    if mode == "flat":
        # 扁平三色图（如 Claude 娘）：整块主发色自然归入 hair_back（前端 14 带波浪在 pivot_y=0.44 以上保持 0 位移，
        # 既保证头皮与脸部 100% 严丝合缝，又彻底消灭任何直线切割缝！）
        labels, centers = _quantize_palette(rgba[:, :, :3].astype(np.float32), main_mask, num_colors=3)
        sats = [
            (ci, (max(c) - min(c)) / max(1.0, max(c)) * (0.4 + int(np.sum(labels == ci)) / total_fg))
            for ci, c in enumerate(centers)
        ]
        hair_cid = max(sats, key=lambda x: x[1])[0]
        hair_back_mask = main_mask & (labels == hair_cid)
    else:
        # 全彩二创图（如 Gemini 娘 / ZipZipPipe 立绘）：按自然色彩语义分离外围彩发/尾巴像素，绝不用硬直竖线切身躯！
        rgb_f = rgba[:, :, :3].astype(np.float32)
        r_ch, g_ch, b_ch = rgb_f[:, :, 0], rgb_f[:, :, 1], rgb_f[:, :, 2]
        max_c = np.maximum(np.maximum(r_ch, g_ch), b_ch)
        min_c = np.minimum(np.minimum(r_ch, g_ch), b_ch)
        sat = (max_c - min_c) / np.maximum(1.0, max_c)
        lum = 0.299 * r_ch + 0.587 * g_ch + 0.114 * b_ch

        # 估计主体头发主色相（取上半区 y=[0.06..0.38] 中高饱和且非肤色像素的中位数 RGB）
        upper_zone = main_mask & (yy >= y_top + int(body_h * 0.05)) & (yy <= y_top + int(body_h * 0.36))
        is_skin_like = (r_ch > 185) & (g_ch > 145) & (b_ch > 125) & ((r_ch - b_ch) > 12) & (sat < 0.36)
        hair_seed = upper_zone & (sat > 0.20) & (lum > 68) & (lum < 238) & (~is_skin_like)
        if int(np.sum(hair_seed)) > 80:
            hair_ref = np.median(rgb_f[hair_seed], axis=0)
            dist_hair = np.linalg.norm(rgb_f - hair_ref[None, None, :], axis=2)
            # 属于头发/尾巴色系的像素（排除面部核心圆内，防止切到异瞳眼睛）
            head_cy = y_top + int(body_h * 0.17)
            face_rx = max(20, int(body_w * 0.14))
            face_ry = max(20, int(body_h * 0.09))
            in_face = (((xx - cx) / float(face_rx)) ** 2 + ((yy - head_cy) / float(face_ry)) ** 2) <= 1.0
            cand_hair = main_mask & (dist_hair < 88.0) & (~is_skin_like) & (~in_face)
            # 仅提取与主体核心轮廓外缘相连的完整大发束/尾巴连通块（平滑自然边界）
            cand_hair = _binary_dilate(_binary_erode(cand_hair, 1), 1) & main_mask
            min_lobe = max(140, int(total_fg * 0.008))
            for cmask, area, (bx0, by0, bx1, by1) in _connected_components(cand_hair, min_area=min_lobe):
                # 排除完全包在中间胸部的小饰品色块，只保留外侧大发簇或下方大尾巴
                lobe_cx = (bx0 + bx1) * 0.5
                lobe_cy = (by0 + by1) * 0.5
                is_outer = (bx0 < cx - body_w * 0.14) or (bx1 > cx + body_w * 0.14) or (lobe_cy > y_top + body_h * 0.58)
                if is_outer:
                    hair_back_mask[by0 : by1 + 1, bx0 : bx1 + 1] |= cmask

    # 核心主体层 = 主体减去已剥离的自然发簇/尾巴层
    base_mask = main_mask & (~hair_back_mask)

    # 可选颈部自动拆头（`split_head=True`）
    head_mask = np.zeros((h, w), dtype=np.bool_)
    neck_y = y_top + int(body_h * 0.36)
    if split_head:
        # 在 [0.22*body_h .. 0.46*body_h] 区间寻找最窄水平跨度作为颈部切分线
        best_y = neck_y
        best_w = 10**9
        for ry in range(y_top + int(body_h * 0.22), min(h - 1, y_top + int(body_h * 0.46))):
            row_xs = np.nonzero(base_mask[ry, :])[0]
            if len(row_xs) > 8:
                span = int(row_xs[-1] - row_xs[0])
                if span < best_w:
                    best_w = span
                    best_y = ry
        neck_y = best_y
        head_mask = base_mask & (yy <= neck_y)
        base_mask = base_mask & (~head_mask)

    def _mask_to_rgba(m: np.ndarray) -> np.ndarray:
        out = np.zeros_like(rgba)
        out[m] = rgba[m]
        if mode != "hd":
            out[:, :, 3] = np.where(m, 255, 0).astype(np.uint8)
        return out

    layers: Dict[str, np.ndarray] = {}
    pivots: Dict[str, Tuple[float, float]] = {}

    # 1) hair_back（带 16px 向内防撕裂补边，深入藏在 base 躯干与头部后方！）
    pad_px = 16 if mode == "hd" else 12
    if int(np.sum(hair_back_mask)) >= 80:
        hb_rgba = _mask_to_rgba(hair_back_mask)
        hb_padded = _occlusion_bleed_pad(hb_rgba, occluder_mask=base_mask | head_mask, pad_px=pad_px)
        layers["hair_back"] = hb_padded
        pivots["hair_back"] = _estimate_mask_pivot(hair_back_mask, "hair_back")

    # 2) base 核心主体（在 hd 模式下对与 hair_back 交界的 1px 内切边做柔和过渡，彻底消灭高分锯齿）
    base_rgba = _mask_to_rgba(base_mask)
    if mode == "hd" and np.any(hair_back_mask):
        seam_1px = base_mask & _binary_dilate(hair_back_mask, 1)
        base_rgba[:, :, 3] = np.where(seam_1px, (base_rgba[:, :, 3].astype(np.float32) * 0.72).astype(np.uint8), base_rgba[:, :, 3])
    if split_head and np.any(head_mask):
        base_rgba = _occlusion_bleed_pad(base_rgba, occluder_mask=head_mask, pad_px=10 if mode == "hd" else 8)
    layers["base"] = base_rgba

    # 3) 可选 head 层
    if split_head and int(np.sum(head_mask)) >= 80:
        layers["head"] = _mask_to_rgba(head_mask)
        pivots["head"] = (round(cx / max(1, w), 4), round(neck_y / max(1, h), 4))

    # 4) 悬浮饰品 / 四角星层（如 Gemini 两侧漂浮星星）
    if int(np.sum(detached_acc_mask)) >= 24:
        layers["accessory"] = _mask_to_rgba(detached_acc_mask)
        pivots["accessory"] = _estimate_mask_pivot(detached_acc_mask, "accessory")

    if int(np.sum(ribbon_mask)) >= 24:
        layers["ribbon"] = _mask_to_rgba(ribbon_mask)
        pivots["ribbon"] = _estimate_mask_pivot(ribbon_mask, "ribbon")

    return layers, pivots


def _assemble_layered_rig_svg(
    width: int,
    height: int,
    layer_paths: Dict[str, List[str]],
    pivots: Dict[str, Tuple[float, float]],
    palette_hex: Sequence[str],
) -> str:
    """按严格 Z-Order（back → base → front）组装标准 CineLoom 分层骨骼 SVG。"""
    ordered = sorted(
        layer_paths.items(),
        key=lambda kv: LAYER_Z_ORDER.get(kv[0], ("front", 25))[1],
    )
    lines: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        f'data-cineloom-style="flat_character" data-rig-engine="vtracer" '
        f'data-palette="{",".join(palette_hex[:6])}">'
    ]

    for layer_name, paths in ordered:
        if not paths:
            continue
        z_kind, _ = LAYER_Z_ORDER.get(layer_name, ("front", 25))
        if z_kind == "base":
            for p in paths:
                lines.append(f"  {p}")
        else:
            px, py = pivots.get(layer_name, (0.5, 0.5))
            lines.append(f'  <g id="{layer_name}" data-pivot="{px:.4f},{py:.4f}" data-z="{z_kind}">')
            for p in paths:
                lines.append(f"    {p}")
            lines.append("  </g>")

    lines.append("</svg>\n")
    return "\n".join(lines)


def _rgba_to_webp_data_uri(rgba: np.ndarray, quality: int = 94) -> str:
    """将单层透明 RGBA 编码为高保真无白边 WebP Data URI（体积轻巧且 100% 保留原画锐利细节）。"""
    buf = io.BytesIO()
    Image.fromarray(rgba, mode="RGBA").save(buf, format="WEBP", quality=int(quality), method=4)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/webp;base64,{b64}"


def _assemble_hd_layered_rig_svg(
    width: int,
    height: int,
    layer_rgbas: Dict[str, np.ndarray],
    pivots: Dict[str, Tuple[float, float]],
    palette_hex: Sequence[str],
) -> str:
    """将高清无损/高质透明分件封装为标准 CineLoom 分层骨骼 SVG（100% 兼容现有前端骨骼动画引擎）。"""
    ordered = sorted(
        layer_rgbas.items(),
        key=lambda kv: LAYER_Z_ORDER.get(kv[0], ("front", 25))[1],
    )
    lines: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        f'data-cineloom-style="flat_character" data-rig-engine="hd_layered" '
        f'data-palette="{",".join(palette_hex[:6])}">'
    ]
    for layer_name, lrgba in ordered:
        if not np.any(lrgba[:, :, 3] > 8):
            continue
        uri = _rgba_to_webp_data_uri(lrgba, quality=94)
        z_kind, _ = LAYER_Z_ORDER.get(layer_name, ("front", 25))
        if z_kind == "base":
            lines.append(f'  <image href="{uri}" x="0" y="0" width="{width}" height="{height}"/>')
        else:
            px, py = pivots.get(layer_name, (0.5, 0.5))
            lines.append(f'  <g id="{layer_name}" data-pivot="{px:.4f},{py:.4f}" data-z="{z_kind}">')
            lines.append(f'    <image href="{uri}" x="0" y="0" width="{width}" height="{height}"/>')
            lines.append("  </g>")
    lines.append("</svg>\n")
    return "\n".join(lines)


def rig_image_with_vtracer(
    image_path: Path,
    out_svg: Optional[Path] = None,
    *,
    mode: str = "hd",
    max_colors: int = 16,
    max_dim: int = 0,
    bg_tol: float = 18.0,
    crop_watermark: bool = True,
    split_head: bool = False,
    bust_crop: bool = False,
    character_name: str = "",
) -> Dict[str, Any]:
    """将社区二创图（平涂或高清全彩立绘）通过「发丝级抠图 → 语义拆骨 + 防撕裂内补边 → 分层骨骼封装」转为可动 SVG。

    - `mode="hd"`（默认，推荐用于全彩二次元立绘/三视图）：保留 1440px 原画锐度 + 发丝级白洞抠除 + 抗白边去污 + 高清分层 WebP-SVG；
    - `mode="flat"`（推荐用于 3~5 色无眼扁平版画图）：原生 Rust VTracer 极简纯 `<path>` 矢量；
    - `mode="cel"` / `mode="raw"`：纯 `<path>` 全彩 VTracer 矢量化。
    """
    src_path = Path(image_path).resolve()
    if not src_path.exists():
        raise FileNotFoundError(f"找不到输入角色图: {src_path}")

    norm_mode = (mode or "hd").strip().lower()
    eff_max_dim = int(max_dim) if int(max_dim or 0) > 0 else (1440 if norm_mode == "hd" else (960 if norm_mode in ("cel", "raw") else 760))

    # 非 hd 模式且未安装 vtracer 时优雅回退内置纯 NumPy 追踪器
    if norm_mode != "hd" and _vtracer is None:
        return convert_image_to_character_svg(
            src_path,
            out_path=out_svg,
            num_colors=min(6, max(3, max_colors)),
            max_dim=eff_max_dim,
            bg_tol=bg_tol,
            crop_watermark=crop_watermark,
            character_name=character_name,
            posterize_anime=(norm_mode == "cel"),
            bust_crop=bust_crop,
        )

    img = Image.open(src_path).convert("RGBA")
    ow, oh = img.size
    if bust_crop and oh > ow * 1.15:
        img = img.crop((0, 0, ow, int(oh * 0.54)))
        ow, oh = img.size

    scale = min(1.0, float(eff_max_dim) / max(1, ow, oh))
    nw = max(64, int(round(ow * scale)))
    nh = max(64, int(round(oh * scale)))
    if scale < 1.0:
        img = img.resize((nw, nh), Image.Resampling.LANCZOS)

    rgba_raw = np.array(img)
    # 统一使用发丝级智能抠图：自动抠除卷发间封闭白洞 + 保护白裙/白翼/银饰/眼高光 + 2px 抗白边去污
    rgba, fg = _smart_anime_matting_and_defringe(
        rgba_raw,
        bg_tol=bg_tol,
        crop_watermark=crop_watermark,
        punch_interior_holes=True,
        defringe=(norm_mode == "hd"),
    )
    if int(np.sum(fg)) < 120:
        raise ValueError("未能检测到有效角色前景，请确认背景干净或调小 bg_tol")

    # 紧凑裁剪并预留呼吸边距，防止动态发丝波浪越界被裁切
    ys, xs = np.nonzero(fg)
    pad = 36 if norm_mode == "hd" else 24
    x0 = max(0, int(xs.min()) - pad)
    y0 = max(0, int(ys.min()) - pad)
    x1 = min(nw - 1, int(xs.max()) + pad)
    y1 = min(nh - 1, int(ys.max()) + pad)
    rgba = rgba[y0 : y1 + 1, x0 : x1 + 1].copy()
    fg = fg[y0 : y1 + 1, x0 : x1 + 1].copy()
    ch, cw = fg.shape

    # 选饱和度最高的主色作为边缘逆光色
    def _sat_hex(hx: str) -> float:
        s = hx.lstrip("#")
        r, g, b = int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)
        return (max(r, g, b) - min(r, g, b)) / max(1.0, max(r, g, b))

    stem = (character_name or src_path.stem).strip().lower().replace(" ", "_")
    target_path = Path(out_svg) if out_svg else (CHARACTERS_DIR / f"{stem}.svg")
    target_path.parent.mkdir(parents=True, exist_ok=True)
    stature = _measure_character_stature(fg, rgba, is_bust=bust_crop)

    # ---- 分支 A：HD 原画清晰度分层骨骼模式（零模糊、零色块碎裂） ----
    if norm_mode == "hd":
        _, centers = _quantize_palette(rgba[:, :, :3].astype(np.float32), fg, num_colors=4)
        palette_hex = [_rgb_to_hex(c) for c in centers]
        layer_rgbas, pivots = _segment_character_layers(rgba, fg, mode="hd", split_head=split_head)
        svg_text = _assemble_hd_layered_rig_svg(cw, ch, layer_rgbas, pivots, palette_hex)
        target_path.write_text(svg_text, encoding="utf-8")
        rim_col = max(palette_hex, key=_sat_hex) if palette_hex else "#F5BE68"
        rig_layers = [k for k in layer_rgbas if LAYER_Z_ORDER.get(k, ("front", 25))[0] != "base"]
        return {
            "ok": True,
            "engine": "hd_layered",
            "mode": "hd",
            "asset_id": f"characters/{target_path.name}",
            "path": str(target_path),
            "width": cw,
            "height": ch,
            "file_kb": round(len(svg_text.encode("utf-8")) / 1024.0, 1),
            "path_count": len(layer_rgbas),
            "layer_path_counts": {k: 1 for k in layer_rgbas},
            "rig_layers": rig_layers,
            "pivots": pivots,
            "palette": palette_hex,
            "rim_color": rim_col,
            "stature": stature,
        }

    # ---- 分支 B：纯 <path> VTracer 矢量化模式（flat / cel / raw） ----
    if norm_mode == "flat":
        eff_colors = max(3, min(6, int(max_colors or 4)))
        labels, centers = _quantize_palette(rgba[:, :, :3].astype(np.float32), fg, num_colors=eff_colors)
        clean_rgb = np.zeros((ch, cw, 3), dtype=np.uint8)
        for ci in range(len(centers)):
            clean_rgb[labels == ci] = np.clip(np.round(centers[ci]), 0, 255).astype(np.uint8)
        rgba[:, :, :3] = clean_rgb
        palette_hex = [_rgb_to_hex(c) for c in centers]
        speckle, ldiff = 8, 24
    elif norm_mode == "cel":
        eff_colors = max(6, min(24, int(max_colors or 16)))
        rgba[:, :, :3] = _cel_flatten_rgb(rgba[:, :, :3], fg, max_colors=eff_colors, smooth_strength=0)
        _, centers = _quantize_palette(rgba[:, :, :3].astype(np.float32), fg, num_colors=4)
        palette_hex = [_rgb_to_hex(c) for c in centers]
        speckle, ldiff = 4, 16
    else:
        eff_colors = max(12, min(32, int(max_colors or 24)))
        _, centers = _quantize_palette(rgba[:, :, :3].astype(np.float32), fg, num_colors=4)
        palette_hex = [_rgb_to_hex(c) for c in centers]
        speckle, ldiff = 3, 14

    rgba[:, :, 3] = np.where(fg, 255, 0).astype(np.uint8)

    layer_rgbas, pivots = _segment_character_layers(rgba, fg, mode=norm_mode, split_head=split_head)

    layer_paths: Dict[str, List[str]] = {}
    total_paths = 0
    for lname, lrgba in layer_rgbas.items():
        paths = _rgba_to_vtracer_paths(
            lrgba,
            mode=norm_mode,
            max_colors=eff_colors,
            filter_speckle=speckle,
            layer_difference=ldiff,
            corner_threshold=56 if norm_mode == "flat" else 60,
            path_precision=1,
        )
        if paths:
            layer_paths[lname] = paths
            total_paths += len(paths)

    svg_text = _assemble_layered_rig_svg(cw, ch, layer_paths, pivots, palette_hex)
    target_path.write_text(svg_text, encoding="utf-8")

    rim_col = max(palette_hex, key=_sat_hex) if palette_hex else "#F5BE68"
    rig_layers = [k for k in layer_paths if LAYER_Z_ORDER.get(k, ("front", 25))[0] != "base"]

    return {
        "ok": True,
        "engine": "vtracer",
        "mode": norm_mode,
        "asset_id": f"characters/{target_path.name}",
        "path": str(target_path),
        "width": cw,
        "height": ch,
        "file_kb": round(len(svg_text.encode("utf-8")) / 1024.0, 1),
        "path_count": total_paths,
        "layer_path_counts": {k: len(v) for k, v in layer_paths.items()},
        "rig_layers": rig_layers,
        "pivots": pivots,
        "palette": palette_hex,
        "rim_color": rim_col,
        "stature": stature,
    }


def rig_layers_folder_with_vtracer(
    layers_dir: Path,
    out_svg: Path,
    *,
    mode: str = "hd",
    max_colors: int = 12,
    max_dim: int = 0,
) -> Dict[str, Any]:
    """将画师或 SAM2 / Photoshop 预先拆分好的透明 PNG 分层目录（如 `hair_back.png`, `body.png`, `head.png`, `arm_left.png`）
    一键封装为像素严丝合缝的 Live2D 级骨骼 SVG（支持高清无损 `hd` 与纯矢量 `cel`/`flat`）！"""
    src_dir = Path(layers_dir).resolve()
    if not src_dir.is_dir():
        raise FileNotFoundError(f"找不到分层图层目录: {src_dir}")

    pngs = sorted(src_dir.glob("*.png"))
    if not pngs:
        raise ValueError(f"目录 {src_dir} 中没有 .png 分层文件")

    norm_mode = (mode or "hd").strip().lower()
    eff_max_dim = int(max_dim) if int(max_dim or 0) > 0 else (1440 if norm_mode == "hd" else 960)

    # 统一画布尺寸与前景外框
    loaded: Dict[str, np.ndarray] = {}
    base_size: Optional[Tuple[int, int]] = None
    union_fg: Optional[np.ndarray] = None

    for p in pngs:
        role = p.stem.strip().lower()
        im = Image.open(p).convert("RGBA")
        if base_size is None:
            ow, oh = im.size
            scale = min(1.0, float(eff_max_dim) / max(1, ow, oh))
            base_size = (max(64, int(round(ow * scale))), max(64, int(round(oh * scale))))
        if im.size != base_size:
            im = im.resize(base_size, Image.Resampling.LANCZOS)
        arr = np.array(im)
        fg = arr[:, :, 3] >= 128
        if not np.any(fg):
            continue
        loaded[role] = arr
        union_fg = fg if union_fg is None else (union_fg | fg)

    if not loaded or union_fg is None:
        raise ValueError("所有 PNG 分层均为空透明图")

    ys, xs = np.nonzero(union_fg)
    pad = 24
    w0, h0 = base_size
    x0 = max(0, int(xs.min()) - pad)
    y0 = max(0, int(ys.min()) - pad)
    x1 = min(w0 - 1, int(xs.max()) + pad)
    y1 = min(h0 - 1, int(ys.max()) + pad)
    cw, ch = x1 - x0 + 1, y1 - y0 + 1

    pivots: Dict[str, Tuple[float, float]] = {}
    if norm_mode == "hd":
        layer_rgbas: Dict[str, np.ndarray] = {}
        for role, arr in loaded.items():
            sub = arr[y0 : y1 + 1, x0 : x1 + 1].copy()
            mask = sub[:, :, 3] >= 128
            layer_rgbas[role] = sub
            if LAYER_Z_ORDER.get(role, ("front", 25))[0] != "base":
                pivots[role] = _estimate_mask_pivot(mask, role)
        svg_text = _assemble_hd_layered_rig_svg(cw, ch, layer_rgbas, pivots, [])
        out_svg.parent.mkdir(parents=True, exist_ok=True)
        out_svg.write_text(svg_text, encoding="utf-8")
        return {
            "ok": True,
            "engine": "hd_layers",
            "path": str(out_svg),
            "width": cw,
            "height": ch,
            "file_kb": round(len(svg_text.encode("utf-8")) / 1024.0, 1),
            "path_count": len(layer_rgbas),
            "layer_path_counts": {k: 1 for k in layer_rgbas},
            "rig_layers": [k for k in layer_rgbas if LAYER_Z_ORDER.get(k, ("front", 25))[0] != "base"],
            "pivots": pivots,
        }

    layer_paths: Dict[str, List[str]] = {}
    total_paths = 0

    for role, arr in loaded.items():
        sub = arr[y0 : y1 + 1, x0 : x1 + 1].copy()
        mask = sub[:, :, 3] >= 128
        if norm_mode == "cel":
            sub[:, :, :3] = _cel_flatten_rgb(sub[:, :, :3], mask, max_colors=max_colors, smooth_strength=0)
        sub[:, :, 3] = np.where(mask, 255, 0).astype(np.uint8)
        paths = _rgba_to_vtracer_paths(sub, mode=norm_mode, max_colors=max_colors, filter_speckle=4, layer_difference=16)
        if paths:
            layer_paths[role] = paths
            total_paths += len(paths)
            if LAYER_Z_ORDER.get(role, ("front", 25))[0] != "base":
                pivots[role] = _estimate_mask_pivot(mask, role)

    svg_text = _assemble_layered_rig_svg(cw, ch, layer_paths, pivots, [])
    out_svg.parent.mkdir(parents=True, exist_ok=True)
    out_svg.write_text(svg_text, encoding="utf-8")

    return {
        "ok": True,
        "engine": "vtracer_layers",
        "path": str(out_svg),
        "width": cw,
        "height": ch,
        "file_kb": round(len(svg_text.encode("utf-8")) / 1024.0, 1),
        "path_count": total_paths,
        "layer_path_counts": {k: len(v) for k, v in layer_paths.items()},
        "rig_layers": [k for k in layer_paths if LAYER_Z_ORDER.get(k, ("front", 25))[0] != "base"],
        "pivots": pivots,
    }


# -------------------------------------------------------------------
# Multi-Pose 角色包协议（assets/character_packs/<char_id>/）
# -------------------------------------------------------------------
def import_character_pack_pose(
    char_id: str,
    pose_name: str,
    image_or_layers_path: Path,
    *,
    packs_root: Optional[Path] = None,
    mode: str = "hd",
    max_colors: int = 16,
    split_head: bool = False,
    bust_crop: bool = False,
) -> Dict[str, Any]:
    """将单张二创图或分层 PNG 目录导入指定角色包的特定姿态槽位（如 `claude / hold_book`）。"""
    clean_char = re.sub(r"[^a-zA-Z0-9_\-]", "_", char_id.strip().lower()).strip("_") or "custom"
    clean_pose = re.sub(r"[^a-zA-Z0-9_\-]", "_", pose_name.strip().lower()).strip("_") or "stand"
    root = packs_root or CHARACTER_PACKS_DIR
    pack_dir = root / clean_char
    pack_dir.mkdir(parents=True, exist_ok=True)

    out_svg = pack_dir / f"{clean_pose}.svg"
    src = Path(image_or_layers_path).resolve()
    if src.is_dir():
        res = rig_layers_folder_with_vtracer(src, out_svg, mode=mode, max_colors=max_colors)
    else:
        res = rig_image_with_vtracer(
            src,
            out_svg=out_svg,
            mode=mode,
            max_colors=max_colors,
            split_head=split_head,
            bust_crop=bust_crop,
            character_name=clean_pose,
        )

    meta_path = pack_dir / "pack.json"
    pack_meta: Dict[str, Any] = {}
    if meta_path.exists():
        try:
            pack_meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except Exception:
            pack_meta = {}

    poses = dict(pack_meta.get("poses") or {})
    poses[clean_pose] = f"{clean_pose}.svg"
    pose_metrics = dict(pack_meta.get("pose_metrics") or {})
    stature = res.get("stature") if isinstance(res.get("stature"), dict) else {}
    if stature:
        pose_metrics[clean_pose] = stature
    stature_scale = float(pack_meta.get("stature_scale", 0.0) or 0.0)
    body_type = str(pack_meta.get("body_type", "") or "")
    if stature.get("head_detected") and (stature_scale <= 0.0 or clean_pose in ("front", "stand", "hero")):
        stature_scale = float(stature.get("proportion_scale", 1.0))
        body_type = str(stature.get("body_type", "standard"))
    if stature_scale <= 0.0:
        stature_scale = float(stature.get("proportion_scale", 1.0)) if stature else 1.0
    if not body_type:
        body_type = str(stature.get("body_type", "standard")) if stature else "standard"
    pack_meta.update(
        {
            "character": clean_char,
            "default_pose": pack_meta.get("default_pose") or clean_pose,
            "rim_color": res.get("rim_color") or pack_meta.get("rim_color", "#F5BE68"),
            "body_type": body_type,
            "stature_scale": round(stature_scale, 4),
            "poses": poses,
            "pose_metrics": pose_metrics,
        }
    )
    meta_path.write_text(json.dumps(pack_meta, ensure_ascii=False, indent=2), encoding="utf-8")

    res["pack_id"] = clean_char
    res["pose"] = clean_pose
    res["pack_dir"] = str(pack_dir)
    res["pack_asset_id"] = f"character_packs/{clean_char}/{clean_pose}.svg"
    return res


def list_character_packs(packs_root: Optional[Path] = None) -> List[Dict[str, Any]]:
    root = packs_root or CHARACTER_PACKS_DIR
    if not root.exists():
        return []
    out: List[Dict[str, Any]] = []
    for d in sorted(root.iterdir()):
        if d.name.casefold().endswith("_candidates") or not d.is_dir():
            continue
        svgs = sorted(d.glob("*.svg"))
        assets = svgs + sorted(d.glob("*.png")) + sorted(d.glob("*.webp"))
        if not assets:
            continue
        meta_p = d / "pack.json"
        meta = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.exists() else {}
        out.append(
            {
                "character": d.name,
                "default_pose": meta.get("default_pose") or assets[0].stem,
                "rim_color": meta.get("rim_color", "#F5BE68"),
                "poses": [f.stem for f in assets],
                "assets": [f"character_packs/{d.name}/{f.name}" for f in assets],
            }
        )
    return out


def resolve_character_pack_pose(
    character: str,
    pose: str = "",
    *,
    pack_dir: Optional[str] = None,
    packs_root: Optional[Path] = None,
) -> Optional[Tuple[str, Path, Dict[str, Any]]]:
    """根据剧本中 `actor.character` + `actor.pose` 查找本地 Multi-Pose VTracer 角色包 SVG。

    支持：
      - `actor.pack_dir` 指定任意本地绝对/相对目录（便于不入库直接使用本地二创角色包！）
      - 默认扫描 `assets/character_packs/<character>/<pose>.svg`（不存在该姿态时回退 `default_pose`）
    """
    target_dir: Optional[Path] = None
    if pack_dir:
        cand = Path(pack_dir)
        if cand.is_dir():
            target_dir = cand.resolve()
    if target_dir is None and character:
        cand = (packs_root or CHARACTER_PACKS_DIR) / str(character).strip().lower()
        if cand.is_dir():
            target_dir = cand.resolve()
    if target_dir is None:
        return None

    meta_p = target_dir / "pack.json"
    meta: Dict[str, Any] = {}
    if meta_p.exists():
        try:
            meta = json.loads(meta_p.read_text(encoding="utf-8"))
        except Exception:
            meta = {}

    clean_pose = (pose or "").strip().lower()
    candidates = []
    if clean_pose:
        candidates.append(target_dir / f"{clean_pose}.svg")
        if isinstance(meta.get("poses"), dict) and clean_pose in meta["poses"]:
            candidates.insert(0, target_dir / str(meta["poses"][clean_pose]))
    def_pose = str(meta.get("default_pose") or "").strip().lower()
    if def_pose:
        candidates.append(target_dir / f"{def_pose}.svg")
    candidates.extend(sorted(target_dir.glob("*.svg")))

    for cand_svg in candidates:
        if cand_svg.exists() and cand_svg.is_file():
            asset_key = f"pack://{target_dir.name}/{cand_svg.name}"
            resolved_meta = dict(meta)
            p_metrics = (meta.get("pose_metrics") or {}).get(cand_svg.stem)
            if isinstance(p_metrics, dict):
                resolved_meta["stature"] = p_metrics
            resolved_meta["stature_scale"] = float(
                meta.get("stature_scale")
                or (p_metrics.get("proportion_scale") if isinstance(p_metrics, dict) else 1.0)
                or 1.0
            )
            resolved_meta["body_type"] = str(
                meta.get("body_type")
                or (p_metrics.get("body_type") if isinstance(p_metrics, dict) else "standard")
                or "standard"
            )
            return asset_key, cand_svg.resolve(), resolved_meta
    return None


# -------------------------------------------------------------------
# V7.1 三视图自动切片 → 多视角骨骼角色包（front / side / back）
# -------------------------------------------------------------------
def split_turnaround_sheet(
    sheet_path: Path,
    *,
    num_views: int = 3,
    bg_tol: float = 18.0,
) -> List[Tuple[str, Image.Image]]:
    """自动将社区常见横版三视图（正面 / 侧面 / 背面，支持带灰框标题与纯白底图）切分为独立单人视角图。

    自动完成：
      1. 按中段躯干墨量谷值定位分栏边界（兼容等宽三卡与非等宽排布）；
      2. 自动剥离浅灰卡片边框、顶部视角标题（如「正面 / 左侧 / 背面」）与底部尺寸文字；
      3. 仅保留核心角色前景及其垂向范围内的悬浮饰品（如四角星），返回 [(view_name, PIL.Image), ...]。
    """
    src = Path(sheet_path).resolve()
    if not src.exists():
        raise FileNotFoundError(f"找不到三视图文件: {src}")

    im = Image.open(src).convert("RGBA")
    W, H = im.size
    arr = np.array(im)

    # 先缩小到宽 <= 1200 做快速稳定的分栏谷值分析
    work_scale = min(1.0, 1200.0 / max(1, W))
    ww = max(96, int(round(W * work_scale)))
    wh = max(96, int(round(H * work_scale)))
    small = np.array(im.resize((ww, wh), Image.Resampling.BILINEAR))

    # 在纵向中段 [16%..84%] 统计明显深于白底/淡灰边框的像素（< 228）作为角色躯干投影
    mid_rgb = small[int(wh * 0.16) : int(wh * 0.84), :, :3].astype(np.float32)
    mid_a = small[int(wh * 0.16) : int(wh * 0.84), :, 3]
    bg_ref = np.array([255.0, 255.0, 255.0], dtype=np.float32)
    # 采样四个角的中位色作为背景基准（若图本身带浅灰底也能兼容）
    corners = np.concatenate([
        small[:8, :8, :3].reshape(-1, 3),
        small[:8, -8:, :3].reshape(-1, 3),
        small[-8:, :8, :3].reshape(-1, 3),
        small[-8:, -8:, :3].reshape(-1, 3),
    ], axis=0).astype(np.float32)
    if float(np.mean(small[:8, :8, 3])) > 200:
        bg_ref = np.median(corners, axis=0)

    ink_mid = (mid_a > 127) & (np.max(np.abs(mid_rgb - bg_ref[None, None, :]), axis=2) > 26.0)
    col_proj = np.sum(ink_mid, axis=0).astype(np.float32)
    # 轻度平滑投影曲线定位清晰低谷
    k = max(3, int(ww * 0.012) | 1)
    col_smooth = np.convolve(col_proj, np.ones(k, dtype=np.float32) / k, mode="same")

    n_views = max(2, min(4, int(num_views)))
    cuts_small = [0]
    for i in range(1, n_views):
        center = int(round(ww * i / n_views))
        lo = max(cuts_small[-1] + 20, int(round(center - ww * 0.08)))
        hi = min(ww - 20, int(round(center + ww * 0.08)))
        seg = col_smooth[lo : hi + 1]
        # 若有多处同为 0，取最接近中点者
        min_val = float(np.min(seg))
        cands = np.nonzero(seg <= min_val + 1.5)[0]
        best_rel = int(cands[np.argmin(np.abs(lo + cands - center))]) if len(cands) else int(np.argmin(seg))
        cuts_small.append(lo + best_rel)
    cuts_small.append(ww)
    cuts_orig = [int(round(c / work_scale)) for c in cuts_small]
    cuts_orig[0] = 0
    cuts_orig[-1] = W

    default_names = {
        2: ["front", "back"],
        3: ["front", "side", "back"],
        4: ["front", "side_left", "back", "side_right"],
    }.get(n_views, [f"view_{i + 1}" for i in range(n_views)])

    views: List[Tuple[str, Image.Image]] = []
    for idx in range(n_views):
        x0, x1 = cuts_orig[idx], cuts_orig[idx + 1]
        panel_w = x1 - x0
        if panel_w < 40:
            continue

        # 略微收缩左右 2.2% 以跳过浅灰圆角卡片竖边框
        inset_x = max(2, int(round(panel_w * 0.022)))
        inset_y = max(2, int(round(H * 0.02)))
        sub = arr[inset_y : H - inset_y, x0 + inset_x : x1 - inset_x].copy()
        sh, sw = sub.shape[:2]

        # 在缩小版本上做一次快速连通域分析，精准剥离顶部标题（「正面/左侧/背面」）、底部标注与卡片圆角边
        pscale = min(1.0, 560.0 / max(1, sh, sw))
        pw = max(32, int(round(sw * pscale)))
        ph = max(32, int(round(sh * pscale)))
        sub_pil = Image.fromarray(sub)
        sub_s = np.array(sub_pil.resize((pw, ph), Image.Resampling.BILINEAR))

        # 局部背景泛洪去白/去浅灰卡片底（保守容差 + 不扣穿白衣白翼）
        eff_tol = max(12.0, float(bg_tol))
        fg_s = _extract_foreground_mask(sub_s, bg_tol=eff_tol, crop_watermark=False, punch_white_holes=False)
        # 剔除紧贴四周 2% 内的细灰卡片边框像素
        border_band = np.zeros((ph, pw), dtype=np.bool_)
        bx_m = max(3, int(pw * 0.028))
        by_m = max(3, int(ph * 0.024))
        border_band[:by_m, :] = True
        border_band[-by_m:, :] = True
        border_band[:, :bx_m] = True
        border_band[:, -bx_m:] = True
        rgb_s = sub_s[:, :, :3].astype(np.float32)
        is_faint_gray = (np.min(rgb_s, axis=2) > 175.0) & ((np.max(rgb_s, axis=2) - np.min(rgb_s, axis=2)) < 18.0)
        fg_s &= ~(border_band & is_faint_gray)

        comps = _connected_components(fg_s, min_area=max(12, int(pw * ph * 0.00015)))
        if not comps:
            views.append((default_names[idx], sub_pil))
            continue

        comps.sort(key=lambda c: c[1], reverse=True)
        main_mask, main_area, (mx0, my0, mx1, my1) = comps[0]
        keep_mask = np.zeros((ph, pw), dtype=np.bool_)
        keep_mask[my0 : my1 + 1, mx0 : mx1 + 1] |= main_mask

        # 仅保留位于主角色躯干纵轴范围内的独立配饰（自动丢弃顶部「正面」文字和底部「937x1678」文字！）
        for cmask, area, (cx0, cy0, cx1, cy1) in comps[1:]:
            if cy1 < my0 - int(ph * 0.006):
                continue  # 顶部标题文字
            if cy0 > my1 + int(ph * 0.004):
                continue  # 底部尺寸文字
            # 位于角色头顶~脚底纵轴范围内的小元素（如悬浮星星、鞋带阴影、分离发丝）予以保留
            if area >= max(10, int(main_area * 0.0004)):
                keep_mask[cy0 : cy1 + 1, cx0 : cx1 + 1] |= cmask

        kys, kxs = np.nonzero(keep_mask)
        if len(kxs) == 0:
            views.append((default_names[idx], sub_pil))
            continue

        # 映射回原分辨率裁剪（外扩 18px 洁净留白，绝不涂改角色内部白衣区域，仅清除顶部/底部越界残字）
        ox0 = max(0, int(np.floor(kxs.min() / pscale)) - 14)
        oy0 = max(0, int(np.floor(kys.min() / pscale)) - 14)
        ox1 = min(sw, int(np.ceil((kxs.max() + 1) / pscale)) + 14)
        oy1 = min(sh, int(np.ceil((kys.max() + 1) / pscale)) + 14)

        cropped = sub[oy0:oy1, ox0:ox1].copy()
        # 仅擦除不属于主角色、被判定为标题/脚注的孤立文字像素，保留完整角色内部
        bg_fill = np.array([int(round(bg_ref[0])), int(round(bg_ref[1])), int(round(bg_ref[2])), 255], dtype=np.uint8)
        drop_mask_s = fg_s & (~keep_mask)
        if np.any(drop_mask_s):
            drop_full = np.array(
                Image.fromarray((drop_mask_s.astype(np.uint8) * 255)).resize((sw, sh), Image.Resampling.NEAREST)
            ) > 127
            drop_crop = _binary_dilate(drop_full[oy0:oy1, ox0:ox1], 4)
            cropped[drop_crop] = bg_fill

        views.append((default_names[idx], Image.fromarray(cropped, mode="RGBA")))

    return views


def rig_turnaround_sheet_to_pack(
    char_id: str,
    sheet_path: Path,
    *,
    packs_root: Optional[Path] = None,
    mode: str = "hd",
    max_colors: int = 16,
    bg_tol: float = 18.0,
    split_head: bool = False,
    num_views: int = 3,
    save_slices_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """一键将社区三视图 PNG 自动切片并批量分层 VTracer 绑骨为多视角角色包（front / side / back）。"""
    import tempfile

    views = split_turnaround_sheet(sheet_path, num_views=num_views, bg_tol=bg_tol)
    if not views:
        raise ValueError(f"未能从三视图中切出有效视角: {sheet_path}")

    results: Dict[str, Any] = {}
    clean_char = re.sub(r"[^a-zA-Z0-9_\-]", "_", char_id.strip().lower()).strip("_") or "custom"
    root = packs_root or CHARACTER_PACKS_DIR
    pack_dir = root / clean_char
    pack_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as td:
        slice_dir = Path(save_slices_dir) if save_slices_dir else Path(td)
        slice_dir.mkdir(parents=True, exist_ok=True)

        for view_name, view_img in views:
            slice_png = slice_dir / f"{clean_char}_{view_name}.png"
            view_img.save(slice_png)
            out_svg = pack_dir / f"{view_name}.svg"
            res = rig_image_with_vtracer(
                slice_png,
                out_svg=out_svg,
                mode=mode,
                max_colors=max_colors,
                bg_tol=bg_tol,
                crop_watermark=False,
                split_head=split_head,
                character_name=view_name,
            )
            results[view_name] = res

    # 写入/更新 pack.json
    meta_path = pack_dir / "pack.json"
    pack_meta: Dict[str, Any] = {}
    if meta_path.exists():
        try:
            pack_meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except Exception:
            pack_meta = {}

    poses = dict(pack_meta.get("poses") or {})
    pose_metrics = dict(pack_meta.get("pose_metrics") or {})
    for vn, vr in results.items():
        poses[vn] = f"{vn}.svg"
        if isinstance(vr.get("stature"), dict):
            pose_metrics[vn] = dict(vr["stature"])

    # 以正面视角（front）测得的头身比作为全角色包统一身高系数，确保正/侧/背转身切换时身高 100% 恒定！
    canonical_stature: Dict[str, Any] = {}
    front_st = (results.get("front") or {}).get("stature")
    if isinstance(front_st, dict) and front_st.get("head_detected"):
        canonical_stature = front_st
    else:
        for vr in results.values():
            st = vr.get("stature")
            if isinstance(st, dict) and st.get("head_detected"):
                canonical_stature = st
                break

    pack_stature_scale = round(float(canonical_stature.get("proportion_scale", 1.0)), 4)
    pack_body_type = str(canonical_stature.get("body_type", "standard"))
    for vn in results:
        if vn in pose_metrics:
            pose_metrics[vn]["proportion_scale"] = pack_stature_scale
            pose_metrics[vn]["body_type"] = pack_body_type

    first_res = next(iter(results.values()))
    pack_meta.update(
        {
            "character": clean_char,
            "default_pose": "front" if "front" in poses else next(iter(poses)),
            "rim_color": first_res.get("rim_color", "#F5BE68"),
            "body_type": pack_body_type,
            "stature_scale": pack_stature_scale,
            "poses": poses,
            "pose_metrics": pose_metrics,
        }
    )
    meta_path.write_text(json.dumps(pack_meta, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "ok": True,
        "character": clean_char,
        "pack_dir": str(pack_dir),
        "default_pose": pack_meta["default_pose"],
        "body_type": pack_body_type,
        "stature_scale": pack_stature_scale,
        "poses": list(results.keys()),
        "views": results,
    }
