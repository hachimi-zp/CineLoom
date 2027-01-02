"""CineLoom P0-4 单幕增量内容哈希缓存（Incremental Scene Cache & Partial Re-render）。

核心设计：
1. 将整片总帧数严格按各幕时间戳划分为连续无间隙的帧区间 `[start_frame, end_frame)`；
2. 为每一幕计算确定性 SHA-256 哈希键，涵盖：
   - 舞台前端引擎代码指纹（`web/stage/*.js`, `stage.css`）
   - 画幅、分辨率、帧率、JPEG 质量与全局视觉参数（`hud` / `post_fx` / `subtitle_style` / `default_transition`）
   - 本幕结构、台词字幕、关键词踩点 `cues`、引用的剪影文件指纹
   - 上一幕尾帧视觉签名（确保转场叠化帧 100% 像素一致）
3. 未改动的分幕直接命中磁盘缓存 MP4（0ms 跳过浏览器渲染），仅并行渲染发生变化的幕，
   最后通过 FFmpeg `-f concat -c:v copy` 无损拼合并一次性完成演播室混音。
"""

from __future__ import annotations

import math
import os
import hashlib
import json
from dataclasses import dataclass, replace
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, List, Sequence, Set, Tuple

from ..config import MOMENTUM_TRANSITIONS, OUTPUT_DIR, STAGE_DIR

if TYPE_CHECKING:
    from ..engine.timeline import TimedScene, TimedSubtitle


CACHE_ROOT_DIR = OUTPUT_DIR / "_scene_cache"


@dataclass
class SceneCacheEntry:
    scene_index: int
    chapter: str
    start_frame: int
    end_frame: int
    cache_key: str
    cache_path: Path
    video_encoder: str = "libx264"

    @property
    def frame_count(self) -> int:
        return max(0, self.end_frame - self.start_frame)


def parse_only_scenes(spec: str | Sequence[int] | None, scene_count: int) -> Set[int]:
    """
    解析局部重渲分幕选择器，返回 0-based 分幕索引集合。
    CLI 传入字符串时按人类习惯的 1-based 解析（如 "3" / "2,4" / "2-4"）；
    传入整数序列时默认按 1-based 解析。
    """
    if not spec or scene_count <= 0:
        return set()
    result: Set[int] = set()
    if isinstance(spec, str):
        for token in spec.replace("，", ",").split(","):
            tok = token.strip()
            if not tok:
                continue
            if "-" in tok:
                parts = tok.split("-", 1)
                try:
                    a, b = int(parts[0].strip()), int(parts[1].strip())
                    for idx_1 in range(min(a, b), max(a, b) + 1):
                        if 1 <= idx_1 <= scene_count:
                            result.add(idx_1 - 1)
                except ValueError:
                    continue
            else:
                try:
                    idx_1 = int(tok)
                    if 1 <= idx_1 <= scene_count:
                        result.add(idx_1 - 1)
                except ValueError:
                    continue
    else:
        for item in spec:
            try:
                idx_1 = int(item)
                if 1 <= idx_1 <= scene_count:
                    result.add(idx_1 - 1)
            except (TypeError, ValueError):
                continue
    return result


def compute_stage_engine_fingerprint() -> str:
    """对舞台前端 JS/CSS 求稳定指纹；一旦升级前端渲染引擎，自动使旧分幕缓存失效。"""
    h = hashlib.sha256()
    for p in sorted(STAGE_DIR.iterdir()):
        if p.suffix in (".js", ".css") and p.is_file():
            h.update(p.name.encode("utf-8"))
            h.update(p.read_bytes())
    return h.hexdigest()[:16]


def compute_scene_frame_slices(
    timed_scenes: Sequence[TimedScene],
    total_frames: int,
    fps: int,
) -> List[Tuple[int, int, int]]:
    """按分幕时间戳将 [0, total_frames) 严格连续划分为每幕的 (scene_idx, start_frame, end_frame)。"""
    if not timed_scenes or total_frames <= 0:
        return []
    slices: List[Tuple[int, int, int]] = []
    cur = 0
    last_idx = len(timed_scenes) - 1
    for i, sc in enumerate(timed_scenes):
        if i == last_idx:
            end_f = total_frames
        else:
            # First frame whose physical timestamp belongs to the next scene.
            raw_end = math.ceil(sc.end_sec * fps)
            # 确保至少留出 1 帧给剩余每一幕
            max_allowed = total_frames - (last_idx - i)
            end_f = max(cur + 1, min(max_allowed, raw_end))
        slices.append((sc.index, cur, end_f))
        cur = end_f
    return slices


def _asset_fingerprint(src: str) -> str:
    if not src:
        return ""
    if src.startswith("data:"):
        return hashlib.sha256(src.encode("utf-8")).hexdigest()[:12]
    from ..engine.stage_builder import resolve_asset_path

    resolved = resolve_asset_path(src)
    if not resolved or not resolved.exists():
        return f"missing:{src}"
    return hashlib.sha256(resolved.read_bytes()).hexdigest()


