"""时间轴模型、关键词/台词精准事件踩点解析器与金句混响区间提取器。"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

from ..audio.aligner import (
    AlignedLineSpan,
    align_lines_proportional,
    align_lines_to_audio,
    clean_for_count,
    strip_markers,
)
from ..audio.tts import SynthesisResult, synthesize_continuous_voice


@dataclass
class TimedSubtitle:
    start_sec: float
    end_sec: float
    raw_text: str
    scene_index: int = 0
    line_index_in_scene: int = 0
    is_quote: bool = False
    word_spans: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class ResolvedCue:
    t: float
    action: str  # lightning_flash | rain_surge | star_burst | camera_shake | glow_pulse
    duration: float = 1.2
    intensity: float = 1.0
    sfx: str = ""
    scene_index: int = 0


@dataclass
class TimedScene:
    index: int
    scene_id: str
    chapter: str
    start_sec: float
    end_sec: float
    year: str = ""
    year_sub: str = ""
    mood: str = ""
    ambience: List[str] = field(default_factory=list)
    transition: str = ""
    subtitle_style: str = ""
    composition: Dict[str, Any] | None = None
    params: Dict[str, Any] = field(default_factory=dict)
    resolved_cues: List[ResolvedCue] = field(default_factory=list)


@dataclass
class TimelineBundle:
    voice_audio: Path | None
    total_dur: float
    timed_scenes: List[TimedScene]
    subtitles: List[TimedSubtitle]
    quote_ranges: List[Tuple[float, float]]
    provider_used: str
    align_method: str
    align_detail: str
    voice_note: str = ""


def _parse_line_entry(raw: Any) -> Tuple[str, bool]:
    """支持纯字符串（若以 > 开头标记为名言原句）或 {text, quote} 对象。"""
    if isinstance(raw, dict):
        txt = str(raw.get("text", "")).strip()
        is_q = bool(raw.get("quote", False))
        return txt, is_q
    txt = str(raw or "").strip()
    if txt.startswith(">"):
        return txt.lstrip(">").strip(), True
    return txt, False


def _collect_flat_lines(scenes_cfg: List[Dict[str, Any]]) -> Tuple[List[Tuple[int, str]], List[Tuple[int, int, bool]]]:
    flat_lines: List[Tuple[int, str]] = []
    meta: List[Tuple[int, int, bool]] = []
    for s_idx, sc in enumerate(scenes_cfg):
        scene_quote_lines = set(int(x) for x in (sc.get("quote_lines") or []))
        scene_is_quote = bool(sc.get("is_quote_climax", False))
        l_idx = 0
        for raw in sc.get("lines") or []:
            txt, inline_q = _parse_line_entry(raw)
            if txt:
                flat_lines.append((s_idx, txt))
                meta.append((s_idx, l_idx, inline_q or scene_is_quote or (l_idx in scene_quote_lines)))
                l_idx += 1
    return flat_lines, meta


def _resolve_trigger_time(
    spec: Dict[str, Any],
    scene_start: float,
    scene_end: float,
    scene_subs: Sequence[TimedSubtitle],
    default_at: float = 0.0,
) -> float:
    """
    将声明式触发条件解析为绝对时间戳（秒）：
    1. on_keyword: 在本幕字幕中查找包含该关键词的台词，并按字符相对偏移插值到毫秒级精确位置；
    2. on_line   : 绑定到本幕第 N 句台词起点（0-based）+ 可选 offset；
    3. at        : 兼容幕内相对进度 0.0~1.0。
    """
    span = max(0.1, scene_end - scene_start)
    offset = float(spec.get("offset", 0.0))

    kw = str(spec.get("on_keyword", "")).strip()
    if kw and scene_subs:
        kw_clean = clean_for_count(kw)
        for sub in scene_subs:
            plain = strip_markers(sub.raw_text)
            pos = plain.find(kw)
            if pos >= 0:
                prefix_chars = len(clean_for_count(plain[:pos]))
                total_chars = max(1, len(clean_for_count(plain)))
                frac = min(0.95, prefix_chars / total_chars)
                t_hit = sub.start_sec + (sub.end_sec - sub.start_sec) * frac + offset
                return max(scene_start, min(scene_end - 0.05, t_hit))
            if kw_clean:
                plain_clean = clean_for_count(plain)
                cpos = plain_clean.find(kw_clean)
                if cpos >= 0:
                    frac = min(0.95, cpos / max(1, len(plain_clean)))
                    t_hit = sub.start_sec + (sub.end_sec - sub.start_sec) * frac + offset
                    return max(scene_start, min(scene_end - 0.05, t_hit))

    if "on_line" in spec and spec["on_line"] is not None and scene_subs:
        l_idx = int(spec["on_line"])
        if 0 <= l_idx < len(scene_subs):
            t_hit = scene_subs[l_idx].start_sec + offset
            return max(scene_start, min(scene_end - 0.05, t_hit))

    frac = float(spec.get("at", default_at))
    return max(scene_start, min(scene_end - 0.05, scene_start + span * frac + offset))


def _resolve_scene_events(timed_scenes: List[TimedScene], subtitles: Sequence[TimedSubtitle]) -> None:
    """用对齐后的精确时间戳回填 milestones、sequence_extinguish 和 cues。"""
    for sc in timed_scenes:
        sc_subs = [sb for sb in subtitles if sb.scene_index == sc.index]
        span = max(0.1, sc.end_sec - sc.start_sec)

        # 1) 回填 milestones 的精确触发时间 t 与相对比例 at
        milestones = sc.params.get("milestones")
        if isinstance(milestones, list) and milestones:
            resolved_ms = []
            for mi, m in enumerate(milestones):
                m_copy = dict(m)
                t_hit = _resolve_trigger_time(m_copy, sc.start_sec, sc.end_sec, sc_subs, default_at=mi / len(milestones))
                m_copy["t"] = round(t_hit, 4)
                m_copy["at"] = round((t_hit - sc.start_sec) / span, 4)
                resolved_ms.append(m_copy)
            sc.params["milestones"] = resolved_ms

        # 2) 回填 composition.assets 中 sequence_extinguish 的精确触发进度
        if isinstance(sc.composition, dict):
            assets = sc.composition.get("assets")
            if isinstance(assets, list):
                for a in assets:
                    seq = a.get("sequence_extinguish")
                    if isinstance(seq, dict) and ("on_keyword" in seq or "on_line" in seq):
                        t_hit = _resolve_trigger_time(seq, sc.start_sec, sc.end_sec, sc_subs, default_at=float(seq.get("at", 0.5)))
                        seq["t"] = round(t_hit, 4)
                        seq["at"] = round((t_hit - sc.start_sec) / span, 4)

        # 3) 解析关键词/台词视觉脉冲事件 cues（如 lightning_flash / rain_surge / star_burst / camera_shake）
        raw_cues = list(sc.params.get("cues") or [])
        if isinstance(sc.composition, dict) and isinstance(sc.composition.get("cues"), list):
            raw_cues.extend(sc.composition.get("cues") or [])

        resolved_cues: List[ResolvedCue] = []
        for cue in raw_cues:
            if not isinstance(cue, dict) or not cue.get("action"):
                continue
            t_hit = _resolve_trigger_time(cue, sc.start_sec, sc.end_sec, sc_subs, default_at=float(cue.get("at", 0.3)))
            resolved_cues.append(
                ResolvedCue(
                    t=round(t_hit, 4),
                    action=str(cue["action"]),
                    duration=float(cue.get("duration", 1.2)),
                    intensity=float(cue.get("intensity", 1.0)),
                    sfx=str(cue.get("sfx", "")),
                    scene_index=sc.index,
                )
            )
        sc.resolved_cues = resolved_cues


def _extract_quote_ranges(subtitles: Sequence[TimedSubtitle]) -> List[Tuple[float, float]]:
    """合并相邻的金句/名言原句时间区间，供音频混音链自动叠加空间混响。"""
    raw = [(sb.start_sec, sb.end_sec) for sb in subtitles if sb.is_quote]
    if not raw:
        return []
    merged: List[Tuple[float, float]] = [raw[0]]
    for st, ed in raw[1:]:
        prev_st, prev_ed = merged[-1]
        if st - prev_ed <= 0.45:
            merged[-1] = (prev_st, max(prev_ed, ed))
        else:
            merged.append((st, ed))
    return [(round(s, 3), round(e, 3)) for s, e in merged]


def _build_subtitle_word_spans(raw_text: str, start_sec: float, end_sec: float) -> List[Dict[str, Any]]:
    """将含【关键词】的字幕拆分为逐字/逐词时间片，供 P1-2 Karaoke 逐词高亮使用。"""
    import re

    parts = re.split(r"(【[^】]+】)", raw_text)
    tokens: List[Tuple[str, bool, float]] = []
    for p in parts:
        if not p:
            continue
        is_kw = p.startswith("【") and p.endswith("】")
        body = p[1:-1] if is_kw else p
        # 按连续英文单词或单个汉字/标点切分，保持阅读流畅
        for m in re.finditer(r"[A-Za-z0-9']+|\S|\s+", body):
            tok = m.group(0)
            if not tok:
                continue
            if tok.isspace():
                w = 0.15
            elif tok in "。！？!?；;":
                w = 0.65
            elif tok in "，,、：:":
                w = 0.40
            elif len(tok) > 1:
                w = max(1.0, len(tok) * 0.45)
            else:
                w = 1.0
            tokens.append((tok, is_kw, w))

    if not tokens:
        return []
    total_w = sum(w for _, _, w in tokens) or 1.0
    span = max(0.05, end_sec - start_sec)
    cur = start_sec
    out: List[Dict[str, Any]] = []
    for tok, is_kw, w in tokens:
        dt = span * (w / total_w)
        out.append(
            {
                "text": tok,
                "kw": is_kw,
                "start": round(cur, 4),
                "end": round(cur + dt, 4),
            }
        )
        cur += dt
    return out


def _assemble_scenes_and_subtitles(
    scenes_cfg: List[Dict[str, Any]],
    spans: List[AlignedLineSpan],
    line_meta: List[Tuple[int, int, bool]],
    total_dur: float,
) -> Tuple[List[TimedScene], List[TimedSubtitle], List[Tuple[float, float]]]:
    subtitles: List[TimedSubtitle] = []
    for sp, (s_idx, l_idx, is_q) in zip(spans, line_meta):
        subtitles.append(
            TimedSubtitle(
                start_sec=sp.start_sec,
                end_sec=sp.end_sec,
                raw_text=sp.raw_text,
                scene_index=s_idx,
                line_index_in_scene=l_idx,
                is_quote=is_q,
                word_spans=_build_subtitle_word_spans(sp.raw_text, sp.start_sec, sp.end_sec),
            )
        )

    timed_scenes: List[TimedScene] = []
    for s_idx, sc in enumerate(scenes_cfg):
        my_spans = [(sp.start_sec, sp.end_sec) for sp in spans if sp.scene_index == s_idx]
        if my_spans:
            s_st = 0.0 if s_idx == 0 else my_spans[0][0]
            s_ed = total_dur if s_idx == len(scenes_cfg) - 1 else my_spans[-1][1]
        else:
            prev_ed = timed_scenes[-1].end_sec if timed_scenes else 0.0
            s_st, s_ed = prev_ed, min(total_dur, prev_ed + 3.0)

        comp = sc.get("composition") or (sc.get("params") or {}).get("composition")
        timed_scenes.append(
            TimedScene(
                index=s_idx,
                scene_id=str(sc.get("scene_id", "hybrid" if comp else "courtyard_hook")),
                chapter=str(sc.get("chapter", f"第 {s_idx + 1} 幕")),
                start_sec=s_st,
                end_sec=s_ed,
                year=str(sc.get("year", "")),
                year_sub=str(sc.get("year_sub", "")),
                mood=str(sc.get("mood", "")),
                ambience=list(sc.get("ambience") or []),
                transition=str(sc.get("transition") or (sc.get("params") or {}).get("transition", "")),
                subtitle_style=str(sc.get("subtitle_style") or (sc.get("params") or {}).get("subtitle_style", "")),
                composition=copy.deepcopy(comp) if isinstance(comp, dict) else None,
                params=copy.deepcopy(dict(sc.get("params") or {})),
            )
        )

    # 强制相邻场景边界无缝衔接
    for i in range(len(timed_scenes) - 1):
        mid = 0.5 * (timed_scenes[i].end_sec + timed_scenes[i + 1].start_sec)
        timed_scenes[i].end_sec = mid
        timed_scenes[i + 1].start_sec = mid
    if timed_scenes:
        timed_scenes[0].start_sec = 0.0
        timed_scenes[-1].end_sec = total_dur

    _resolve_scene_events(timed_scenes, subtitles)
    quote_ranges = _extract_quote_ranges(subtitles)
    return timed_scenes, subtitles, quote_ranges


def build_voice_and_timeline(
    project: Dict[str, Any],
    work_dir: Path,
    voice: str = "zh-CN-XiaoxiaoNeural",
    rate: str = "+14%",
    tts_provider: str = "auto",
    doubao_speaker: str = "susu_female",
    doubao_resource_id: str = "",
    custom_audio: Path | None = None,
    align_mode: str = "auto",
    tail_pad_sec: float = 1.15,
) -> TimelineBundle:
    """合成或加载整段连贯配音，并通过三层强制对齐器精确生成分幕、字幕、关键词 cue 与金句区间。"""
    scenes_cfg = project.get("scenes") or []
    if not scenes_cfg:
        raise ValueError("剧本中缺少 scenes 数组")

    flat_lines, line_meta = _collect_flat_lines(scenes_cfg)
    if not flat_lines:
        raise ValueError("剧本 scenes 中没有任何有效台词 lines")

    full_spoken_text = " ".join(strip_markers(t) for _, t in flat_lines)
    synth: SynthesisResult = synthesize_continuous_voice(
        full_text=full_spoken_text,
        work_dir=work_dir,
        tts_provider=tts_provider,
        voice=voice,
        rate=rate,
        speaker=doubao_speaker,
        resource_id=doubao_resource_id,
        custom_audio=custom_audio,
    )

    raw_dur = synth.duration_sec
    total_dur = raw_dur + max(0.0, tail_pad_sec)

    align_out = align_lines_to_audio(
        flat_lines=flat_lines,
        audio_path=synth.audio_path,
        audio_dur=raw_dur,
        native_bounds=synth.word_bounds,
        align_mode=align_mode,
    )
    timed_scenes, subtitles, quote_ranges = _assemble_scenes_and_subtitles(
        scenes_cfg, align_out.spans, line_meta, total_dur
    )

    return TimelineBundle(
        voice_audio=synth.audio_path,
        total_dur=total_dur,
        timed_scenes=timed_scenes,
        subtitles=subtitles,
        quote_ranges=quote_ranges,
        provider_used=synth.provider_used,
        align_method=align_out.method_used,
        align_detail=align_out.detail,
        voice_note=synth.note,
    )


def build_preview_timeline(
    project: Dict[str, Any],
    chars_per_sec: float = 4.8,
    tail_pad_sec: float = 1.15,
) -> Tuple[float, List[TimedScene], List[TimedSubtitle]]:
    """无配音极速估算时间轴（同样完整解析关键词 cue），供 Web 导演台毫秒级实时预览使用。"""
    scenes_cfg = project.get("scenes") or []
    if not scenes_cfg:
        return 10.0, [], []
    flat_lines, line_meta = _collect_flat_lines(scenes_cfg)
    if not flat_lines:
        return 10.0, [], []

    total_chars = sum(max(1, len(clean_for_count(ln))) for _, ln in flat_lines)
    est_voice_dur = max(6.0, total_chars / max(1.5, chars_per_sec) + len(flat_lines) * 0.25)
    total_dur = est_voice_dur + tail_pad_sec
    spans = align_lines_proportional(flat_lines, est_voice_dur)
    timed_scenes, subtitles, _ = _assemble_scenes_and_subtitles(scenes_cfg, spans, line_meta, total_dur)
    return total_dur, timed_scenes, subtitles
