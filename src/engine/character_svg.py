"""CineLoom V7.0 无眼三色扁平角色矢量化与自动拆骨引擎（Character Vector Studio）。

将任意 3~5 色无眼扁平剪影/版画角色图（JPG/PNG/WebP）自动转换为：
1. 高保真、边缘锐利、体积轻量的分层矢量 SVG（支持内孔 `fill-rule="evenodd"`、尖角保留 + 三次贝塞尔平滑）；
2. 自动语义拆骨 `<g>` 分层（`hair_flow` / `ribbon` / `accessory` / `wing` / `body`），直接接入 `svg_rig.py`
   与前端 `hybrid_engine.js` 的无缝波浪发丝飘动、次级惯性摆动、呼吸起伏和逆光轮廓光；
3. 零外部系统依赖（纯 PIL + NumPy 即可运行），若环境安装了 `vtracer` 也可无缝兼容。
"""

from __future__ import annotations

import json
import math
from collections import deque
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageFilter

from ..config import CHARACTERS_DIR

STANDARD_CHARACTER_STYLE_PROMPT = """请将参考角色的【完整发型、头饰、领口与服装轮廓】忠实重绘为【无眼三色扁平矢量版画风格】半身立绘：
1. 造型 100% 忠实：严格保留原角色的标志性发型轮廓、发饰/猫耳/犄角/翅膀、服装领口、披肩与核心道具；
2. 无眼极简面部：完全不画眼睛、眉毛、嘴唇细节，仅保留干脆利落的刘海阴影与侧颜/微侧颜鼻尖下巴轮廓；
3. 严格 3~4 个纯色块 + 纯白底（#FFFFFF）：
   - 主色（品牌发色 / 标志色）
   - 米白浅色（肤色、浅色衣领、高光饰物）
   - 深墨暗色（阴影、丝带、暗部衣褶与锐利负空间切线）
4. 禁止任何渐变、空气笔软阴影、背景纹理、文字或水印；线条锐利如版画/赛璐璐剪纸。"""


def build_character_stylize_prompt(
    character_name: str,
    primary_color: str = "#5B6BE8",
    cream_color: str = "#F4EFE6",
    ink_color: str = "#1C1B2E",
    extra_traits: str = "",
) -> str:
    """生成标准化「无眼三色扁平矢量角色」重绘提示词（便于搭配 Nano Banana / 图生图工具使用）。"""
    extra = f"\n补充特征：{extra_traits.strip()}" if extra_traits.strip() else ""
    return (
        f"角色：{character_name}\n"
        f"指定三色板：主发色 {primary_color} · 米白肤衣色 {cream_color} · 深墨暗部 {ink_color} · 纯白底 #FFFFFF\n\n"
        f"{STANDARD_CHARACTER_STYLE_PROMPT}{extra}"
    )


def _rgb_to_hex(rgb: Sequence[float]) -> str:
    r, g, b = [max(0, min(255, int(round(v)))) for v in rgb[:3]]
    return f"#{r:02X}{g:02X}{b:02X}"


def _luminance(rgb: Sequence[float]) -> float:
    return 0.299 * float(rgb[0]) + 0.587 * float(rgb[1]) + 0.114 * float(rgb[2])


def _saturation(rgb: Sequence[float]) -> float:
    mx = max(float(rgb[0]), float(rgb[1]), float(rgb[2]))
    mn = min(float(rgb[0]), float(rgb[1]), float(rgb[2]))
    return (mx - mn) / max(1.0, mx)