def _scene_visual_signature(sc: TimedScene, width=0, height=0) -> Dict[str, Any]:
    # Shared inventory includes src and cast portraits for all dedicated stages, including chat_stage and prism_stage.
    # Engine package initialization also imports the renderer.
    from ..engine.stage_builder import iter_scene_assets
    from ..engine.vtracer_rig import resolve_character_pack_pose

    atlas = (sc.composition or {}).get("atlas_stage")
    if atlas:
        # The compiler shares a world across scenes. Future entrances cannot affect
        # earlier frames, except when an already scheduled camera targets them.
        until = sc.end_sec + .05
        active = dict(atlas)
        # Marker definitions are editor metadata. Visual consumers already carry
        # absolute times, while silence windows only affect the separate mix.
        for key in ("markers", "resolved_markers", "sfx_silence_windows"):
            active.pop(key, None)
        for key in ("track", "motion"):
            active[key] = [x for x in atlas.get(key, []) if x["start"] <= until]
        focus = set()
        for stop in active["track"]:
            ids = stop.get("focus_node") or []
            focus.update([ids] if isinstance(ids, str) else ids)
        from .visibility import outside_card
        for edge in atlas.get("edges", []):
            focus.update([edge.get("from"), edge.get("to")])
        focus.update(m["target"] for m in active["motion"] if m["end"] >= sc.start_sec-.05)
        for key in ("nodes", "edges", "timeline_spines"):
            active[key] = [x for x in atlas.get(key, []) if x.get("enter", 0) <= until or x.get("id") in focus]
        active["nodes"] = [
            n for n in active["nodes"]
            if n["id"] in focus or (
                n.get("leave", math.inf) >= sc.start_sec-.05 and not
                outside_card(n, active["track"], sc.start_sec-.05, width, height)
            )
        ]
        # Shared cards can enter at the shutter boundary of a previous scene.
        # Keep order and values, distinguishing pending from completed edits.
        def visual_times(items):
            for item in items:
                if item["end"] < sc.start_sec - .05:
                    yield {**item, "start": "past", "end": "past"}
                elif item["start"] > until:
                    yield {**item, "start": "future", "end": "future"}
                else:
                    yield item

        for key in ("track", "motion"):
            active[key] = list(visual_times(active[key]))

        def visible_layers(node):
            out = dict(node)
            for key in ("steps", "graphics", "paper_marks"):
                if key in node:
                    layers = node[key]
                    if key == "steps" and node["kind"] == "morph_chart":
                        layers = [s for s in layers if s["start"] <= until]
                    out[key] = list(visual_times(layers))
            if "ink_marks" in node:
                # The original index seeds the pen even if earlier marks have faded.
                ink = {}
                for i, mark in enumerate(node["ink_marks"]):
                    if mark["start"] > until or mark.get("end_at", math.inf) < sc.start_sec - .05:
                        continue
                    visible = {k: v for k, v in mark.items() if k not in ("sfx", "sfx_gain")}
                    if visible.get("end_at", math.inf) - visible.get("fade_out", 0) > until:
                        visible.pop("end_at", None)
                        visible.pop("fade_out", None)
                    ink[i] = next(visual_times([visible]))
                if ink:
                    out["ink_marks"] = ink
                else:
                    out.pop("ink_marks")
            return out

        active["nodes"] = [visible_layers(node) for node in active["nodes"]]
        sc = replace(sc, composition={**sc.composition, "atlas_stage": active})
    asset_fps: Dict[str, Any] = {}
    for kind, obj in iter_scene_assets(sc):
        if kind == "actor":
            pack = resolve_character_pack_pose(
                str(obj.get("character", "")), str(obj.get("pose", "")),
                pack_dir=str(obj.get("pack_dir", "")).strip() or None,
            )
            if pack:
                key, path, metadata = pack
                asset_fps[key] = [_asset_fingerprint(str(path)), metadata]
        else:
            src = str(obj.get("src", "")).strip()
            if src and src not in asset_fps:
                asset_fps[src] = _asset_fingerprint(src)
    return {
        "index": sc.index,
        "scene_id": sc.scene_id,
        "chapter": sc.chapter,
        "start": sc.start_sec,
        "end": sc.end_sec,
        "year": sc.year,
        "year_sub": sc.year_sub,
        "transition": sc.transition,
        "subtitle_style": sc.subtitle_style,
        "composition": sc.composition,
        "params": ({k: v for k, v in sc.params.items() if k != "composition"} if atlas else sc.params),
        "cues": [
            {"t": c.t, "action": c.action, "duration": c.duration, "intensity": c.intensity}
            for c in (sc.resolved_cues or [])
        ],
        "assets_fp": asset_fps,
    }


