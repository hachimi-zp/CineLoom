"""CineLoom P2-2 普通图片 / AI 生成人物图一键去底剪影化预处理管线。

特性：
- 零额外重依赖：基于内置 Pillow + NumPy 实现边界种子自适应色彩距离抠图与羽化平滑；
- 若用户额外安装了 `rembg`（`pip install cineloom[cutout]`），自动优先调用神经网络精确抠图；
- 支持两种输出模式：
  - `silhouette`（默认）：转为纯黑 `#000` 抗锯齿透明底 PNG，无缝融入 2.5D 视差层并享受统一着色 + 方向性逆光金边；
  - `cutout`：保留原图色彩的透明底抠图 PNG（在剧本中配 `tint: "original"` 使用）。
"""

from __future__ import annotations

from collections import deque
from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np
from PIL import Image, ImageFilter

from ..config import SILHOUETTES_DIR


def _try_rembg_alpha(img: Image.Image) -> Optional[np.ndarray]:
    try:
        from rembg import remove  # type: ignore

        rgba = remove(img.convert("RGBA"))
        return np.array(rgba, dtype=np.uint8)[:, :, 3]
    except Exception:
        return None


def _numpy_border_matting_alpha(rgb: np.ndarray, threshold: Optional[float] = None) -> np.ndarray:
    """
    零依赖纯 NumPy 边界连通域去底抠图：
    1. 采样图像四条边界像素估算背景中位色与色彩波动；
    2. 对外围贴边且与背景色接近的像素执行 BFS 连通洪泛标记为背景（保护主体内部同色高亮区域不被误掏空）；
    3. 结合轻度羽化得到平滑抗锯齿 Alpha 通道。
    """
    h, w, _ = rgb.shape
    # 在工作分辨率（长边 ≤ 320）做连通域分析，既快又抗噪
    scale = min(1.0, 320.0 / max(h, w))
    sw = max(16, int(round(w * scale)))
    sh = max(16, int(round(h * scale)))

    small_img = Image.fromarray(rgb, mode="RGB").resize((sw, sh), Image.Resampling.BILINEAR)
    s_arr = np.asarray(small_img, dtype=np.float32)

    border = max(2, min(6, min(sw, sh) // 20))
    strips = np.concatenate(
        [
            s_arr[:border, :, :].reshape(-1, 3),
            s_arr[-border:, :, :].reshape(-1, 3),
            s_arr[:, :border, :].reshape(-1, 3),
            s_arr[:, -border:, :].reshape(-1, 3),
        ],
        axis=0,
    )
    bg_color = np.median(strips, axis=0)
    border_dists = np.linalg.norm(strips - bg_color, axis=1)
    bg_spread = float(np.percentile(border_dists, 85))

    dist_map = np.linalg.norm(s_arr - bg_color, axis=2)
    if threshold is not None and threshold > 0:
        eff_thresh = float(threshold)
    else:
        # 自适应阈值：贴合背景波动并防止过度侵蚀主体
        p70 = float(np.percentile(dist_map, 70))
        eff_thresh = max(26.0, min(92.0, max(bg_spread * 1.45 + 14.0, p70 * 0.55)))

    bg_candidate = dist_map <= eff_thresh
    visited = np.zeros((sh, sw), dtype=bool)
    queue: deque[tuple[int, int]] = deque()

    # 从四条边注入背景种子
    for x in range(sw):
        if bg_candidate[0, x]:
            visited[0, x] = True
            queue.append((0, x))
        if bg_candidate[sh - 1, x]:
            visited[sh - 1, x] = True
            queue.append((sh - 1, x))
    for y in range(sh):
        if bg_candidate[y, 0] and not visited[y, 0]:
            visited[y, 0] = True
            queue.append((y, 0))
        if bg_candidate[y, sw - 1] and not visited[y, sw - 1]:
            visited[y, sw - 1] = True
            queue.append((y, sw - 1))

    while queue:
        cy, cx = queue.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < sh and 0 <= nx < sw and not visited[ny, nx] and bg_candidate[ny, nx]:
                visited[ny, nx] = True
                queue.append((ny, nx))

    fg_small = (~visited).astype(np.float32)

    # 若四边都是背景且主体占比过小，回退为基于亮度反差的主体提取
    fg_ratio = float(fg_small.mean())
    if fg_ratio < 0.02 or fg_ratio > 0.985:
        lum = 0.299 * s_arr[:, :, 0] + 0.587 * s_arr[:, :, 1] + 0.114 * s_arr[:, :, 2]
        bg_lum = float(np.median(np.concatenate([lum[0, :], lum[-1, :], lum[:, 0], lum[:, -1]])))
        fg_small = (np.abs(lum - bg_lum) > 28.0).astype(np.float32)

    mask_img = Image.fromarray((fg_small * 255.0).astype(np.uint8), mode="L")
    mask_img = mask_img.resize((w, h), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(radius=1.2))
    alpha = np.asarray(mask_img, dtype=np.float32)
    # 轻微锐化半透明过渡带，确保剪影轮廓利落无毛边
    alpha = np.clip((alpha - 42.0) * (255.0 / 172.0), 0.0, 255.0).astype(np.uint8)
    return alpha


def convert_image_to_asset(
    input_path: Path,
    out_path: Optional[Path] = None,
    mode: str = "silhouette",  # silhouette | cutout
    threshold: Optional[float] = None,
    max_dim: int = 1024,
    use_rembg: bool = True,
) -> Dict[str, Any]:
    """将任意本地图片（JPG/PNG/WebP）转为透明底电影剪影或保色抠图 PNG 并入库。"""
    src = Path(input_path)
    if not src.exists():
        raise FileNotFoundError(f"找不到输入图片: {src}")

    norm_mode = "cutout" if (mode or "").strip().lower() == "cutout" else "silhouette"
    img = Image.open(src).convert("RGBA")

    # 限制过大原图尺寸以加速处理
    if max(img.width, img.height) > max_dim:
        img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)

    rgba_arr = np.asarray(img, dtype=np.uint8)
    existing_alpha = rgba_arr[:, :, 3]
    transparent_ratio = float((existing_alpha < 245).mean())

    method = "existing_alpha"
    if transparent_ratio >= 0.03:
        alpha = existing_alpha
    else:
        rembg_alpha = _try_rembg_alpha(img) if use_rembg else None
        if rembg_alpha is not None:
            alpha = rembg_alpha
            method = "rembg_neural"
        else:
            alpha = _numpy_border_matting_alpha(rgba_arr[:, :, :3], threshold=threshold)
            method = "numpy_border_matting"

    # 裁剪紧凑包围盒（保留 16px 呼吸边距）
    ys, xs = np.where(alpha > 20)
    if len(xs) > 0 and len(ys) > 0:
        pad = 16
        x0 = max(0, int(xs.min()) - pad)
        y0 = max(0, int(ys.min()) - pad)
        x1 = min(img.width, int(xs.max()) + pad + 1)
        y1 = min(img.height, int(ys.max()) + pad + 1)
    else:
        x0, y0, x1, y1 = 0, 0, img.width, img.height

    cropped_alpha = alpha[y0:y1, x0:x1]
    out_h, out_w = cropped_alpha.shape
    out_rgba = np.zeros((out_h, out_w, 4), dtype=np.uint8)
    if norm_mode == "cutout":
        out_rgba[:, :, :3] = rgba_arr[y0:y1, x0:x1, :3]
    else:
        out_rgba[:, :, :3] = 0  # 纯黑电影剪影，渲染期由 hybrid_engine 统一着色 + 加逆光金边
    out_rgba[:, :, 3] = cropped_alpha

    dest = out_path or (SILHOUETTES_DIR / f"{src.stem}_{norm_mode}.png")
    dest.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(out_rgba, mode="RGBA").save(dest, format="PNG", optimize=True)

    asset_id = f"silhouettes/{dest.name}" if dest.parent.resolve() == SILHOUETTES_DIR.resolve() else str(dest.resolve())
    return {
        "ok": True,
        "asset_id": asset_id,
        "path": str(dest.resolve()),
        "width": out_w,
        "height": out_h,
        "mode": norm_mode,
        "method": method,
    }
