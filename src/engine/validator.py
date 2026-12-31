"""CineLoom 剧本静态校验器（供 CLI --validate 与 Agent Skill 自主纠错闭环使用）。

自动检查：
1. 剧本结构、总字数与预计成片时长（黄金区间 45~58s，超 60s 告警）；
2. 全部剪影资产路径（assets[].src / cover.hero_asset / cover.bg_asset）是否真实存在；
3. milestones / cues / sequence_extinguish 中的 on_keyword 是否能在对应分幕台词里精准命中；
4. 营销号套话与观众点单式结尾检测。
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List

from ..audio.aligner import clean_for_count, strip_markers
from ..config import CLASSIC_SCENE_IDS, SKY_PRESETS_META, SUBTITLE_STYLE_OPTIONS, TRANSITION_OPTIONS
from .stage_builder import ROOM_IMAGE_FIELDS, resolve_asset_path
from .svg_audit import audit_svg_file
from .timeline import _collect_flat_lines, scene_durations

BANNED_PHRASES = [
    "打工人",
    "80%的人",
    "建议收藏",
    "治好内耗",
    "颠覆认知",
    "下一期你想听",
    "评论区告诉我你想看",
]

DEDICATED_STAGES = ("temperature_stage", "temperature_v3_stage", "spatial_board", "atlas_stage", "space_stage", "dialogue_stage", "chat_stage", "prism_stage", "agi_stage", "debate_stage", "hallucination_stage", "arena_stage", "room_stage",
                    "micro_stage", "shatter_stage", "cyber_stage")


def visible_text(value, path=""):
    """Yield nested display strings with field paths, excluding asset and styling metadata."""
    if isinstance(value, str):
        yield path, strip_markers(value).strip()
    elif isinstance(value, list):
        for i, child in enumerate(value):
            yield from visible_text(child, f"{path}[{i}]")
    elif isinstance(value, dict):
        for key, child in value.items():
            if key in {"src", "layout", "tone", "style", "accent", "color", "id", "num",
                       "font", "pose", "url", "path"} or key.endswith(("_src", "_color")):
                continue
            yield from visible_text(child, f"{path}.{key}")


VALID_SKY_PRESETS = {it["id"] for it in SKY_PRESETS_META}
VALID_SHATTER_LAYOUTS = {
    "verdict_hook", "clipping_slash", "duel_shatter",
    "wall_collapse", "human_spark", "verdict_outro",
}
VALID_ARENA_LAYOUTS = {"arena_hook", "hero_card", "quick_matrix", "arena_outro"}
VALID_AGI_LAYOUTS = {"ladder_hook", "level_card", "takeoff_split", "agi_horizon", "agi_outro"}
VALID_CHAT_LAYOUTS = {"midnight_hook", "chat_exchange", "comparison_night", "context_reset",
                      "starry_reflection", "midnight_outro"}
VALID_PRISM_LAYOUTS = {"prism_hook", "sense_unlock", "fusion_orbit", "prism_outro"}
VALID_DEBATE_LAYOUTS = {"debate_hook", "speaker_drop", "clash_split", "verdict_board", "debate_outro"}
VALID_ROOM_LAYOUTS = {
    "room_hook", "slot_exchange", "symbol_stream", "rulebook_wall",
    "focus_card", "mirror_paradox", "quiet_question", "room_outro",
}
VALID_LAB_LAYOUTS = {
    "polygraph_hook", "confidence_gauge", "fake_evidence", "next_token_trap", "compare_strip",
    "memory_blur", "antidote_shield", "lab_outro",
}
VALID_MICRO_LAYOUTS = {
    "enter_hook", "token_shatter", "embedding_galaxy",
    "attention_web", "softmax_slot", "storm_finale",
}
VALID_CYBER_LAYOUTS = {
    "monolith_title", "crt_terminal", "cryo_winter", "neural_burst",
    "pose_snap", "chronicle_runway", "panoramic_gallery",
}
VALID_TRANSITIONS = {it["id"] for it in TRANSITION_OPTIONS}
VALID_SUBTITLE_STYLES = {it["id"] for it in SUBTITLE_STYLE_OPTIONS}
VALID_CUE_ACTIONS = {"lightning_flash", "rain_surge", "star_burst", "camera_shake", "glow_pulse"}
VALID_OVERLAY_TYPES = {"big_stat", "callout", "scroll_card"}
VALID_ACTOR_CHARACTERS = {"claude", "gpt", "gemini", "deepseek", "scholar"}
VALID_ACTOR_POSES = {
    "stand_lantern", "hold_book", "climb_pick", "hero_apple", "present",
    "write_desk", "podium_speech", "bust_portrait",
}


@dataclass
class ValidationReport:
    ok: bool
    char_count: int
    est_duration_sec: float
    scene_count: int
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    missing_assets: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ok": self.ok,
            "char_count": self.char_count,
            "est_duration_sec": round(self.est_duration_sec, 1),
            "scene_count": self.scene_count,
            "errors": self.errors,
            "warnings": self.warnings,
            "missing_assets": self.missing_assets,
        }


def _check_puppet(rig):
    """Check art-space geometry before passing it to Path2D and canvas."""
    def vector(v, n):
        return isinstance(v, list) and len(v) == n and all(
            isinstance(x, (int, float)) and math.isfinite(x) for x in v
        )

    if not isinstance(rig, dict) or rig.get("action") not in ("offer", "pick", "victory", "reach", "present", "read"):
        return "缺少有效的动作名称"
    if not vector([rig.get("width")], 1) or rig["width"] <= 0:
        return "参考宽度无效"
    if not isinstance(rig.get("layers"), list) or not rig["layers"]:
        return "未提供图层"
    names = set()
    for part in rig["layers"]:
        if not isinstance(part, dict) or not isinstance(part.get("id"), str) or part["id"] in names:
            return "缺少图层名或图层名重复"
        names.add(part["id"])
        box = part.get("box")
        if not vector(box, 4) or min(box[2:]) <= 0 or max(box[2:]) > 4 * rig["width"]:
            return "图层裁剪范围无效"
        if not vector(part.get("pivot"), 2) or not isinstance(part.get("path"), str) or not part["path"]:
            return "图层缺少关节或轮廓"
    if not isinstance(rig.get("front"), list) or not isinstance(rig.get("back", []), list):
        return "图层绘制顺序无效"
    refs = rig["front"] + rig.get("back", []) + [l["parent"] for l in rig["layers"] if "parent" in l]
    if any(not isinstance(name, str) or name not in names for name in refs):
        return "引用了不存在的图层"
    if "prop" in rig and ("hand" not in names or not vector(rig["prop"], 2)):
        return "道具需要手部图层和二维锚点"
    w = rig.get("wings")
    if w is not None and (not isinstance(w, dict) or not vector(w.get("left"), 2)
                          or not vector(w.get("right"), 2) or not vector([w.get("span"), w.get("rate")], 2)):
        return "翼根、翼展或速度无效"
    return None


_EASE_NAMES = {
    "linear", "ease_in", "ease_out", "ease_in_out", "ease_out_back",
    "ae_snap", "ae_charge", "ae_glide", "ae_cue_out", "ae_drop_in",
}


def valid_ease(value):
    if not isinstance(value, str):
        return False
    if value in _EASE_NAMES:
        return True
    pair = re.fullmatch(r"([0-9]+(?:\.[0-9]+)?)\s*/\s*([0-9]+(?:\.[0-9]+)?)", value.strip())
    if pair:
        return all(float(x) <= 100 for x in pair.groups())
    css = re.fullmatch(r"cubic-bezier\(([^()]+)\)", value.strip())
    if not css:
        return False
    parts = [x.strip() for x in css[1].split(",")]
    if len(parts) != 4 or not all(re.fullmatch(r"[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?", x)
                                  for x in parts):
        return False
    a, b, c, d = map(float, parts)
    return 0 <= a <= 1 and 0 <= c <= 1 and math.isfinite(b) and math.isfinite(d)


def _luminance(color):
    if not isinstance(color, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
        return None
    def component(i):
        v = int(color[i:i+2], 16) / 255
        return v / 12.92 if v <= .04045 else ((v+.055)/1.055)**2.4
    return sum(component(i)*weight for i, weight in zip((1, 3, 5), (.2126, .7152, .0722)))


def _motion_checks(project, warnings, errors):
    reasons = set()
    angle = project.get("shutter_angle")
    if angle is not None and (type(angle) not in (float, int) or not 0 <= angle <= 360):
        errors.append("shutter_angle 必须在 0–360 之间")
    samples = project.get("shutter_samples", 5)
    if type(samples) is not int or not 3 <= samples <= 8:
        errors.append("shutter_samples 必须是 3–8 的整数")

    def walk(obj, path):
        if isinstance(obj, list):
            for i, item in enumerate(obj):
                walk(item, f"{path}[{i}]")
        elif isinstance(obj, dict):
            for key, value in obj.items():
                if key == "ease" or key.endswith("_ease"):
                    if not valid_ease(value):
                        warnings.append(f"{path}.{key} 缓动无效，使用预设名、0–100 双数字或 cubic-bezier(...)")
                    elif value == "ae_snap" or re.fullmatch(r"100(?:\.0+)?\s*/\s*100(?:\.0+)?", value.strip()):
                        reasons.add("100/100")
                if key in ("spatial_board", "atlas_stage") and isinstance(value, dict):
                    reasons.add(key)
                    if key == "spatial_board":
                        _board_contrast(value, path, warnings)
                if key in ("transition", "default_transition") and value in (
                    "whip_pan_left", "whip_pan_right", "whip_pan", "zoom_match", "slide_match_up"
                ):
                    if angle == 0:  # Omitted angle enables the automatic 180° cut.
                        reasons.add("whip_pan" if value.startswith("whip_pan") else value)
                walk(value, f"{path}.{key}")

    walk(project, "project")
    if reasons and angle in (None, 0):
        warnings.append(f"{'、'.join(sorted(reasons))} 使用 0° 快门，建议开启 180° 动态模糊（--shutter-angle 180）")


def _board_contrast(board, path, warnings):
    dark = board.get("theme") == "slate_lab"
    colors = board.get("colors", {})
    if not isinstance(colors, dict):
        warnings.append(f"{path}.spatial_board.colors 应为颜色对象")
        return
    paper, ink, accent, warn = (("#EDF2F7", "#182436", "#3567B4", "#BB4956") if dark else
                                ("#F6F5F1", "#181A1F", "#1F8A70", "#D94E3B"))
    background = _luminance(colors.get("paper", paper))
    for role, default, threshold in (("ink", ink, 4.5), ("accent", accent, 3), ("warn", warn, 3)):
        level = _luminance(colors.get(role, default))
        if level is None or background is None:
            warnings.append(f"{path}.spatial_board 颜色应为 #RRGGBB，无法核验 70/20/10 对比度")
            break
        ratio = (max(level, background)+.05)/(min(level, background)+.05)
        if ratio < threshold:
            warnings.append(f"{path}.spatial_board 70/20/10 配色中 {role} 与纸面对比度 {ratio:.2f}:1，建议至少 {threshold}:1")


def _comic_member(entry):
    return (isinstance(entry, dict) and isinstance(entry.get("src"), str) and entry["src"].strip()
            and type(entry.get("slot")) is int and 0 <= entry["slot"] <= 2
            and entry.get("pose") in ("calm", "reaction"))


def validate_project(project: Dict[str, Any]) -> ValidationReport:
    errors: List[str] = []
    warnings: List[str] = []
    missing_assets: List[str] = []

    if not isinstance(project, dict):
        return ValidationReport(ok=False, char_count=0, est_duration_sec=0.0, scene_count=0, errors=["剧本根节点必须是 JSON 对象"])

    cover = project.get("cover")
    if isinstance(cover, dict) and cover.get("theme") == "impact_atlas":
        from .growth import impact_color
        if len(re.sub(r"\s+", "", str(cover.get("title") or project.get("title", "")))) > 16:
            warnings.append("impact_atlas 封面标题超过 16 字，建议缩为两行短句")
        if 1.05 / (.05 + _luminance(impact_color(cover))) < 4.5:
            warnings.append("impact_atlas 高亮底色与白字对比度不足 4.5，建议使用 #DC2626")

    scenes = project.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        return ValidationReport(ok=False, char_count=0, est_duration_sec=0.0, scene_count=0, errors=["缺少非空的 scenes 数组"])

    audio_mode = str(project.get("audio_mode", "")).strip().lower()
    try:
        bpm = float(project.get("bpm") or 0.0)
    except (ValueError, TypeError):
        errors.append("BPM 必须为数值")
        bpm = 0.0
    beat_period = (60.0 / bpm) if bpm > 0 else 0.0
    is_no_voice = audio_mode in ("bgm_only", "beat_sync", "silent", "no_voice", "dialogue")
    has_explicit_durs = all(
        (float(sc.get("duration_sec") or 0) > 0 or (sc.get("beats") is not None and (beat_period > 0 or project.get("beat_times"))))
        for sc in scenes
        if isinstance(sc, dict)
    )

    from ..audio.tts import TONES
    acts = project.get("narration_acts") or []
    if not isinstance(acts, list) or any(not isinstance(row, dict) or
            row.get("tone", "") not in ("", *TONES) for row in acts + scenes):
        errors.append("配音 tone 需要 hook、reveal 或 debate，narration_acts 应为对象数组")
    flat_lines, _ = _collect_flat_lines(scenes)
    if not flat_lines and not (is_no_voice or has_explicit_durs):
        errors.append("所有分幕的 lines 均为空，无法配音与对轨（若制作无口播视觉短片，请设置 audio_mode='bgm_only'/'beat_sync' 或为每幕提供 duration_sec/beats）")

    total_chars = sum(len(clean_for_count(ln)) for _, ln in flat_lines)
    durations = []
    if is_no_voice or (not flat_lines and has_explicit_durs):
        est_dur = 0.0
        try:
            durations = scene_durations([sc for sc in scenes if isinstance(sc, dict)], bpm, project.get("beat_times"))
            est_dur = sum(durations)
        except (ValueError, TypeError) as exc:
            errors.append(f"节拍配置无效（{exc}）")
    else:
        # 按 +14% 中文自然解说实测语速（约 4.8 字/秒）估算
        est_dur = (total_chars / 4.8 + len(flat_lines) * 0.22 + 1.15) if flat_lines else 0.0

    is_long_form = str(project.get("format", "")).strip().lower() in ("long_form", "long", "documentary")
    if not is_no_voice and flat_lines and not is_long_form:
        if est_dur > 60.0:
            warnings.append(f"预计总时长 {est_dur:.1f}s（{total_chars} 字），超过 60s 上限，建议精简至 170~205 字")
        elif total_chars < 90:
            warnings.append(f"全片字数偏短（{total_chars} 字，约 {est_dur:.1f}s），叙事节奏可能过急")

    def check_image_asset(value: Any, field: str) -> None:
        src = str(value or "").strip()
        if src and not src.startswith(("data:", "http://", "https://")) and resolve_asset_path(src) is None:
            missing_assets.append(src)
            errors.append(f"{field} 文件不存在: {src}")

    if any(isinstance(s, dict) and isinstance(s.get("composition"), dict)
           and "spatial_board" in s["composition"] for s in scenes):
        from .timeline import build_preview_timeline
        try:
            _, compiled, _ = build_preview_timeline(project)
            for sc in compiled:
                for node in ((sc.composition or {}).get("spatial_board") or {}).get("nodes", []):
                    check_image_asset(node.get("src"), "spatial_board")
        except (TypeError, KeyError, ValueError, AttributeError) as exc:
            errors.append(f"spatial_board 配置无效 {exc}")

    if any(isinstance(s, dict) and isinstance(s.get("composition"), dict)
           and "atlas_stage" in s["composition"] for s in scenes):
        from .timeline import build_preview_timeline
        try:
            _, compiled, _ = build_preview_timeline(project)
            if compiled:
                first = (compiled[0].composition or {}).get("atlas_stage") or {}
                opener = next((n for n in first.get("nodes", [])
                               if n.get("full_bleed") and n.get("kind") == "prompt_showcase"), None)
                if opener and len(first["nodes"]) == 1:
                    length = compiled[0].end_sec - compiled[0].start_sec
                    if length > 5:
                        warnings.append("首幕纯开场超过 5 秒，建议使用 hook_slam 或 fast_hook 并压缩口播至 4 秒内")
                    elif opener.get("fast_hook") and not 2.5 <= length <= 4:
                        warnings.append("快开场建议控制在 2.5–4 秒，请调整口播长度或定时字幕")
            for sc in compiled:
                for member in (((sc.composition or {}).get("atlas_stage") or {}).get("take") or {}).get("cast", []):
                    check_image_asset(member.get("src"), "atlas_stage.take")
                for panel in ((sc.composition or {}).get("atlas_stage") or {}).get("panels", []):
                    check_image_asset(panel.get("src"), "atlas_stage.panels")
                for node in ((sc.composition or {}).get("atlas_stage") or {}).get("nodes", []):
                    for key in ("src", "thumb"):
                        check_image_asset(node.get(key), f"atlas_stage.{key}")
                    for g_src in node.get("gallery") or []:
                        if isinstance(g_src, str):
                            check_image_asset(g_src, "atlas_stage.gallery")
        except (TypeError, KeyError, ValueError, AttributeError) as exc:
            errors.append(f"atlas_stage 配置无效 {exc}")

    def check_image_list(images: Any, field: str) -> None:
        if not isinstance(images, list):
            errors.append(f"{field} 必须是数组")
            return
        for index, image in enumerate(images):
            if isinstance(image, dict):
                check_image_asset(image.get("src"), f"{field}[{index}].src")

    def scan_copy(value, field):
        for path, text in visible_text(value, field):
            for phrase in BANNED_PHRASES:
                if phrase in text:
                    warnings.append(f"{path} 包含禁用话术: 「{phrase}」")

    # 检查封面资产引用
    cover = project.get("cover") or {}
    for key in ("title", "subtitle", "sub", "badge", "eyebrow"):
        scan_copy(cover.get(key), f"cover.{key}")
    if cover.get("theme") == "shatter_poster":
        check_image_list(cover.get("cast", []), "cover.cast")
        if not cover.get("cast"):
            for i, item in enumerate(cover.get("assets") or []):
                check_image_asset(item.get("src") if isinstance(item, dict) else item, f"cover.assets[{i}]")
    if cover.get("theme") in ("micro_poster", "hallucination_poster", "arena_poster", "agi_poster", "debate_poster", "midnight_poster", "prism_poster", "dialogue_poster", "comic_poster", "spatial_poster", "impact_atlas"):
        check_image_list(cover.get("cast", []), "cover.cast")
    if cover.get("theme") == "comic_poster":
        members = cover.get("cast")
        if not isinstance(members, list) or not members or not _comic_member(members[0]):
            errors.append("cover.cast 需要漫画图集、slot 和 pose")
    if cover.get("theme") == "chinese_room_poster":
        check_image_list(cover.get("cast", []), "cover.cast")
        for key in ROOM_IMAGE_FIELDS:
            check_image_asset(cover.get(key), f"cover.{key}")
    if cover.get("theme") == "cyber_poster":
        check_image_list(cover.get("panels", []), "cover.panels")
    hero = str(cover.get("hero_asset") or "").strip()
    if cover.get("theme") == "print_stage" and (not hero or hero.startswith(("data:", "http://", "https://"))):
        errors.append("星夜封面需要本地 cover.hero_asset")
    for cov_key in ("hero_asset", "bg_asset"):
        src = str(cover.get(cov_key, "")).strip()
        if src and not src.startswith(("data:", "http://", "https://")) and resolve_asset_path(src) is None:
            missing_assets.append(src)
            errors.append(f"封面 {cov_key} 指向的剪影不存在: {src}")

    from .space import validate_space
    if "space" in project:
        errors.extend(validate_space(project["space"]))
    # 逐幕校验
    for idx, sc in enumerate(scenes):
        tag = f"第 {idx + 1} 幕 ({sc.get('chapter', '未命名')})"
        lines = sc.get("lines") or []
        if not lines and not is_no_voice and not float(sc.get("duration_sec") or 0):
            warnings.append(f"{tag} 没有台词 lines")

        plain_scene_text = " ".join(strip_markers(str(x.get("text", x) if isinstance(x, dict) else x)) for x in lines)
        clean_scene_text = clean_for_count(plain_scene_text)

        for phrase in BANNED_PHRASES:
            if phrase in plain_scene_text:
                warnings.append(f"{tag} 台词包含建议避免的营销/点单套话: 「{phrase}」")

        # 校验 outro cta
        outro = (sc.get("params") or {}).get("outro") or {}
        cta = str(outro.get("cta", ""))
        for phrase in BANNED_PHRASES:
            if phrase in cta:
                warnings.append(f"{tag} 结尾 CTA 包含禁用话术: 「{phrase}」")

        comp = sc.get("composition") or (sc.get("params") or {}).get("composition")
        if isinstance(comp, dict) and "space_stage" in comp:
            spatial = comp["space_stage"]
            if not project.get("space") or not isinstance(spatial, dict) or not all(
                isinstance(spatial.get(k), str) and spatial[k].strip() for k in ("title", "line")
            ):
                errors.append(f"{tag} space_stage 需要全局 space 和 title、line")
            elif audio_mode == "dialogue":
                total_chars += len(clean_for_count(spatial["line"]))
        sid = str(sc.get("scene_id", ""))
        layouts = [sid]
        if isinstance(comp, dict):
            for key in DEDICATED_STAGES:
                stage = comp.get(key)
                if isinstance(stage, dict):
                    scan_copy(stage, f"{tag} {key}")
                    layouts.append(str(stage.get("layout", "")))
        gradual = any(x in ("quiet_question", "outro") or x.endswith("_outro") for x in layouts)
        if idx < len(durations) and durations[idx] > 6.5 and not gradual and not is_long_form and audio_mode != "dialogue":
            warnings.append(f"{tag} 无口播单幕长达 {durations[idx]:.2f}s（超过 6.5s），节奏可能停滞，建议拆幕或缩短拍数")
        if not comp and sid not in CLASSIC_SCENE_IDS:
            errors.append(f"{tag} 未提供 composition，且 scene_id='{sid}' 不是内置经典场景（可选: {', '.join(CLASSIC_SCENE_IDS)}）")

        if isinstance(comp, dict):
            if "shatter_stage" in comp:
                stage = comp["shatter_stage"]
                if not isinstance(stage, dict) or str(stage.get("layout")) not in VALID_SHATTER_LAYOUTS:
                    errors.append(f"{tag} shatter_stage.layout 无效")
                if isinstance(stage, dict):
                    for key in ("src", "guide_src"):
                        check_image_asset(stage.get(key), f"{tag} shatter_stage.{key}")
                    if isinstance(stage.get("character"), dict):
                        check_image_asset(stage["character"].get("src"), f"{tag} shatter_stage.character.src")
                    check_image_list(stage.get("cast", []), f"{tag} shatter_stage.cast")
            for field, layouts in (("dialogue_stage", {"portrait", "duet", "experiment", "chart", "timeline", "comic"}),
                                   ("temperature_stage", {"fork", "window", "guess", "odds", "machine", "dial",
                                                          "cool", "hot", "append", "stories", "mistake", "end"}),
                                   ("temperature_v3_stage", {"fork", "window", "guess", "odds", "machine", "dial",
                                                             "cool", "hot", "append", "stories", "mistake", "end"}),
                                   ("micro_stage", VALID_MICRO_LAYOUTS),
                                   ("arena_stage", VALID_ARENA_LAYOUTS),
                                   ("room_stage", VALID_ROOM_LAYOUTS),
                                   ("agi_stage", VALID_AGI_LAYOUTS),
                                   ("debate_stage", VALID_DEBATE_LAYOUTS),
                                   ("chat_stage", VALID_CHAT_LAYOUTS),
                                   ("prism_stage", VALID_PRISM_LAYOUTS),
                                   ("hallucination_stage", VALID_LAB_LAYOUTS)):
                if field not in comp:
                    continue
                stage = comp[field]
                if not isinstance(stage, dict) or str(stage.get("layout")) not in layouts:
                    errors.append(f"{tag} {field}.layout 无效")
                if isinstance(stage, dict):
                    fields = ROOM_IMAGE_FIELDS if field == "room_stage" else ("guide_src", "src")
                    for key in fields:
                        check_image_asset(stage.get(key), f"{tag} {field}.{key}")
                    check_image_list(stage.get("cast", []), f"{tag} {field}.cast")
                    if field in ("temperature_stage", "temperature_v3_stage"):
                        captions = stage.get("captions")
                        if not isinstance(captions, list) or not 1 <= len(captions) <= 2 or not all(
                            isinstance(line, str) and line.strip() for line in captions
                        ):
                            errors.append(f"{tag} {field}.captions 需要一至两句旁白")
                        elif audio_mode == "dialogue":
                            total_chars += sum(len(clean_for_count(line)) for line in captions)
                        beat = stage.get("beat")
                        if not isinstance(beat, (int, float)) or idx >= len(durations) or not 0 <= beat < durations[idx]:
                            errors.append(f"{tag} {field}.beat 应在本幕内")
                    if field == "dialogue_stage":
                        cast = stage.get("cast")
                        count = 2 if stage.get("layout") == "duet" else 1
                        if stage.get("layout") == "comic":
                            if isinstance(cast, list) and 1 <= len(cast) <= 3:
                                count = len(cast)
                                for entry in cast:
                                    if not _comic_member(entry):
                                        errors.append(f"{tag} dialogue_stage.cast 需要有效的 slot 和 pose")
                            if isinstance(stage.get("line"), str) and stage["line"].count("\n") > 1:
                                errors.append(f"{tag} dialogue_stage.line 漫画气泡最多两行")
                            if stage.get("bubble") not in ("round", "burst", "thought"):
                                errors.append(f"{tag} dialogue_stage.bubble 类型无效")
                            if not isinstance(stage.get("sfx", ""), str):
                                errors.append(f"{tag} dialogue_stage.sfx 需要文字")
                            recap = stage.get("recap", 0)
                            if type(recap) not in (int,float) or not 0 <= recap < float(sc.get("duration_sec") or 0):
                                errors.append(f"{tag} dialogue_stage.recap 应短于镜头时长")
                            elif recap and (idx < 3 or any(
                                (prev.get("composition") or {}).get("dialogue_stage", {}).get("layout") != "comic"
                                for prev in scenes[idx-3:idx]
                            )):
                                errors.append(f"{tag} dialogue_stage.recap 需要连续四格")
                        if not isinstance(cast, list) or len(cast) != count or not all(
                            isinstance(m, dict) and isinstance(m.get("src"), str) and m["src"].strip() for m in cast
                        ):
                            errors.append(f"{tag} dialogue_stage.cast 需要 {count} 张角色图")
                        idx_speaker = stage.get("speaker", 0)
                        if type(idx_speaker) is not int or not 0 <= idx_speaker < count:
                            errors.append(f"{tag} dialogue_stage.speaker 序号无效")
                        if audio_mode == "dialogue" and isinstance(stage.get("line"), str):
                            total_chars += len(clean_for_count(stage["line"]))
                        if not isinstance(stage.get("line"), str) or not stage["line"].strip():
                            errors.append(f"{tag} dialogue_stage.line 缺少台词")
                        levels = stage.get("levels", [])
                        if not isinstance(levels, list) or not all(
                            type(v) in (int, float) and 0 <= v <= 100 for v in levels
                        ):
                            errors.append(f"{tag} dialogue_stage.levels 需要 0 至 100 的音量数组")
                        cues = stage.get("cues", [])
                        if not isinstance(cues, list) or not all(
                            isinstance(c, dict) and type(c.get("at")) in (int, float)
                            and 0 <= c["at"] <= 1 and (not i or cues[i-1]["at"] <= c["at"])
                            for i, c in enumerate(cues)
                        ):
                            errors.append(f"{tag} dialogue_stage.cues 需要按 at 从 0 至 1 排序")
                        if stage.get("layout") in ("experiment", "chart", "timeline"):
                            values = stage.get("values")
                            if not isinstance(values, list) or not 2 <= len(values) <= 5 or not all(
                                type(v) in (int, float) and math.isfinite(v) and v >= 0 for v in values
                            ):
                                errors.append(f"{tag} dialogue_stage.values 需要 2 至 5 个非负数")
                            elif stage["layout"] == "experiment" and (
                                len(values) != 2 or values[0] <= 0 or values[1] > values[0]
                            ):
                                errors.append(f"{tag} dialogue_stage.values 需要正的起始值和不超过它的剩余值")
                    if field == "prism_stage" and stage.get("layout") == "sense_unlock":
                        if str(stage.get("sense")) not in {"1", "2", "3", "4"}:
                            errors.append(f"{tag} prism_stage.sense 必须为 1 到 4")
                    if field == "chat_stage" and stage.get("layout") in {"chat_exchange", "context_reset"}:
                        messages = stage.get("lines")
                        if not (isinstance(messages, list) and 1 <= len(messages) <= 3
                                and all(isinstance(m, str) and m.strip() for m in messages)):
                            errors.append(f"{tag} chat_stage.lines 需要一至三条短消息")
                    if field == "arena_stage":
                        check_image_list(stage.get("rows", []), f"{tag} {field}.rows")
            if "cyber_stage" in comp:
                cyber = comp["cyber_stage"]
                if not isinstance(cyber, dict) or str(cyber.get("layout")) not in VALID_CYBER_LAYOUTS:
                    errors.append(f"{tag} cyber_stage.layout 无效")
                if isinstance(cyber, dict):
                    for key in ("think_src", "point_src", "src"):
                        check_image_asset(cyber.get(key), f"{tag} cyber_stage.{key}")
                    for key in ("panels", "items", "cast"):
                        check_image_list(cyber.get(key, []), f"{tag} cyber_stage.{key}")
            if "print_stage" in comp:
                layouts = {"title": 1, "orchard": 1, "macro": 1, "victory": 1, "split": 2}
                layout_cfg = comp["print_stage"]
                layout = str(layout_cfg.get("layout", "")) if isinstance(layout_cfg, dict) else ""
                if layout not in layouts:
                    errors.append(f"{tag} print_stage.layout 无效")
                elif len(comp.get("assets") or []) < layouts[layout]:
                    errors.append(f"{tag} {layout} 需要 {layouts[layout]} 张角色图")
            sky_preset = (comp.get("sky") or {}).get("preset")
            if sky_preset and sky_preset not in VALID_SKY_PRESETS:
                warnings.append(f"{tag} 未知天光预设 sky.preset='{sky_preset}'，将回退到 moonlit_night")

            # 检查资产是否存在 & 对本地 SVG 进行安全与质量体检
            for a_idx, asset in enumerate(comp.get("assets") or []):
                if "puppet" in asset:
                    issue = _check_puppet(asset["puppet"])
                    if issue:
                        errors.append(f"{tag} assets[{a_idx}].puppet {issue}")
                src = str(asset.get("src", "")).strip()
                if not src:
                    errors.append(f"{tag} assets[{a_idx}] 缺少 src")
                elif not src.startswith(("data:", "http://", "https://")):
                    resolved = resolve_asset_path(src)
                    if resolved is None:
                        missing_assets.append(src)
                        errors.append(f"{tag} 引用的剪影文件不存在: {src}")
                    elif resolved.suffix.lower() == ".svg":
                        audit = audit_svg_file(resolved)
                        if not audit.ok:
                            errors.append(f"{tag} SVG 体检未通过 ({src}): {'; '.join(audit.errors)}")

                seq = asset.get("sequence_extinguish")
                if isinstance(seq, dict) and seq.get("on_keyword"):
                    kw = str(seq["on_keyword"])
                    if kw not in plain_scene_text and clean_for_count(kw) not in clean_scene_text:
                        warnings.append(f"{tag} sequence_extinguish.on_keyword=「{kw}」未在当前幕台词中命中")

            # 校验转场与字幕样式枚举
            tr = str(sc.get("transition") or (sc.get("params") or {}).get("transition", "")).strip()
            if tr and tr not in VALID_TRANSITIONS:
                warnings.append(f"{tag} 未知转场类型 transition='{tr}'")
            sub_st = str(sc.get("subtitle_style") or (sc.get("params") or {}).get("subtitle_style", "")).strip()
            if sub_st and sub_st not in VALID_SUBTITLE_STYLES:
                warnings.append(f"{tag} 未知字幕样式 subtitle_style='{sub_st}'")

            # 检查关键词踩点 cues
            for c_idx, cue in enumerate(comp.get("cues") or []):
                act = str(cue.get("action", ""))
                if act and act not in VALID_CUE_ACTIONS:
                    warnings.append(f"{tag} cues[{c_idx}] 未知动作 action='{act}'")
                kw = str(cue.get("on_keyword", "")).strip()
                if kw and plain_scene_text and kw not in plain_scene_text and clean_for_count(kw) not in clean_scene_text:
                    warnings.append(f"{tag} cues[{c_idx}] on_keyword=「{kw}」未在本幕台词中命中，将回退至默认进度")

            # 检查 V6.5 高信息密度图解组件（overlays / stroke_paths / crowd_sim / compare）
            for o_idx, ov in enumerate(comp.get("overlays") or []):
                if not isinstance(ov, dict):
                    continue
                otp = str(ov.get("type", "callout"))
                if otp not in VALID_OVERLAY_TYPES:
                    warnings.append(f"{tag} overlays[{o_idx}] 未知类型 type='{otp}'")
                kw = str(ov.get("on_keyword", "")).strip()
                if kw and plain_scene_text and kw not in plain_scene_text and clean_for_count(kw) not in clean_scene_text:
                    warnings.append(f"{tag} overlays[{o_idx}] on_keyword=「{kw}」未在本幕台词中命中")

            for p_idx, sp in enumerate(comp.get("stroke_paths") or []):
                if not isinstance(sp, dict):
                    continue
                if len(sp.get("points") or []) < 2:
                    errors.append(f"{tag} stroke_paths[{p_idx}] 至少需要 2 个坐标点 points")
                kw = str(sp.get("on_keyword", "")).strip()
                if kw and plain_scene_text and kw not in plain_scene_text and clean_for_count(kw) not in clean_scene_text:
                    warnings.append(f"{tag} stroke_paths[{p_idx}] on_keyword=「{kw}」未在本幕台词中命中")

            crowd = comp.get("crowd_sim")
            if isinstance(crowd, dict):
                cnt = int(crowd.get("count", 50) or 50)
                if cnt < 4 or cnt > 160:
                    warnings.append(f"{tag} crowd_sim.count={cnt} 超出推荐范围 [4, 160]")
                for s_i, stg in enumerate(crowd.get("stages") or []):
                    kw = str((stg or {}).get("on_keyword", "")).strip()
                    if kw and plain_scene_text and kw not in plain_scene_text and clean_for_count(kw) not in clean_scene_text:
                        warnings.append(f"{tag} crowd_sim.stages[{s_i}] on_keyword=「{kw}」未在本幕台词中命中")

            # 检查 V7.0 / V7.1 演员 actors（使用 pack_dir 时允许任意自定义姿态如 front/side/back）
            for ac_idx, actor in enumerate(comp.get("actors") or []):
                if not isinstance(actor, dict):
                    continue
                ch = str(actor.get("character", "")).strip().lower()
                if ch and ch not in VALID_ACTOR_CHARACTERS and not actor.get("pack_dir"):
                    warnings.append(f"{tag} actors[{ac_idx}] 未知角色 character='{ch}'")
                ps = str(actor.get("pose", "")).strip().lower()
                if ps and ps not in VALID_ACTOR_POSES and not actor.get("pack_dir"):
                    warnings.append(f"{tag} actors[{ac_idx}] 未知姿态 pose='{ps}'")

            # 检查 V8.0 定制版画背景、羽毛笔贴图与肖像群像资产引用
            bg_img = comp.get("background_image")
            if isinstance(bg_img, dict) and bg_img.get("src"):
                bsrc = str(bg_img["src"]).strip()
                if not bsrc.startswith(("data:", "http://", "https://")) and resolve_asset_path(bsrc) is None:
                    missing_assets.append(bsrc)
                    errors.append(f"{tag} background_image.src 不存在: {bsrc}")

            qm = comp.get("quill_manuscript")
            if isinstance(qm, dict) and qm.get("quill_src"):
                qsrc = str(qm["quill_src"]).strip()
                if not qsrc.startswith(("data:", "http://", "https://")) and resolve_asset_path(qsrc) is None:
                    missing_assets.append(qsrc)
                    errors.append(f"{tag} quill_manuscript.quill_src 不存在: {qsrc}")

            pp = comp.get("portrait_parade")
            if isinstance(pp, dict) and isinstance(pp.get("items"), list):
                for pi, it in enumerate(pp["items"]):
                    if isinstance(it, dict) and it.get("src"):
                        psrc = str(it["src"]).strip()
                        if not psrc.startswith(("data:", "http://", "https://")) and resolve_asset_path(psrc) is None:
                            missing_assets.append(psrc)
                            errors.append(f"{tag} portrait_parade.items[{pi}].src 不存在: {psrc}")

            # 检查 V7.0 对角线刀锋分屏角色资产与公式手写触发词
            ds = comp.get("diagonal_split")
            if isinstance(ds, dict):
                for side in ("left", "right"):
                    sa = (ds.get(side) or {}).get("asset") if isinstance(ds.get(side), dict) else None
                    if isinstance(sa, dict) and sa.get("src"):
                        src = str(sa["src"]).strip()
                        if not src.startswith(("data:", "http://", "https://")):
                            resolved = resolve_asset_path(src)
                            if resolved is None:
                                missing_assets.append(src)
                                errors.append(f"{tag} diagonal_split.{side}.asset 不存在: {src}")
                            elif resolved.suffix.lower() == ".svg":
                                audit = audit_svg_file(resolved)
                                if not audit.ok:
                                    errors.append(f"{tag} diagonal_split.{side} SVG 体检未通过 ({src}): {'; '.join(audit.errors)}")

            fw_raw = comp.get("formula_write")
            fw_list = fw_raw if isinstance(fw_raw, list) else ([fw_raw] if isinstance(fw_raw, dict) else [])
            for f_idx, fw in enumerate(fw_list):
                if not isinstance(fw, dict):
                    continue
                kw = str(fw.get("on_keyword", "")).strip()
                if kw and plain_scene_text and kw not in plain_scene_text and clean_for_count(kw) not in clean_scene_text:
                    warnings.append(f"{tag} formula_write[{f_idx}] on_keyword=「{kw}」未在本幕台词中命中")

        # 检查 milestones 关键词命中
        for m_idx, m in enumerate((sc.get("params") or {}).get("milestones") or []):
            kw = str(m.get("on_keyword", "")).strip()
            if kw and kw not in plain_scene_text and clean_for_count(kw) not in clean_scene_text:
                warnings.append(f"{tag} milestones[{m_idx}] on_keyword=「{kw}」未在本幕台词中命中")

    _motion_checks(project, warnings, errors)
    missing_assets = list(dict.fromkeys(missing_assets))
    return ValidationReport(
        ok=len(errors) == 0,
        char_count=total_chars,
        est_duration_sec=est_dur,
        scene_count=len(scenes),
        errors=errors,
        warnings=warnings,
        missing_assets=missing_assets,
    )