def compute_scene_cache_entries(
    project: Dict[str, Any],
    timed_scenes: Sequence[TimedScene],
    subtitles: Sequence[TimedSubtitle],
    total_frames: int,
    fps: int,
    width: int,
    height: int,
    aspect: str,
    jpeg_quality: int = 90,
    cache_root: Path | None = None,
    video_encoder: str = "",
    backend: str = "chromium",
) -> List[SceneCacheEntry]:
    """为每一幕生成确定的缓存路径与帧范围。"""
    engine_fp = compute_stage_engine_fingerprint()
    slices = compute_scene_frame_slices(timed_scenes, total_frames, fps)
    bucket = (cache_root or CACHE_ROOT_DIR) / f"{width}x{height}_{fps}fps"
    # Computing keys is read-only. The encoder creates the bucket on a cache miss.

    global_sig = {
        "adaptive_blur": os.environ.get("CINELOOM_ADAPTIVE_BLUR", "1") != "0",
        "canvas_jpeg": os.environ.get("CINELOOM_CANVAS_JPEG", "1") != "0",
        "engine_fp": engine_fp,
        "video_encoder": video_encoder or "libx264",
        "bpm": project.get("bpm", 0),
        "beat_times": project.get("beat_times", []),
        "aspect": aspect,
        "width": width,
        "height": height,
        "fps": fps,
        "shutter_angle": project.get("shutter_angle"),
        "shutter_samples": project.get("shutter_samples", 5),
        "force_blur": bool(project.get("force_blur")),
        "jpeg_quality": jpeg_quality,
        "scene_count": len(timed_scenes),
        "brand_en": project.get("brand_en", "CINELOOM"),
        "brand_zh": project.get("brand_zh", "影织"),
        "ep_meta": project.get("ep_meta", project.get("title", "")),
        "geo_tag": project.get("geo_tag", ""),
        "hud": project.get("hud") or {},
        "post_fx": project.get("post_fx", {}),
        "default_transition": project.get("default_transition", "crossfade"),
        "subtitle_style": project.get("subtitle_style", "cinema"),
    }

    if backend != "chromium":
        global_sig["backend"] = backend
        if backend == "gpu":
            files = ("atlas_gpu.py", "atlas_math.py", "atlas_shaders.py", "atlas_bake.js")
            global_sig["gpu_engine"] = hashlib.sha256(
                b"".join(Path(__file__).with_name(f).read_bytes() for f in files)
            ).hexdigest()[:16]

    if project.get("space"):
        from ..engine.space import model_path, portrait_paths
        space = project["space"]
        global_sig["portraits"] = {src: hashlib.sha256(path.read_bytes()).hexdigest()
                                   for src, path in portrait_paths(space).items()}
        global_sig["space"] = {k: v for k, v in space.items() if k != "sound"}
        if space.get("model"):
            global_sig["model"] = hashlib.sha256(model_path(space["model"]).read_bytes()).hexdigest()
    # Projection and layout use full design pixels even on a low-density surface.
    from ..config import ASPECT_DIMENSIONS
    viewport = ASPECT_DIMENSIONS.get(aspect, (width, height))
    scene_sigs = [_scene_visual_signature(sc, *viewport) for sc in timed_scenes]
    entries: List[SceneCacheEntry] = []

    for i, (sc, (_, sf, ef)) in enumerate(zip(timed_scenes, slices)):
        overlapping_subs = [
            {
                "start": round(sb.start_sec, 4),
                "end": round(sb.end_sec, 4),
                "raw": sb.raw_text,
                "is_quote": bool(sb.is_quote),
                "words": sb.word_spans,
            }
            for sb in subtitles
            if sb.end_sec >= sc.start_sec - 0.05 and sb.start_sec <= sc.end_sec + 0.05
        ]
        trans = sc.transition or (sc.params or {}).get("transition") or project.get("default_transition", "crossfade")
        next_sig = None
        if i + 1 < len(timed_scenes):
            nxt = timed_scenes[i + 1]
            kind = nxt.transition or (nxt.params or {}).get("transition") or global_sig["default_transition"]
            if kind in MOMENTUM_TRANSITIONS:
                next_sig = scene_sigs[i + 1]
        prev_sig = scene_sigs[i - 1] if (i > 0 and trans != "none") else None

        payload = {
            "global": global_sig,
            "frames": [sf, ef],
            "scene": scene_sigs[i],
            "prev_scene_for_transition": prev_sig,
            "next_scene_for_transition": next_sig,
            "subtitles": overlapping_subs,
        }
        raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        key = hashlib.sha256(raw).hexdigest()[:24]
        entries.append(
            SceneCacheEntry(
                scene_index=sc.index,
                chapter=sc.chapter,
                start_frame=sf,
                end_frame=ef,
                cache_key=key,
                video_encoder=video_encoder or "libx264",
                cache_path=bucket / f"s{sc.index:02d}_{key}.mp4",
            )
        )
    return entries


def clear_scene_cache(cache_root: Path | None = None) -> int:
    """清理磁盘分幕缓存，返回删除的分片数量。"""
    root = cache_root or CACHE_ROOT_DIR
    if not root.exists():
        return 0
    removed = 0
    for f in root.rglob("*.mp4"):
        try:
            f.unlink()
            removed += 1
        except OSError:
            pass
    return removed
