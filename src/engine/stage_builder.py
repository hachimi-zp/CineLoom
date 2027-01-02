"""舞台 HTML 组装器（支持 16:9 / 9:16 双画幅、内联剪影资产与精确关键词 cue 注入）。"""

from __future__ import annotations

import base64
import html
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Sequence

from ..config import ASPECT_DIMENSIONS, ASSETS_DIR, BASE_DIR, CHARACTER_PACKS_DIR, CHARACTERS_DIR, EDITORIAL_DIR, SILHOUETTES_DIR, STAGE_DIR
from .svg_rig import extract_svg_rig_spec
from .timeline import TimedScene, TimedSubtitle
from .vtracer_rig import resolve_character_pack_pose


ROOM_IMAGE_FIELDS = ("bg_src", "src", "guide_src", "outside_src", "inside_src")


def format_highlighted_subtitle_html(raw_text: str) -> str:
    """将含【关键词】的字幕转为白字 + 橙金高亮 HTML。"""
    parts = re.split(r"(【[^】]+】)", raw_text)
    out = []
    for p in parts:
        if not p:
            continue
        if p.startswith("【") and p.endswith("】"):
            out.append(f'<span class="kw">{html.escape(p[1:-1])}</span>')
        else:
            out.append(html.escape(p))
    return "".join(out)


def resolve_asset_path(src: str) -> Path | None:
    """解析剧本中引用的剪影/贴图路径（支持 silhouettes/xxx.svg、assets/... 或绝对路径）。"""
    if not src:
        return None
    raw = str(src).strip()
    if raw.startswith(("data:", "http://", "https://")):
        return None

    candidates = [
        Path(raw),
        EDITORIAL_DIR / raw,
        CHARACTERS_DIR / raw,
        SILHOUETTES_DIR / raw,
        ASSETS_DIR / raw,
        BASE_DIR / raw,
    ]
    norm = raw.replace("\\", "/")
    for legacy_pack in ("pearl/", "zipzippipe/", "wenxin/"):
        if norm.startswith(f"character_packs/{legacy_pack}"):
            candidates.append(ASSETS_DIR / norm.replace("character_packs/", "character_packs/faceless/", 1))
        elif norm.startswith(f"assets/character_packs/{legacy_pack}"):
            candidates.append(BASE_DIR / norm.replace("assets/character_packs/", "assets/character_packs/faceless/", 1))
    for cand in candidates:
        try:
            if cand.exists() and cand.is_file():
                return cand.resolve()
        except OSError:
            continue
    return None


def file_to_data_uri(path: Path) -> str:
    ext = path.suffix.lower()
    mime_map = {
        ".svg": "image/svg+xml",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
    }
    mime = mime_map.get(ext, "application/octet-stream")
    raw_bytes = path.read_bytes()
    if ext == ".svg":
        raw_bytes = _ensure_svg_bytes_intrinsic_size(raw_bytes)
    b64 = base64.b64encode(raw_bytes).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _ensure_svg_bytes_intrinsic_size(raw_bytes: bytes, target_long_edge: float = 1024.0) -> bytes:
    """补全 SVG 显式 width/height（长边至少 1024px，严格维持 viewBox 纵横比），防止 Chrome 默认 300x150 光栅化发糊。"""
    import xml.etree.ElementTree as ET

    try:
        root = ET.fromstring(raw_bytes)
        vb_raw = root.attrib.get("viewBox") or root.attrib.get("viewbox") or ""
        nums = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", vb_raw)]
        if len(nums) >= 4 and nums[2] > 0 and nums[3] > 0:
            vw, vh = nums[2], nums[3]
            scale = max(1.0, float(target_long_edge) / max(vw, vh))
            root.attrib["width"] = str(max(16, int(round(vw * scale))))
            root.attrib["height"] = str(max(16, int(round(vh * scale))))
            return ET.tostring(root, encoding="utf-8", xml_declaration=False)
    except Exception:
        pass
    return raw_bytes


