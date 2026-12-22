"""CineLoom 剧本静态校验器（供 CLI --validate 与 Agent Skill 自主纠错闭环使用）。

自动检查：
1. 剧本结构、总字数与预计成片时长（黄金区间 45~58s，超 60s 告警）；
2. 全部剪影资产路径（assets[].src / cover.hero_asset / cover.bg_asset）是否真实存在；
3. milestones / cues / sequence_extinguish 中的 on_keyword 是否能在对应分幕台词里精准命中；
4. 营销号套话与观众点单式结尾检测。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List

from ..audio.aligner import clean_for_count, strip_markers
from ..config import CLASSIC_SCENE_IDS, SKY_PRESETS_META, SUBTITLE_STYLE_OPTIONS, TRANSITION_OPTIONS
from .stage_builder import resolve_asset_path
from .svg_audit import audit_svg_file
from .timeline import _collect_flat_lines

BANNED_PHRASES = [
    "打工人",
    "80%的人",
    "建议收藏",
    "治好内耗",
    "颠覆认知",
    "下一期你想听",
    "评论区告诉我你想看",
]

VALID_SKY_PRESETS = {it["id"] for it in SKY_PRESETS_META}
VALID_TRANSITIONS = {it["id"] for it in TRANSITION_OPTIONS}
VALID_SUBTITLE_STYLES = {it["id"] for it in SUBTITLE_STYLE_OPTIONS}
VALID_CUE_ACTIONS = {"lightning_flash", "rain_surge", "star_burst", "camera_shake", "glow_pulse"}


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


def validate_project(project: Dict[str, Any]) -> ValidationReport:
    errors: List[str] = []
    warnings: List[str] = []
    missing_assets: List[str] = []

    if not isinstance(project, dict):
        return ValidationReport(ok=False, char_count=0, est_duration_sec=0.0, scene_count=0, errors=["剧本根节点必须是 JSON 对象"])

    scenes = project.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        return ValidationReport(ok=False, char_count=0, est_duration_sec=0.0, scene_count=0, errors=["缺少非空的 scenes 数组"])

    flat_lines, _ = _collect_flat_lines(scenes)
    if not flat_lines:
        errors.append("所有分幕的 lines 均为空，无法配音与对轨")

    total_chars = sum(len(clean_for_count(ln)) for _, ln in flat_lines)
    # 按 +14% 中文自然解说实测语速（约 4.8 字/秒）估算
    est_dur = (total_chars / 4.8 + len(flat_lines) * 0.22 + 1.15) if flat_lines else 0.0

    if est_dur > 60.0:
        warnings.append(f"预计总时长 {est_dur:.1f}s（{total_chars} 字），超过 60s 上限，建议精简至 170~205 字")
    elif total_chars < 90:
        warnings.append(f"全片字数偏短（{total_chars} 字，约 {est_dur:.1f}s），叙事节奏可能过急")

    # 检查封面资产引用
    cover = project.get("cover") or {}
    for cov_key in ("hero_asset", "bg_asset"):
        src = str(cover.get(cov_key, "")).strip()
        if src and not src.startswith(("data:", "http://", "https://")) and resolve_asset_path(src) is None:
            missing_assets.append(src)
            errors.append(f"封面 {cov_key} 指向的剪影不存在: {src}")

    # 逐幕校验
    for idx, sc in enumerate(scenes):
        tag = f"第 {idx + 1} 幕 ({sc.get('chapter', '未命名')})"
        lines = sc.get("lines") or []
        if not lines:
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
        sid = str(sc.get("scene_id", ""))
        if not comp and sid not in CLASSIC_SCENE_IDS:
            errors.append(f"{tag} 未提供 composition，且 scene_id='{sid}' 不是内置经典场景（可选: {', '.join(CLASSIC_SCENE_IDS)}）")

        if isinstance(comp, dict):
            sky_preset = (comp.get("sky") or {}).get("preset")
            if sky_preset and sky_preset not in VALID_SKY_PRESETS:
                warnings.append(f"{tag} 未知天光预设 sky.preset='{sky_preset}'，将回退到 moonlit_night")

            # 检查资产是否存在 & 对本地 SVG 进行安全与质量体检
            for a_idx, asset in enumerate(comp.get("assets") or []):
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
                if kw and kw not in plain_scene_text and clean_for_count(kw) not in clean_scene_text:
                    warnings.append(f"{tag} cues[{c_idx}] on_keyword=「{kw}」未在本幕台词中命中，将回退至默认进度")

        # 检查 milestones 关键词命中
        for m_idx, m in enumerate((sc.get("params") or {}).get("milestones") or []):
            kw = str(m.get("on_keyword", "")).strip()
            if kw and kw not in plain_scene_text and clean_for_count(kw) not in clean_scene_text:
                warnings.append(f"{tag} milestones[{m_idx}] on_keyword=「{kw}」未在本幕台词中命中")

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