def _extract_foreground_mask(
    rgba: np.ndarray,
    bg_tol: float = 34.0,
    crop_watermark: bool = True,
    punch_white_holes: bool = True,
) -> np.ndarray:
    """智能提取角色前景掩膜（支持透明 PNG 与纯色背景 JPG，自动清理角落淡色水印）。"""
    h, w, _ = rgba.shape
    alpha = rgba[:, :, 3]
    rgb = rgba[:, :, :3].astype(np.float32)

    # 1) 若原图已有清晰透明通道，直接使用 alpha
    border_alpha = np.concatenate([alpha[0, :], alpha[-1, :], alpha[:, 0], alpha[:, -1]])
    if float(np.mean(border_alpha < 180)) > 0.35:
        return alpha >= 128

    # 2) 估算四周背景主色（优先取边缘中位数）
    border_rgb = np.concatenate([rgb[0, :], rgb[-1, :], rgb[:, 0], rgb[:, -1]], axis=0)
    bg_color = np.median(border_rgb, axis=0)

    # 3) 可选屏蔽右下角极淡平台水印（例如小红书/微博半透明白灰角标）
    dist_bg = np.linalg.norm(rgb - bg_color[None, None, :], axis=2)
    is_bg_cand = dist_bg <= bg_tol
    if crop_watermark:
        wm_y = int(h * 0.88)
        wm_x = int(w * 0.72)
        sub_dist = dist_bg[wm_y:, wm_x:]
        # 低饱和度浅灰水印直接归为背景
        sub_rgb = rgb[wm_y:, wm_x:]
        sub_sat = (np.max(sub_rgb, axis=2) - np.min(sub_rgb, axis=2)) / np.maximum(1.0, np.max(sub_rgb, axis=2))
        is_bg_cand[wm_y:, wm_x:] |= (sub_dist < 62.0) & (sub_sat < 0.14)

    # 4) 从四边泛洪标记外部背景（先对候选背景做 1px 收缩以封堵细描边抗锯齿断口，保护白裙/白翼不被误抠）
    sealed_bg = _binary_erode(is_bg_cand, 1)
    sealed_bg[0, :] = is_bg_cand[0, :]
    sealed_bg[-1, :] = is_bg_cand[-1, :]
    sealed_bg[:, 0] = is_bg_cand[:, 0]
    sealed_bg[:, -1] = is_bg_cand[:, -1]

    visited = np.zeros((h, w), dtype=np.bool_)
    q: deque[Tuple[int, int]] = deque()
    for x in range(w):
        if sealed_bg[0, x] and not visited[0, x]:
            visited[0, x] = True
            q.append((0, x))
        if sealed_bg[h - 1, x] and not visited[h - 1, x]:
            visited[h - 1, x] = True
            q.append((h - 1, x))
    for y in range(h):
        if sealed_bg[y, 0] and not visited[y, 0]:
            visited[y, 0] = True
            q.append((y, 0))
        if sealed_bg[y, w - 1] and not visited[y, w - 1]:
            visited[y, w - 1] = True
            q.append((y, w - 1))

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and sealed_bg[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    outer_bg = _binary_dilate(visited, 1) & is_bg_cand
    fg = ~outer_bg

    # 5) 仅对扁平版画模式按需剔除发丝间纯白透空背景洞；全彩立绘/白衣白翼角色必须保留内部纯白服饰！
    if punch_white_holes:
        pure_white_hole = (dist_bg <= min(16.0, bg_tol * 0.45)) & (
            (np.max(rgb, axis=2) - np.min(rgb, axis=2)) < 12.0
        )
        fg = fg & (~pure_white_hole)
    return fg


def _binary_erode(mask: np.ndarray, iters: int = 1) -> np.ndarray:
    out = mask.copy()
    for _ in range(iters):
        p = np.pad(out, 1, mode="constant", constant_values=False)
        out = p[1:-1, 1:-1] & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    return out


def _binary_dilate(mask: np.ndarray, iters: int = 1) -> np.ndarray:
    out = mask.copy()
    for _ in range(iters):
        p = np.pad(out, 1, mode="constant", constant_values=False)
        out = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return out


def _quantize_palette(rgb: np.ndarray, fg: np.ndarray, num_colors: int = 3) -> Tuple[np.ndarray, np.ndarray]:
    """在前景内部像素上运行确定性 k-means++ 聚类，得到干净纯色标签图（-1 表示背景）。"""
    h, w, _ = rgb.shape
    k = max(2, min(6, int(num_colors)))

    # 采样避开 1px 抗锯齿边缘，使聚类中心为纯净无混色的原色
    core = _binary_erode(fg, 2)
    sample_mask = core if int(np.sum(core)) > 500 else fg
    pts = rgb[sample_mask]
    if len(pts) == 0:
        return np.full((h, w), -1, dtype=np.int16), np.array([[28, 24, 22]], dtype=np.float32)

    # 等距抽样最多 16000 点加速且保持确定性
    step = max(1, len(pts) // 16000)
    sub = pts[::step].astype(np.float32)

    # 感知加权空间 (sqrt(2)R, sqrt(4)G, sqrt(3)B) 提升暖橙与米白区分度
    weights = np.array([1.25, 1.45, 1.15], dtype=np.float32)
    sub_w = sub * weights

    # 确定性 k-means++ 初始化：第 1 个中心选最暗像素，后续选距已有中心最远像素
    centers_w = [sub_w[int(np.argmin(np.sum(sub, axis=1)))]]
    for _ in range(1, k):
        d2 = np.min(
            np.stack([np.sum((sub_w - c[None, :]) ** 2, axis=1) for c in centers_w], axis=1),
            axis=1,
        )
        # 取 99.2% 分位附近最远点，避免单个噪点成为中心
        idx = int(np.argsort(d2)[max(0, int(len(d2) * 0.992) - 1)])
        centers_w.append(sub_w[idx])
    centers_w_arr = np.stack(centers_w, axis=0)

    for _ in range(18):
        dists = np.sum((sub_w[:, None, :] - centers_w_arr[None, :, :]) ** 2, axis=2)
        assign = np.argmin(dists, axis=1)
        new_c = centers_w_arr.copy()
        for ci in range(k):
            m = assign == ci
            if np.any(m):
                new_c[ci] = np.mean(sub_w[m], axis=0)
        if float(np.max(np.abs(new_c - centers_w_arr))) < 0.35:
            centers_w_arr = new_c
            break
        centers_w_arr = new_c

    centers = centers_w_arr / weights

    # 全前景像素就近归类
    labels = np.full((h, w), -1, dtype=np.int16)
    fg_pts = rgb[fg].astype(np.float32) * weights
    fg_dists = np.sum((fg_pts[:, None, :] - centers_w_arr[None, :, :]) ** 2, axis=2)
    labels[fg] = np.argmin(fg_dists, axis=1).astype(np.int16)

    # 2 次 3x3 众数滤波：消除抗锯齿边缘夹杂的 1px 杂色带
    for _ in range(2):
        padded = np.pad(labels, 1, mode="constant", constant_values=-1)
        counts = np.zeros((k, h, w), dtype=np.uint8)
        for dy in range(3):
            for dx in range(3):
                nb = padded[dy : dy + h, dx : dx + w]
                for ci in range(k):
                    counts[ci] += (nb == ci)
        best = np.argmax(counts, axis=0).astype(np.int16)
        has_fg = np.max(counts, axis=0) >= 3
        labels = np.where(fg & has_fg, best, np.where(fg, labels, -1))

    # 重新用众数滤波后的纯净像素计算精确色彩中心
    for ci in range(k):
        m = labels == ci
        if int(np.sum(m)) > 20:
            centers[ci] = np.median(rgb[m], axis=0)

    return labels, centers


def _extract_closed_loops(mask: np.ndarray) -> List[List[Tuple[float, float]]]:
    """使用有向像素网格边界提取所有闭合轮廓（外轮廓逆/顺时针，内孔反向，完整支持 fill-rule=evenodd）。"""
    m = mask.astype(np.bool_)
    if not np.any(m):
        return []
    p = np.pad(m, 1, mode="constant", constant_values=False)

    # 向量化查找 4 个方向的边界边
    top_y, top_x = np.nonzero(m & (~p[:-2, 1:-1]))
    bot_y, bot_x = np.nonzero(m & (~p[2:, 1:-1]))
    lft_y, lft_x = np.nonzero(m & (~p[1:-1, :-2]))
    rgt_y, rgt_x = np.nonzero(m & (~p[1:-1, 2:]))

    # 邻接表：每个网格顶点最多 2 条出边（鞍点情况）
    adj: Dict[Tuple[int, int], List[Tuple[int, int]]] = {}

    def _add(u: Tuple[int, int], v: Tuple[int, int]) -> None:
        lst = adj.get(u)
        if lst is None:
            adj[u] = [v]
        else:
            lst.append(v)

    for y, x in zip(top_y.tolist(), top_x.tolist()):
        _add((x, y), (x + 1, y))
    for y, x in zip(rgt_y.tolist(), rgt_x.tolist()):
        _add((x + 1, y), (x + 1, y + 1))
    for y, x in zip(bot_y.tolist(), bot_x.tolist()):
        _add((x + 1, y + 1), (x, y + 1))
    for y, x in zip(lft_y.tolist(), lft_x.tolist()):
        _add((x, y + 1), (x, y))

    loops: List[List[Tuple[float, float]]] = []
    while adj:
        start = next(iter(adj))
        nxt_list = adj[start]
        curr = nxt_list.pop()
        if not nxt_list:
            del adj[start]

        pts: List[Tuple[int, int]] = [start]
        prev = start
        guard = 0
        while curr != start and guard < 200000:
            guard += 1
            pts.append(curr)
            cands = adj.get(curr)
            if not cands:
                break
            if len(cands) == 1:
                nxt = cands.pop()
                del adj[curr]
            else:
                # 鞍点选右转边，保证外轮廓与内孔不自交
                dx = curr[0] - prev[0]
                dy = curr[1] - prev[1]
                # 右转目标向量 (-dy, dx)
                right_target = (curr[0] - dy, curr[1] + dx)
                pick_idx = 0
                for ci, cand in enumerate(cands):
                    if cand == right_target:
                        pick_idx = ci
                        break
                nxt = cands.pop(pick_idx)
                if not cands:
                    del adj[curr]
            prev = curr
            curr = nxt

        if len(pts) >= 4:
            # 合并共线连续网格边，大幅减少顶点数量
            compressed: List[Tuple[float, float]] = []
            n = len(pts)
            for i in range(n):
                p0 = pts[i - 1]
                p1 = pts[i]
                p2 = pts[(i + 1) % n]
                if (p1[0] - p0[0]) * (p2[1] - p1[1]) != (p1[1] - p0[1]) * (p2[0] - p1[0]):
                    compressed.append((float(p1[0]), float(p1[1])))
            if len(compressed) >= 3:
                loops.append(compressed)

    return loops


def _polygon_signed_area(pts: Sequence[Tuple[float, float]]) -> float:
    area = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        area += x1 * y2 - x2 * y1
    return 0.5 * area


def _rdp_open(pts: List[Tuple[float, float]], eps: float) -> List[Tuple[float, float]]:
    if len(pts) <= 2:
        return pts
    x1, y1 = pts[0]
    x2, y2 = pts[-1]
    dx = x2 - x1
    dy = y2 - y1
    denom = math.hypot(dx, dy)
    max_d = -1.0
    max_i = 0
    for i in range(1, len(pts) - 1):
        px, py = pts[i]
        if denom < 1e-6:
            d = math.hypot(px - x1, py - y1)
        else:
            d = abs(dy * px - dx * py + x2 * y1 - y2 * x1) / denom
        if d > max_d:
            max_d = d
            max_i = i
    if max_d > eps:
        left = _rdp_open(pts[: max_i + 1], eps)
        right = _rdp_open(pts[max_i:], eps)
        return left[:-1] + right
    return [pts[0], pts[-1]]


def _simplify_closed_loop(pts: List[Tuple[float, float]], eps: float = 1.25) -> List[Tuple[float, float]]:
    """对闭合轮廓先做轻度滑动平均去像素阶梯，再做闭合 RDP 抽稀。"""
    n = len(pts)
    if n < 4:
        return pts

    # 1 次像素格角点平滑（仅对短阶梯边，不钝化长直边）
    smoothed: List[Tuple[float, float]] = []
    for i in range(n):
        p0 = pts[i - 1]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        d1 = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        d2 = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        if d1 <= 6.0 and d2 <= 6.0:
            smoothed.append((0.25 * p0[0] + 0.5 * p1[0] + 0.25 * p2[0], 0.25 * p0[1] + 0.5 * p1[1] + 0.25 * p2[1]))
        else:
            smoothed.append(p1)

    # 从最远顶点对切开跑两段 RDP，保证闭合环无接缝变形
    p_ref = smoothed[0]
    far_i = max(range(1, len(smoothed)), key=lambda i: (smoothed[i][0] - p_ref[0]) ** 2 + (smoothed[i][1] - p_ref[1]) ** 2)
    half1 = _rdp_open(smoothed[: far_i + 1], eps)
    half2 = _rdp_open(smoothed[far_i:] + [smoothed[0]], eps)
    merged = half1[:-1] + half2[:-1]
    return merged if len(merged) >= 3 else pts


def _loop_to_smooth_svg_d(pts: List[Tuple[float, float]], corner_angle_deg: float = 56.0, tension: float = 0.28) -> str:
    """将闭合多边形转为「尖角利落 + 曲线丝滑」的 SVG Path 字符串（三次贝塞尔 + 尖角保留）。"""
    n = len(pts)
    if n < 3:
        return ""

    cos_thresh = math.cos(math.radians(corner_angle_deg))
    is_corner = [False] * n
    for i in range(n):
        p0 = pts[i - 1]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        v1x, v1y = p1[0] - p0[0], p1[1] - p0[1]
        v2x, v2y = p2[0] - p1[0], p2[1] - p1[1]
        l1 = math.hypot(v1x, v1y)
        l2 = math.hypot(v2x, v2y)
        if l1 < 1e-4 or l2 < 1e-4:
            is_corner[i] = True
            continue
        cos_a = (v1x * v2x + v1y * v2y) / (l1 * l2)
        if cos_a < cos_thresh:
            is_corner[i] = True

    parts = [f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"]
    for i in range(n):
        p0 = pts[i - 1]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n]

        if is_corner[i] and is_corner[(i + 1) % n]:
            parts.append(f"L{p2[0]:.1f},{p2[1]:.1f}")
            continue

        seg_len = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        if seg_len < 2.2:
            parts.append(f"L{p2[0]:.1f},{p2[1]:.1f}")
            continue

        if is_corner[i]:
            c1x = p1[0] + (p2[0] - p1[0]) * 0.25
            c1y = p1[1] + (p2[1] - p1[1]) * 0.25
        else:
            c1x = p1[0] + (p2[0] - p0[0]) * tension
            c1y = p1[1] + (p2[1] - p0[1]) * tension

        if is_corner[(i + 1) % n]:
            c2x = p2[0] - (p2[0] - p1[0]) * 0.25
            c2y = p2[1] - (p2[1] - p1[1]) * 0.25
        else:
            c2x = p2[0] - (p3[0] - p1[0]) * tension
            c2y = p2[1] - (p3[1] - p1[1]) * tension

        parts.append(f"C{c1x:.1f},{c1y:.1f} {c2x:.1f},{c2y:.1f} {p2[0]:.1f},{p2[1]:.1f}")

    parts.append("Z")
    return "".join(parts)


def _connected_components(mask: np.ndarray, min_area: int = 24) -> List[Tuple[np.ndarray, int, Tuple[int, int, int, int]]]:
    """4-连通域拆分，返回 (component_mask, area, (x0, y0, x1, y1)) 列表。"""
    h, w = mask.shape
    visited = np.zeros((h, w), dtype=np.bool_)
    ys, xs = np.nonzero(mask)
    comps: List[Tuple[np.ndarray, int, Tuple[int, int, int, int]]] = []

    for sy, sx in zip(ys.tolist(), xs.tolist()):
        if visited[sy, sx]:
            continue
        q: deque[Tuple[int, int]] = deque([(sy, sx)])
        visited[sy, sx] = True
        pixels: List[Tuple[int, int]] = []
        x0 = x1 = sx
        y0 = y1 = sy
        while q:
            cy, cx = q.popleft()
            pixels.append((cy, cx))
            if cx < x0:
                x0 = cx
            if cx > x1:
                x1 = cx
            if cy < y0:
                y0 = cy
            if cy > y1:
                y1 = cy
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not visited[ny, nx]:
                    visited[ny, nx] = True
                    q.append((ny, nx))
        if len(pixels) >= min_area:
            cmask = np.zeros((y1 - y0 + 1, x1 - x0 + 1), dtype=np.bool_)
            for py, px in pixels:
                cmask[py - y0, px - x0] = True
            comps.append((cmask, len(pixels), (x0, y0, x1, y1)))
    return comps


def _trace_mask_to_svg_d(
    mask: np.ndarray,
    offset_x: int = 0,
    offset_y: int = 0,
    min_loop_area: float = 16.0,
    simplify_eps: float = 1.25,
) -> str:
    loops = _extract_closed_loops(mask)
    d_chunks: List[str] = []
    for lp in loops:
        if abs(_polygon_signed_area(lp)) < min_loop_area:
            continue
        simp = _simplify_closed_loop(lp, eps=simplify_eps)
        if offset_x or offset_y:
            simp = [(px + offset_x, py + offset_y) for px, py in simp]
        seg = _loop_to_smooth_svg_d(simp)
        if seg:
            d_chunks.append(seg)
    return " ".join(d_chunks)


def _classify_palette_roles(centers: np.ndarray, labels: np.ndarray) -> Dict[int, str]:
    """根据亮度、饱和度与面积自动识别各颜色槽位的语义角色（ink / cream / hair_primary / accent）。"""
    k = len(centers)
    stats = []
    for ci in range(k):
        area = int(np.sum(labels == ci))
        lum = _luminance(centers[ci])
        sat = _saturation(centers[ci])
        stats.append((ci, area, lum, sat))

    roles: Dict[int, str] = {}
    # 最暗色为 ink
    ink_id = min(stats, key=lambda x: x[2])[0]
    roles[ink_id] = "ink"

    rem = [x for x in stats if x[0] != ink_id]
    if rem:
        # 最亮且偏低饱和的为 cream（肤色/衣领）
        cream_id = max(rem, key=lambda x: x[2] - x[3] * 120.0)[0]
        roles[cream_id] = "cream"
        rem = [x for x in rem if x[0] != cream_id]

    if rem:
        # 面积最大的彩色块为 hair_primary（品牌主发色）
        hair_id = max(rem, key=lambda x: x[1] * (0.5 + x[3]))[0]
        roles[hair_id] = "hair_primary"
        rem = [x for x in rem if x[0] != hair_id]

    for idx, x in enumerate(rem):
        roles[x[0]] = f"accent_{idx + 1}"
    return roles


def _assign_component_rig_layer(
    role: str,
    bbox: Tuple[int, int, int, int],
    area: int,
    img_w: int,
    img_h: int,
    total_fg_area: int,
) -> str:
    """将颜色连通块自动分配到稳定锚点层（base）或动态骨骼层（hair_flow / accessory / ribbon）。

    策略：
    - 核心主体（大面积头颈/躯干/衣领）保留在 `base`，彻底避免骨骼转动产生接缝撕裂；
    - 外围发丝（`hair_primary` 的次级独立发缕或底部飘垂发梢）与上部独立发饰/飘带进入 `hair_flow` / `accessory` / `ribbon`；
    - 特别地，对于超大整块连在一起的主发色块，前端引擎还会用无缝波浪（Seamless Hair Wave）在下半区做柔顺微风律动。
    """
    x0, y0, x1, y1 = bbox
    cx = (x0 + x1) * 0.5 / max(1, img_w)
    cy = (y0 + y1) * 0.5 / max(1, img_h)
    bh = (y1 - y0) / max(1, img_h)
    area_ratio = area / max(1, total_fg_area)

    # 上半区偏侧的小巧独立高光/装饰块（发饰花瓣、星芒、猫耳装饰、飘带段）-> accessory
    if role in ("cream", "accent_1", "accent_2") and cy < 0.42 and area_ratio < 0.045:
        if cx < 0.34 or cx > 0.62 or cy < 0.25:
            return "accessory"

    # 中右侧或外侧狭长暗色/米白飘带 -> ribbon
    if role in ("ink", "cream") and area_ratio < 0.055 and bh > 0.14 and (cx > 0.66 or cx < 0.26) and cy < 0.62:
        return "ribbon"

    # 主发色的次级独立发丝或外围长发簇 -> hair_flow
    if role == "hair_primary":
        # 最大的整块头发若同时覆盖头顶到发尾，保留其主体在 hair_flow（由无缝顶部锚点波浪驱动）
        if area_ratio >= 0.16:
            return "hair_flow"
        if area_ratio < 0.16 and (cx < 0.36 or cx > 0.64 or cy > 0.58):
            return "hair_flow"

    return "base"


def _posterize_anime_to_flat(
    rgb: np.ndarray,
    fg: np.ndarray,
    target_palette: Optional[Sequence[str]] = None,
) -> Tuple[np.ndarray, np.ndarray]:
    """将全彩二次元原图自动简化为「3~4 色扁平版画风格」色块图（无外部生图 API 也能零依赖工作）。"""
    h, w, _ = rgb.shape
    pil_img = Image.fromarray(rgb.astype(np.uint8))
    # 多轮保边中值滤波：抹平渐变、笔触与细碎五官噪点，保留大型发丝与服饰轮廓
    smooth = pil_img.filter(ImageFilter.MedianFilter(size=7)).filter(ImageFilter.MedianFilter(size=5))
    s_rgb = np.array(smooth, dtype=np.float32)

    lum = 0.299 * s_rgb[:, :, 0] + 0.587 * s_rgb[:, :, 1] + 0.114 * s_rgb[:, :, 2]
    sat = (np.max(s_rgb, axis=2) - np.min(s_rgb, axis=2)) / np.maximum(1.0, np.max(s_rgb, axis=2))

    # 压扁为标准 3 色扁平语义：
    #   0 = dark_ink (低亮度暗部衣褶/轮廓)
    #   1 = cream    (高亮度低饱和皮肤/白袖/星芒高光)
    #   2 = hair     (中高饱和主色头发与饰品)
    labels = np.full((h, w), -1, dtype=np.int16)
    fg_lum = lum[fg]
    dark_thr = float(np.percentile(fg_lum, 26))
    light_thr = float(np.percentile(fg_lum, 68))

    is_ink = fg & (lum <= max(82.0, min(115.0, dark_thr)))
    is_cream = fg & (~is_ink) & ((lum >= max(188.0, light_thr)) | ((lum >= 168.0) & (sat < 0.24)))
    is_hair = fg & (~is_ink) & (~is_cream)

    labels[is_ink] = 0
    labels[is_cream] = 1
    labels[is_hair] = 2

    # 清理面部中心细碎的眼睛深色点与睫毛残片（实现干净的“无眼极简”侧颜/正颜）
    face_y0, face_y1 = int(h * 0.24), int(h * 0.46)
    face_x0, face_x1 = int(w * 0.40), int(w * 0.66)
    face_eye_mask = np.zeros((h, w), dtype=np.bool_)
    face_eye_mask[face_y0:face_y1, face_x0:face_x1] = (labels[face_y0:face_y1, face_x0:face_x1] == 0)
    max_eye_area = max(45, int(h * w * 0.012))
    for _, area, (bx0, by0, bx1, by1) in _connected_components(face_eye_mask, min_area=1):
        if area <= max_eye_area:
            sub = labels[by0 : by1 + 1, bx0 : bx1 + 1]
            sub[sub == 0] = 1

    # 强力 5x5 众数平滑，让色块边缘彻底变成利落的平面版画风
    for _ in range(3):
        padded = np.pad(labels, 1, mode="constant", constant_values=-1)
        counts = np.zeros((3, h, w), dtype=np.uint8)
        for dy in range(3):
            for dx in range(3):
                nb = padded[dy : dy + h, dx : dx + w]
                for ci in range(3):
                    counts[ci] += (nb == ci)
        best = np.argmax(counts, axis=0).astype(np.int16)
        labels = np.where(fg & (np.max(counts, axis=0) >= 3), best, np.where(fg, labels, -1))

    if target_palette and len(target_palette) >= 3:
        def _hex_to_rgb(hx: str) -> List[float]:
            s = hx.strip().lstrip("#")
            if len(s) == 6:
                return [float(int(s[0:2], 16)), float(int(s[2:4], 16)), float(int(s[4:6], 16))]
            return [100.0, 100.0, 140.0]

        centers = np.array([_hex_to_rgb(target_palette[0]), _hex_to_rgb(target_palette[1]), _hex_to_rgb(target_palette[2])], dtype=np.float32)
    else:
        centers = np.zeros((3, 3), dtype=np.float32)
        defaults = [[30.0, 26.0, 44.0], [244.0, 236.0, 224.0], [108.0, 118.0, 228.0]]
        for ci in range(3):
            m = labels == ci
            centers[ci] = np.median(s_rgb[m], axis=0) if int(np.sum(m)) > 40 else np.array(defaults[ci], dtype=np.float32)
        # 提纯主发色饱和度，使其更有扁平海报质感
        centers[0] = np.clip(centers[0] * 0.52, 16, 62)
        centers[1] = np.clip(centers[1] * 0.25 + np.array([245.0, 238.0, 226.0]) * 0.75, 215, 252)

    return labels, centers


def convert_image_to_character_svg(
    image_path: Path,
    out_path: Optional[Path] = None,
    *,
    num_colors: int = 3,
    max_dim: int = 680,
    simplify_eps: float = 1.25,
    bg_tol: float = 34.0,
    crop_watermark: bool = True,
    enable_auto_rig: bool = True,
    character_name: str = "",
    posterize_anime: bool = False,
    bust_crop: bool = False,
    target_palette: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """将无眼三色扁平角色图（或全彩二次元原图配合 posterize_anime=True）转换为分层可动 SVG。"""
    src_path = Path(image_path).resolve()
    if not src_path.exists():
        raise FileNotFoundError(f"找不到角色参考图: {src_path}")

    img = Image.open(src_path).convert("RGBA")
    ow, oh = img.size
    if bust_crop and oh > ow * 1.15:
        # 全身立绘自动截取上半身半身像，与三色扁平胸像构图保持一致
        img = img.crop((0, 0, ow, int(oh * 0.47)))
        ow, oh = img.size

    scale = min(1.0, float(max_dim) / max(1, ow, oh))
    nw = max(64, int(round(ow * scale)))
    nh = max(64, int(round(oh * scale)))
    if scale < 1.0:
        img = img.resize((nw, nh), Image.Resampling.LANCZOS)

    rgba = np.array(img)
    fg = _extract_foreground_mask(rgba, bg_tol=bg_tol, crop_watermark=crop_watermark)
    if int(np.sum(fg)) < 120:
        raise ValueError("未能从图片中检测到有效角色前景，请确认背景干净或调小 bg_tol")

    # 紧凑裁剪外框并留 16px 呼吸边距（方便波浪飘动不裁边）
    ys, xs = np.nonzero(fg)
    pad = 16
    x0 = max(0, int(xs.min()) - pad)
    y0 = max(0, int(ys.min()) - pad)
    x1 = min(nw - 1, int(xs.max()) + pad)
    y1 = min(nh - 1, int(ys.max()) + pad)
    rgba = rgba[y0 : y1 + 1, x0 : x1 + 1]
    fg = fg[y0 : y1 + 1, x0 : x1 + 1]
    ch, cw = fg.shape

    rgb = rgba[:, :, :3].astype(np.float32)
    if posterize_anime:
        labels, centers = _posterize_anime_to_flat(rgb, fg, target_palette=target_palette)
    else:
        labels, centers = _quantize_palette(rgb, fg, num_colors=num_colors)
    role_map = _classify_palette_roles(centers, labels)
    palette_hex = {role_map[ci]: _rgb_to_hex(centers[ci]) for ci in range(len(centers))}

    total_fg_area = max(1, int(np.sum(fg)))
    min_comp_area = max(14, int(total_fg_area * 0.00018))

    # 绘制顺序：主发色底层 -> 浅米肤衣 -> 其他强调色 -> 深墨暗部最前（避免遮盖锐利墨线）
    role_z = {"hair_primary": 0, "cream": 1, "accent_1": 2, "accent_2": 3, "ink": 4}
    ordered_cids = sorted(range(len(centers)), key=lambda ci: role_z.get(role_map.get(ci, ""), 2))

    # 收集分层矢量路径
    layers: Dict[str, List[Tuple[str, str, int]]] = {
        "hair_flow": [],
        "base": [],
        "ribbon": [],
        "accessory": [],
    }
    path_count = 0

    for ci in ordered_cids:
        role = role_map[ci]
        col_hex = _rgb_to_hex(centers[ci])
        col_mask = labels == ci
        # 底层发色与米白层做极细微描边防相邻色块抗锯齿发丝白缝
        comps = _connected_components(col_mask, min_area=min_comp_area)
        for cmask, area, bbox in comps:
            d = _trace_mask_to_svg_d(
                cmask,
                offset_x=bbox[0],
                offset_y=bbox[1],
                min_loop_area=max(10.0, min_comp_area * 0.7),
                simplify_eps=simplify_eps,
            )
            if not d:
                continue
            target_layer = (
                _assign_component_rig_layer(role, bbox, area, cw, ch, total_fg_area)
                if enable_auto_rig
                else "base"
            )
            layers[target_layer].append((col_hex, d, role_z.get(role, 2)))
            path_count += 1

    # 组装分层 SVG（确保 hair_flow 在底层、base 主体在中层、ribbon & accessory 在上层）
    stem = (character_name or src_path.stem).strip().lower().replace(" ", "_")
    target_path = Path(out_path) if out_path else (CHARACTERS_DIR / f"{stem}.svg")
    target_path.parent.mkdir(parents=True, exist_ok=True)

    # 推算各动态层物理锚点（发丝波浪从下颌线 0.44 以下启动，保证头皮与脸部零撕裂、长发下摆自然飘动）
    pivot_map = {
        "hair_flow": "0.50,0.44",
        "ribbon": "0.72,0.24",
        "accessory": "0.66,0.20",
    }

    lines: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {cw} {ch}" '
        f'data-cineloom-style="flat_character" data-palette="{",".join(palette_hex.values())}">'
    ]

    def _emit_group(gid: Optional[str], items: List[Tuple[str, str, int]], pivot: Optional[str] = None) -> None:
        if not items:
            return
        if gid:
            pv_attr = f' data-pivot="{pivot}"' if pivot else ""
            lines.append(f'  <g id="{gid}"{pv_attr}>')
            indent = "    "
        else:
            indent = "  "
        # 组内按绘制层级排序
        for col_hex, d, _ in sorted(items, key=lambda x: x[2]):
            lines.append(
                f'{indent}<path d="{d}" fill="{col_hex}" stroke="{col_hex}" '
                f'stroke-width="0.9" stroke-linejoin="round" fill-rule="evenodd"/>'
            )
        if gid:
            lines.append("  </g>")

    # 注意：为了让 svg_rig.py 拆分后 hair_flow 正确叠在主体后方，给它标记 data-z="back"
    if layers["hair_flow"]:
        lines.append(f'  <g id="hair_flow" data-pivot="{pivot_map["hair_flow"]}" data-z="back">')
        for col_hex, d, _ in sorted(layers["hair_flow"], key=lambda x: x[2]):
            lines.append(
                f'    <path d="{d}" fill="{col_hex}" stroke="{col_hex}" '
                f'stroke-width="0.9" stroke-linejoin="round" fill-rule="evenodd"/>'
            )
        lines.append("  </g>")

    _emit_group(None, layers["base"])
    _emit_group("ribbon", layers["ribbon"], pivot_map["ribbon"])
    _emit_group("accessory", layers["accessory"], pivot_map["accessory"])
    lines.append("</svg>\n")

    svg_text = "\n".join(lines)
    target_path.write_text(svg_text, encoding="utf-8")

    rig_layers = [k for k in ("hair_flow", "ribbon", "accessory") if layers[k]]
    meta = {
        "ok": True,
        "asset_id": f"characters/{target_path.name}",
        "path": str(target_path),
        "width": cw,
        "height": ch,
        "file_kb": round(len(svg_text.encode("utf-8")) / 1024.0, 1),
        "path_count": path_count,
        "palette": palette_hex,
        "rig_layers": rig_layers,
        "recommended_asset_config": {
            "src": f"characters/{target_path.name}",
            "tint": "original",
            "layer": "mid",
            "rig": {"amp": 1.0, "speed": 1.0},
            "rim_light": {
                "color": palette_hex.get("hair_primary") or "#F5BE68",
                "dx": -5,
                "dy": -3,
                "blur": 7,
                "alpha": 0.45,
            },
            "motion": {"type": "character_breathe", "amp": 5, "speed": 1.4},
        },
    }
    return meta