def iter_scene_assets(sc: TimedScene):
    """Single inventory for stage inlining and cache invalidation."""
    comp = sc.composition or (sc.params or {}).get("composition")
    if not isinstance(comp, dict):
        return
    for kind, key in (("asset", "assets"), ("actor", "actors")):
        for obj in comp.get(key) or []:
            if isinstance(obj, dict):
                yield kind, obj
    for key, field in (("background_image", "src"), ("quill_manuscript", "quill_src")):
        obj = comp.get(key)
        if isinstance(obj, dict) and obj.get(field):
            yield "asset", {"src": obj[field], "rig": False}
    parade = comp.get("portrait_parade")
    if isinstance(parade, dict):
        for item in parade.get("items") or []:
            if isinstance(item, dict) and item.get("src"):
                yield "asset", {"src": item["src"], "rig": False}
    split = comp.get("diagonal_split")
    if isinstance(split, dict):
        for side in ("left", "right"):
            panel = split.get(side)
            for kind in ("actor", "asset"):
                if isinstance(panel, dict) and isinstance(panel.get(kind), dict):
                    yield kind, panel[kind]
    shatter = comp.get("shatter_stage")
    if isinstance(shatter, dict):
        for item in (shatter, {"src": shatter.get("guide_src")}, shatter.get("character"),
                     *(shatter.get("cast") or [])):
            if isinstance(item, dict) and item.get("src"):
                yield "asset", {"src": item["src"], "rig": False}
    for stage_key in ("micro_stage", "hallucination_stage", "arena_stage", "room_stage", "agi_stage", "debate_stage", "chat_stage", "prism_stage", "dialogue_stage", "temperature_stage", "temperature_v3_stage"):
        stage = comp.get(stage_key)
        if not isinstance(stage, dict):
            continue
        fields = ROOM_IMAGE_FIELDS if stage_key == "room_stage" else ("guide_src", "src")
        for key in fields:
            if stage.get(key):
                yield "asset", {"src": stage[key], "rig": False}
        if stage_key == "dialogue_stage" and stage.get("layout") == "comic":
            for panel in stage.get("page", []):
                for member in panel["cast"]:
                    yield "asset", {"src": member["src"], "rig": False}
        groups = ("cast", "rows") if stage_key == "arena_stage" else ("cast",)
        for group in groups:
            for member in stage.get(group) or []:
                if isinstance(member, dict) and member.get("src"):
                    yield "asset", {"src": member["src"], "rig": False}
    for node in (comp.get("spatial_board") or {}).get("nodes", []):
        if node.get("src"):
            yield "asset", {"src": node["src"], "rig": False}
    for member in ((comp.get("atlas_stage") or {}).get("take") or {}).get("cast", []):
        yield "asset", {"src": member["src"], "rig": False}
    for panel in (comp.get("atlas_stage") or {}).get("panels", []):
        yield "asset", {"src": panel["src"], "rig": False}
    for node in (comp.get("atlas_stage") or {}).get("nodes", []):
        for key in ("src", "thumb"):
            if node.get(key):
                yield "asset", {"src": node[key], "rig": False}
        poses = node.get("poses")
        if isinstance(poses, dict):
            for p_src in poses.values():
                if isinstance(p_src, str) and p_src.strip():
                    yield "asset", {"src": p_src.strip(), "rig": False}
        for g_src in node.get("gallery") or []:
            if isinstance(g_src, str) and g_src.strip():
                yield "asset", {"src": g_src.strip(), "rig": False}
    for act in (comp.get("atlas_stage") or {}).get("motion", []):
        if isinstance(act, dict) and act.get("resolved_src"):
            yield "asset", {"src": act["resolved_src"], "rig": False}
    for turn in ((comp.get("atlas_stage") or {}).get("dialogue") or {}).get("turns", []):
        if isinstance(turn, dict):
            for key in ("resolved_src", "listener_src"):
                if turn.get(key):
                    yield "asset", {"src": turn[key], "rig": False}
    cyber = comp.get("cyber_stage")
    if isinstance(cyber, dict):
        for field in ("think_src", "point_src", "src"):
            if cyber.get(field):
                yield "asset", {"src": cyber[field], "rig": False}
        for list_key in ("panels", "items", "cast"):
            for item in cyber.get(list_key) or []:
                if isinstance(item, dict) and item.get("src"):
                    yield "asset", {"src": item["src"], "rig": False}


def _collect_inline_assets(timed_scenes: Sequence[TimedScene]) -> tuple[Dict[str, str], Dict[str, Any]]:
    inline_map: Dict[str, str] = {}
    inline_rigs: Dict[str, Any] = {}

    def _register_asset(asset: Any) -> None:
        if not isinstance(asset, dict):
            return
        src = str(asset.get("src", "")).strip()
        if not src:
            return
        if src not in inline_map:
            if src.startswith("data:"):
                inline_map[src] = src
            else:
                resolved = resolve_asset_path(src)
                if resolved:
                    inline_map[src] = file_to_data_uri(resolved)
                    if asset.get("rig") is not False and src not in inline_rigs:
                        rig_spec = extract_svg_rig_spec(resolved)
                        if rig_spec:
                            inline_rigs[src] = rig_spec

    def _register_actor_pack(actor: Any) -> None:
        if not isinstance(actor, dict):
            return
        # 若剧本 actor 指定了 pack_dir 或本地 assets/character_packs/<character>/<pose>.svg 存在，自动绑定高还原 VTracer 骨骼包
        found = resolve_character_pack_pose(
            str(actor.get("character", "")),
            str(actor.get("pose", "")),
            pack_dir=str(actor.get("pack_dir", "")).strip() or None,
        )
        if not found:
            return
        asset_key, svg_path, pack_meta = found
        if asset_key not in inline_map:
            inline_map[asset_key] = file_to_data_uri(svg_path)
            rig_spec = extract_svg_rig_spec(svg_path)
            if rig_spec:
                inline_rigs[asset_key] = rig_spec
        stature = pack_meta.get("stature") if isinstance(pack_meta.get("stature"), dict) else {}
        actor["_pack_asset"] = {
            "src": asset_key,
            "rim_color": pack_meta.get("rim_color", "#F5BE68"),
            "body_span_ratio": float(stature.get("body_span_ratio", 0.90)),
            "feet_pad_ratio": float(stature.get("feet_pad_ratio", 0.025)),
            "stature_scale": float(pack_meta.get("stature_scale", stature.get("proportion_scale", 1.0))),
            "body_type": str(pack_meta.get("body_type", stature.get("body_type", "standard"))),
        }

    for sc in timed_scenes:
        for kind, obj in iter_scene_assets(sc):
            if kind == "actor":
                _register_actor_pack(obj)
            else:
                _register_asset(obj)
    return inline_map, inline_rigs


def list_available_characters() -> List[Dict[str, str]]:
    """列出 assets/characters/ 下的所有无眼扁平矢量角色资产。"""
    items: List[Dict[str, str]] = []
    if not CHARACTERS_DIR.exists():
        return items
    for ext in ("*.svg", "*.png", "*.webp"):
        for f in sorted(CHARACTERS_DIR.glob(ext)):
            items.append(
                {
                    "id": f"characters/{f.name}",
                    "name": f.stem,
                    "filename": f.name,
                    "ext": f.suffix.lower(),
                }
            )
    return items


def list_available_editorial_assets() -> List[Dict[str, str]]:
    """列出 assets/editorial/ 下的 V8.0 版画场景、羽毛笔与历史人物肖像资产。"""
    items: List[Dict[str, str]] = []
    if not EDITORIAL_DIR.exists():
        return items
    for f in sorted(EDITORIAL_DIR.rglob("*")):
        if not f.is_file() or f.suffix.lower() not in (".svg", ".png", ".jpg", ".jpeg", ".webp"):
            continue
        rel = f.relative_to(ASSETS_DIR).as_posix()
        items.append(
            {
                "id": rel,
                "name": f.stem,
                "filename": f.name,
                "ext": f.suffix.lower(),
            }
        )
    return items


def list_available_silhouettes() -> List[Dict[str, str]]:
    """列出 assets/silhouettes/ 下的所有可用剪影资产。"""
    items: List[Dict[str, str]] = []
    if not SILHOUETTES_DIR.exists():
        return items
    for ext in ("*.svg", "*.png", "*.webp"):
        for f in sorted(SILHOUETTES_DIR.glob(ext)):
            items.append(
                {
                    "id": f"silhouettes/{f.name}",
                    "name": f.stem,
                    "filename": f.name,
                    "ext": f.suffix.lower(),
                }
            )
    return items


def _read_stage_file(name: str) -> str:
    p = STAGE_DIR / name
    if not p.exists():
        raise FileNotFoundError(f"缺少前端舞台引擎模块: {p}")
    return p.read_text(encoding="utf-8")


# 按需打包顺序表（严格保留加载依赖顺序，例如 puppet.js 必须在 print_stage.js / portrait_motion.js 之前）
_ORDERED_OPTIONAL_STAGE_FILES = (
    "presets_classic.js",
    "infographic_engine.js",
    "actor_engine.js",
    "story_primitives.js",
    "cinema_fx.js",
    "puppet.js",
    "portrait_motion.js",
    "dialogue.js",
    "comic.js",
    "space3d.min.js",
    "space.js",
    "print_stage.js",
    "cyber_cinema.js",
    "llm_micro.js",
    "myth_shatter.js",
    "hallucination_lab.js",
    "chinese_room.js",
    "spatial_board.js",
    "journey.js",
    "atlas_direction.js",
    "takes.js",
    "lab_props.js",
    "reloj.js",
    "ink_marks.js",
    "morph_chart.js",
    "study_sheet.js",
    "spatial_atlas.js",
    "temperature.js",
    "temperature_v3.js",
    "agi_ladder.js",
    "debate_ring.js",
    "midnight_chat.js",
    "sensory_prism.js",
    "arena_cards.js",
)

_DEDICATED_STAGE_JS = {
    "print_stage": ("puppet.js", "print_stage.js"),
    "cyber_stage": ("cyber_cinema.js",),
    "micro_stage": ("cyber_cinema.js", "llm_micro.js"),
    "shatter_stage": ("llm_micro.js", "myth_shatter.js"),
    "hallucination_stage": ("myth_shatter.js", "hallucination_lab.js"),
    "room_stage": ("chinese_room.js",),
    "arena_stage": ("arena_cards.js",),
    "spatial_board": ("spatial_board.js",),
    "dialogue_stage": ("puppet.js", "portrait_motion.js", "dialogue.js", "comic.js"),
    "temperature_stage": ("temperature.js",),
    "temperature_v3_stage": ("temperature_v3.js",),
    "agi_stage": ("agi_ladder.js",),
    "debate_stage": ("debate_ring.js",),
    "chat_stage": ("midnight_chat.js",),
    "prism_stage": ("sensory_prism.js",),
    "space_stage": ("space3d.min.js", "space.js"),
}


def detect_required_stage_files(
    project: Dict[str, Any],
    timed_scenes: Sequence[TimedScene],
) -> List[str]:
    """根据剧本实际使用的舞台类型与节点按需筛选 JS 模块，避免无条件内联全部 32 套实验引擎。"""
    needed: set[str] = set()
    if project.get("space"):
        needed.update(("space3d.min.js", "space.js"))

    uses_classic_or_hybrid = False
    for sc in timed_scenes:
        comp = sc.composition if isinstance(sc.composition, dict) else {}
        if sc.scene_id != "hybrid":
            uses_classic_or_hybrid = True
        matched_dedicated = False
        for key, files in _DEDICATED_STAGE_JS.items():
            if comp.get(key):
                needed.update(files)
                matched_dedicated = True
        atlas = comp.get("atlas_stage")
        if isinstance(atlas, dict):
            matched_dedicated = True
            if any(n.get("folio") for n in atlas.get("nodes", [])):
                needed.add("reloj.js")
            if any(n.get("study_sheet") or n.get("paper_marks") for n in atlas.get("nodes", [])):
                needed.add("study_sheet.js")
            needed.update(("infographic_engine.js", "puppet.js", "portrait_motion.js", "atlas_direction.js", "spatial_atlas.js"))
            if atlas.get("take"):
                needed.add("takes.js")
            if atlas.get("flight"):
                needed.add("journey.js")
            for node in atlas.get("nodes") or []:
                if not isinstance(node, dict):
                    continue
                nk = node.get("kind")
                if node.get("ink_marks") or node.get("paper_marks") or node.get("study_sheet"):
                    needed.add("ink_marks.js")
                if nk == "morph_chart":
                    needed.add("morph_chart.js")
                if nk == "journey_prop":
                    needed.add("journey.js")
                elif nk == "lab_prop":
                    needed.add("lab_props.js")
        if not matched_dedicated:
            uses_classic_or_hybrid = True
        if any(comp.get(k) for k in ("overlays", "compare", "crowd_sim", "stroke_paths")):
            needed.add("infographic_engine.js")

    if uses_classic_or_hybrid:
        needed.update(("presets_classic.js", "infographic_engine.js", "actor_engine.js",
                       "story_primitives.js", "cinema_fx.js", "puppet.js", "print_stage.js"))

    return [
        "core.js",
        *[f for f in _ORDERED_OPTIONAL_STAGE_FILES if f in needed],
        "hybrid_engine.js",
        "runtime.js",
    ]


def build_master_stage_html(
    project: Dict[str, Any],
    timed_scenes: Sequence[TimedScene],
    subtitles: Sequence[TimedSubtitle],
    total_dur: float,
    fps: int = 30,
    aspect: str = "16:9",
    shutter_angle: float | None = None,
    shutter_samples: int | None = None,
    debug_motion: bool = False,
) -> str:
    """组装自包含的 16:9 (1920x1080) 或 9:16 (1080x1920) 舞台页面（按需内联 JS 模块）。"""
    norm_aspect = "9:16" if aspect == "9:16" else "16:9"
    width, height = ASPECT_DIMENSIONS[norm_aspect]

    brand_en = str(project.get("brand_en", "CINELOOM"))
    brand_zh = str(project.get("brand_zh", "影织"))
    ep_meta = str(project.get("ep_meta", project.get("title", "")))
    geo_tag = str(project.get("geo_tag", ""))
    hud_opts = project.get("hud") or {}

    inline_assets, inline_rigs = _collect_inline_assets(timed_scenes)
    space = project.get("space")
    if space:
        from .space import portrait_paths
        for src, path in portrait_paths(space).items():
            inline_assets[src] = file_to_data_uri(path)
        if space.get("model"):
            from .space import check_glb, model_path
            check_glb(space["model"])
            inline_assets[space["model"]] = file_to_data_uri(model_path(space["model"]))
    scenes_payload = [
        {
            "index": s.index,
            "scene_id": s.scene_id,
            "chapter": s.chapter,
            "start": s.start_sec,
            "end": s.end_sec,
            "year": s.year,
            "year_sub": s.year_sub,
            "transition": s.transition,
            "subtitle_style": s.subtitle_style,
            "composition": s.composition,
            "params": s.params,
            "cues": [
                {
                    "t": c.t,
                    "action": c.action,
                    "duration": c.duration,
                    "intensity": c.intensity,
                }
                for c in (s.resolved_cues or [])
            ],
        }
        for s in timed_scenes
    ]
    subs_payload = [
        {
            "start": round(sb.start_sec, 4),
            "end": round(sb.end_sec, 4),
            "html": format_highlighted_subtitle_html(sb.raw_text),
            "is_quote": bool(sb.is_quote),
            "words": sb.word_spans,
        }
        for sb in subtitles
    ]

    stage_config = {
        "aspect": norm_aspect,
        "width": width,
        "height": height,
        "scenes": scenes_payload,
        "subtitles": subs_payload,
        "total_dur": round(total_dur, 4),
        "fps": fps,
        "debug_motion": debug_motion,
        "shutter_angle": project.get("shutter_angle") if shutter_angle is None else shutter_angle,
        "shutter_samples": project.get("shutter_samples", 5) if shutter_samples is None else shutter_samples,
        "force_blur": bool(project.get("force_blur")),
        "beats": project.get("beat_times", []),
        "bpm": project.get("bpm", 0),
        "hud": hud_opts,
        "post_fx": project.get("post_fx", {}),
        "default_transition": str(project.get("default_transition", "crossfade")),
        "subtitle_style": str(project.get("subtitle_style", "cinema")),
        "space": space,
        "inline_assets": inline_assets,
        "inline_rigs": inline_rigs,
    }
    config_json = json.dumps(stage_config, ensure_ascii=False).replace("</", "<\\/")

    css_text = _read_stage_file("stage.css")
    script_files = detect_required_stage_files(project, timed_scenes)
    script_tags = "\n".join(f"<script>\n{_read_stage_file(fname)}\n</script>" for fname in script_files)
    aspect_cls = "aspect-9x16" if norm_aspect == "9:16" else "aspect-16x9"

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
:root {{ --stage-w: {width}px; --stage-h: {height}px; }}
{css_text}
</style>
</head>
<body>
<div id="stage" class="{aspect_cls}">
  <canvas id="bgCanvas" width="{width}" height="{height}"></canvas>
  <div class="vignette"></div>

  <div class="bracket b-tl"></div>
  <div class="bracket b-tr"></div>
  <div class="bracket b-bl"></div>
  <div class="bracket b-br"></div>

  <div class="hud-tl">
    <div class="hud-brand">{html.escape(brand_en)}<span>·</span>{html.escape(brand_zh)}</div>
    <div class="hud-sub">{html.escape(ep_meta)}</div>
  </div>
  <div class="hud-tr">
    <div class="hud-ch-idx" id="hudChIdx">CHAPTER 01 / {len(timed_scenes):02d}</div>
    <div class="hud-ch-name" id="hudChName"></div>
    <div class="ch-bars" id="chBars"></div>
  </div>

  <div id="flipClock">
    <div class="fc-digits" id="fcDigits"></div>
    <div class="fc-year-lbl" id="fcYearLbl"></div>
    <div class="fc-sub-lbl" id="fcSubLbl"></div>
  </div>

  <div id="skyHook">
    <div class="sh-l1" id="shL1"></div>
    <div class="sh-l2" id="shL2"></div>
    <div class="sh-l3" id="shL3"></div>
  </div>

  <div id="vCalli">
    <div class="vc-col" id="vcMain"></div>
    <div class="vc-col sub" id="vcSub"></div>
  </div>

  <div id="outroCard">
    <div class="oc-eye" id="ocEye"></div>
    <div class="oc-title" id="ocTitle"></div>
    <div class="oc-en" id="ocEn"></div>
    <div class="oc-cta" id="ocCta"></div>
  </div>

  <div class="hud-bl">{html.escape(geo_tag)}</div>
  <div id="seriesWatermark"></div>
  <div class="hud-br" id="hudFrame">FRAME 000001</div>
  <div id="subWrap"><span id="subLine"></span><span id="sealStamp" class="seal-stamp">印</span></div>
</div>

<script>
window.__CINELOOM_CONFIG = {config_json};
</script>
{script_tags}
</body>
</html>"""
