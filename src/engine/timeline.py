"""时间轴模型、关键词/台词精准事件踩点解析器与金句混响区间提取器。"""

from __future__ import annotations

import copy
import math
from bisect import bisect_right
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

from ..audio.aligner import (
    AlignedLineSpan,
    align_acts_to_audio,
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


def _resolve_scene_events(timed_scenes: List[TimedScene], subtitles: Sequence[TimedSubtitle], *, beat_clock=None) -> None:
    """用对齐后的精确时间戳回填 milestones、sequence_extinguish 和 cues。"""
    from .spatial_board import compile_boards
    from .spatial_atlas import compile_atlases
    compile_boards(timed_scenes)
    compile_atlases(timed_scenes, subtitles, beat_clock=beat_clock)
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

        # 2) 回填 composition.assets 中 sequence_extinguish 与 V6.5 信息图组件的精确触发进度
        if isinstance(sc.composition, dict):
            assets = sc.composition.get("assets")
            if isinstance(assets, list):
                for a in assets:
                    seq = a.get("sequence_extinguish")
                    if isinstance(seq, dict) and ("on_keyword" in seq or "on_line" in seq):
                        t_hit = _resolve_trigger_time(seq, sc.start_sec, sc.end_sec, sc_subs, default_at=float(seq.get("at", 0.5)))
                        seq["t"] = round(t_hit, 4)
                        seq["at"] = round((t_hit - sc.start_sec) / span, 4)

            for list_key in ("overlays", "stroke_paths"):
                items = sc.composition.get(list_key)
                if isinstance(items, list):
                    for item in items:
                        if isinstance(item, dict) and ("on_keyword" in item or "on_line" in item):
                            t_hit = _resolve_trigger_time(
                                item, sc.start_sec, sc.end_sec, sc_subs, default_at=float(item.get("start_at", item.get("at", 0.1)))
                            )
                            item["t"] = round(t_hit, 4)
                            item["start_at"] = round((t_hit - sc.start_sec) / span, 4)

            crowd = sc.composition.get("crowd_sim")
            if isinstance(crowd, dict):
                if "on_keyword" in crowd or "on_line" in crowd:
                    t_hit = _resolve_trigger_time(crowd, sc.start_sec, sc.end_sec, sc_subs, default_at=float(crowd.get("start_at", 0.0)))
                    crowd["t"] = round(t_hit, 4)
                    crowd["start_at"] = round((t_hit - sc.start_sec) / span, 4)
                stages = crowd.get("stages")
                if isinstance(stages, list):
                    for si, stg in enumerate(stages):
                        if isinstance(stg, dict) and ("on_keyword" in stg or "on_line" in stg):
                            def_at = si / max(1, len(stages) - 1) if len(stages) > 1 else 0.0
                            t_hit = _resolve_trigger_time(stg, sc.start_sec, sc.end_sec, sc_subs, default_at=float(stg.get("at", def_at)))
                            stg["t"] = round(t_hit, 4)
                            stg["at"] = round((t_hit - sc.start_sec) / span, 4)

            cmp_cfg = sc.composition.get("compare")
            if isinstance(cmp_cfg, dict) and ("on_keyword" in cmp_cfg or "on_line" in cmp_cfg):
                t_hit = _resolve_trigger_time(cmp_cfg, sc.start_sec, sc.end_sec, sc_subs, default_at=float(cmp_cfg.get("start_at", 0.08)))
                cmp_cfg["t"] = round(t_hit, 4)
                cmp_cfg["start_at"] = round((t_hit - sc.start_sec) / span, 4)

            # V7.0 公式手写推导触发点（支持单个对象或数组）
            fw_raw = sc.composition.get("formula_write")
            fw_list = fw_raw if isinstance(fw_raw, list) else ([fw_raw] if isinstance(fw_raw, dict) else [])
            for fw in fw_list:
                if isinstance(fw, dict) and ("on_keyword" in fw or "on_line" in fw):
                    t_hit = _resolve_trigger_time(fw, sc.start_sec, sc.end_sec, sc_subs, default_at=float(fw.get("start_p", 0.08)))
                    fw["t"] = round(t_hit, 4)
                    fw["start_p"] = round((t_hit - sc.start_sec) / span, 4)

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
    *, bpm=0.0, beat_times=None,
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
            explicit_dur = float(sc.get("duration_sec") or 4.5)
            s_st, s_ed = prev_ed, min(total_dur, prev_ed + max(1.0, explicit_dur))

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
                params=copy.deepcopy({**(sc.get("params") or {}),
                                      **{k: sc[k] for k in ("transition_ease", "force_blur", "sfx_events") if k in sc}}),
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

    # Voice timelines historically ignored the project grid unless a cue needs it.
    atlases = ((s.composition or {}).get("atlas_stage") for s in timed_scenes)
    has_markers = any(isinstance(a, dict) and a.get("markers") for a in atlases)
    clock = _beat_clock(bpm, beat_times) if has_markers else None
    _resolve_scene_events(timed_scenes, subtitles, beat_clock=clock)
    quote_ranges = _extract_quote_ranges(subtitles)
    return timed_scenes, subtitles, quote_ranges


def _beat_clock(bpm, beat_times):
    """Map a scene-relative, zero-based beat position to absolute audio seconds."""
    if beat_times is not None and not isinstance(beat_times, (list, tuple)):
        raise ValueError("beat_times 应为秒数数组")
    if not math.isfinite(bpm) or bpm < 0:
        raise ValueError("BPM 必须为非负有限数值")
    grid = [float(t) for t in beat_times or []]
    if grid and len(grid) < 2:
        raise ValueError("beat_times 至少需要两个时间点")
    if any(not math.isfinite(t) or t < 0 or (i and t <= grid[i-1]) for i, t in enumerate(grid)):
        raise ValueError("beat_times 须为非负、严格递增的有限秒数")
    period = 60 / bpm if bpm > 0 else (grid[-1] - grid[-2] if len(grid) > 1 else 0)

    def at(pos):
        i = int(pos)
        if i >= len(grid) - 1:
            return grid[-1] + (pos - len(grid) + 1) * period
        return grid[i] + (pos - i) * (grid[i+1] - grid[i])

    def clock(cursor, beats):
        if not grid:
            return cursor + beats * period
        i = max(0, bisect_right(grid, cursor) - 1)
        phase = max(0.0, cursor - grid[i]) / (at(i + 1) - grid[i])
        return at(i + phase + beats)

    return clock if period else None


def scene_durations(scenes, bpm=0.0, beat_times=None):
    """Return durations on the audio clock, retaining any lead-in before beat zero."""
    return _durations_on_clock(scenes, _beat_clock(bpm, beat_times), bool(beat_times))


def _durations_on_clock(scenes, clock, using_grid):
    cursor = 0.0
    result = []
    for sc in scenes:
        if sc.get("beats") is not None and clock:
            beats = float(sc["beats"])
            if not math.isfinite(beats) or beats <= 0:
                raise ValueError("每幕 beats 必须为正数")
            dur = clock(cursor, beats) - cursor if using_grid else max(0.35, clock(0, beats))
        else:
            dur = max(0.5, float(sc.get("duration_sec") or 5.5))
        result.append(dur)
        cursor += dur
    return result


def _build_duration_only_scenes(
    scenes_cfg: List[Dict[str, Any]],
    bpm: float = 0.0,
    beat_times: Sequence[float] | None = None,
) -> Tuple[float, List[TimedScene]]:
    """无口播 / 纯 BGM 节拍模式：支持按 BPM 拍数（`beats`）或显式 `duration_sec` 构造无缝时间轴。"""
    clock = _beat_clock(bpm, beat_times)
    durations = _durations_on_clock(scenes_cfg, clock, bool(beat_times))
    timed_scenes: List[TimedScene] = []
    cursor = 0.0
    for s_idx, sc in enumerate(scenes_cfg):
        dur = durations[s_idx]
        comp = sc.get("composition") or (sc.get("params") or {}).get("composition")
        timed_scenes.append(
            TimedScene(
                index=s_idx,
                scene_id=str(sc.get("scene_id", "hybrid" if comp else "courtyard_hook")),
                chapter=str(sc.get("chapter", f"第 {s_idx + 1} 幕")),
                start_sec=cursor,
                end_sec=cursor + dur,
                year=str(sc.get("year", "")),
                year_sub=str(sc.get("year_sub", "")),
                mood=str(sc.get("mood", "")),
                ambience=list(sc.get("ambience") or []),
                transition=str(sc.get("transition") or (sc.get("params") or {}).get("transition", "")),
                subtitle_style=str(sc.get("subtitle_style") or (sc.get("params") or {}).get("subtitle_style", "")),
                composition=copy.deepcopy(comp) if isinstance(comp, dict) else None,
                params=copy.deepcopy({**(sc.get("params") or {}),
                                      **{k: sc[k] for k in ("transition_ease", "force_blur", "sfx_events") if k in sc}}),
            )
        )
        board = (timed_scenes[-1].composition or {}).get("dialogue_stage") or {}
        if board.get("layout") == "comic" and board.get("recap"):
            # Rebuild from edited scenes so the recap and its cache key follow the script.
            board["page"] = [
                {key: value for key, value in (item.composition or {}).get("dialogue_stage", {}).items()
                 if key in ("cast", "speaker", "line", "bubble", "step", "sfx")}
                for item in timed_scenes[-4:]
            ]
        cursor += dur
    _resolve_scene_events(timed_scenes, [], beat_clock=clock)
    return cursor, timed_scenes


def atlas_captions(atlas, duration):
    """Caption windows in scene-relative seconds. Explicit windows own their gaps."""
    timed = atlas.get("timed_captions")
    if timed:
        return timed
    text = atlas.get("caption")
    return [{"text": text, "start": 0, "end": duration}] if isinstance(text, str) and text.strip() else []


def _dialogue_subtitles(scenes: Sequence[TimedScene], *, atlas_only=False) -> List[TimedSubtitle]:
    result = []
    for index, scene in enumerate(scenes):
        comp = scene.composition or {}
        atlas = comp.get("atlas_stage") or {}
        timed_caps = atlas_captions(atlas, scene.end_sec - scene.start_sec)
        if isinstance(timed_caps, list) and timed_caps:
            for item in timed_caps:
                st = scene.start_sec + float(item["start"])
                ed = scene.start_sec + float(item["end"])
                result.append(TimedSubtitle(st, ed, str(item["text"]), scene_index=index))
            continue
        if atlas_only:
            continue
        sample = comp.get("temperature_stage") or comp.get("temperature_v3_stage") or {}
        captions = sample.get("captions", [])
        if captions:
            bounds = [scene.start_sec, scene.end_sec]
            if len(captions) == 2:
                bounds.insert(1, scene.start_sec + sample["beat"])
            for start, end, text in zip(bounds, bounds[1:], captions):
                result.append(TimedSubtitle(start, end, text, scene_index=index))
            continue
        stage = comp.get("space_stage") or comp.get("dialogue_stage") or {}
        line = stage.get("line")
        if line:
            hold = stage.get("recap", 0) if stage.get("layout") == "comic" else 0
            result.append(TimedSubtitle(scene.start_sec, scene.end_sec-hold, line, scene_index=index))
    return result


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
    reference_audio_path: Path | None = None,
) -> TimelineBundle:
    """合成或加载整段连贯配音，并通过三层强制对齐器精确生成分幕、字幕、关键词 cue 与金句区间；支持无口播纯 BGM/节拍卡点模式。"""
    scenes_cfg = project.get("scenes") or []
    if not scenes_cfg:
        raise ValueError("剧本中缺少 scenes 数组")

    audio_mode = str(project.get("audio_mode", "")).strip().lower()
    bpm = float(project.get("bpm") or 0.0)
    flat_lines, line_meta = _collect_flat_lines(scenes_cfg)

    if audio_mode in ("bgm_only", "beat_sync", "silent", "no_voice", "dialogue") or (not flat_lines and custom_audio is None):
        total_dur, timed_scenes = _build_duration_only_scenes(scenes_cfg, bpm=bpm, beat_times=project.get("beat_times"))
        using_grid = bool(project.get("beat_times"))
        detail = (
            f"BGM 时间标记（{len(timed_scenes)} 幕共 {total_dur:.2f}s）" if using_grid else
            f"BGM 卡拍模式（{bpm:.1f} BPM，{len(timed_scenes)} 幕共 {total_dur:.2f}s）"
            if bpm > 0
            else f"纯视觉节拍模式（{len(timed_scenes)} 幕显式时长，共 {total_dur:.1f}s）"
        )
        timed_voice = custom_audio if audio_mode == "dialogue" else None
        if audio_mode == "dialogue":
            detail = f"定时对话（{len(timed_scenes)} 幕，共 {total_dur:.1f}s）"
        return TimelineBundle(
            voice_audio=timed_voice,
            total_dur=total_dur,
            timed_scenes=timed_scenes,
            subtitles=_dialogue_subtitles(timed_scenes, atlas_only=audio_mode != "dialogue"),
            quote_ranges=[],
            provider_used="external" if timed_voice else ("beat_sync" if using_grid or bpm > 0 else "bgm_only"),
            align_method="beat_grid" if using_grid or bpm > 0 else "explicit_duration",
            align_detail=detail,
            voice_note="定时对话配音" if timed_voice else "无口播纯 BGM/节拍驱动",
        )

    if not flat_lines:
        raise ValueError("剧本 scenes 中没有任何有效台词 lines（如使用无口播模式请勿传外置干声或设置 audio_mode='bgm_only'）")

    # 按分幕显式 act 分组或长篇自动按幕合并成 150~190 字均衡口播幕，供 Seed-Audio 首幕音色克隆与分幕精确对齐
    per_scene_lines: Dict[int, List[Tuple[int, str]]] = {}
    for s_idx, txt in flat_lines:
        per_scene_lines.setdefault(s_idx, []).append((s_idx, txt))
    from ..audio.tts import TONES
    acts = project.get("narration_acts") or []
    tone_map = {str(row.get("act", i+1)): row.get("tone", "") for i,row in enumerate(acts)}
    act_line_groups: List[List[Tuple[int, str]]] = []
    act_tones = []
    if tone_map or any("act" in sc or "tone" in sc for sc in scenes_cfg):
        previous = None
        for s_idx, sc in enumerate(scenes_cfg):
            if s_idx not in per_scene_lines:
                continue
            key = str(sc.get("act", s_idx+1 if tone_map else 1))
            tone = sc.get("tone", tone_map.get(key, ""))
            if tone and tone not in TONES:
                raise ValueError(f"未知配音语气 {tone}")
            if previous != (key, tone):
                act_line_groups.append([])
                act_tones.append(tone)
                previous = (key, tone)
            act_line_groups[-1].extend(per_scene_lines[s_idx])
    elif str(project.get("format", "")).lower() == "long_form":
        cur_group: List[Tuple[int, str]] = []
        cur_len = 0
        for s_idx in sorted(per_scene_lines.keys()):
            seg_lines = per_scene_lines[s_idx]
            seg_len = sum(len(strip_markers(t)) for _, t in seg_lines)
            if cur_group and cur_len + seg_len > 185:
                act_line_groups.append(cur_group)
                cur_group = list(seg_lines)
                cur_len = seg_len
            else:
                cur_group.extend(seg_lines)
                cur_len += seg_len
        if cur_group:
            act_line_groups.append(cur_group)

    act_texts = [" ".join(strip_markers(t) for _, t in grp) for grp in act_line_groups if grp]
    full_spoken_text = " ".join(strip_markers(t) for _, t in flat_lines)
    is_long_form = str(project.get("format", "")).lower() == "long_form" or len(act_texts) >= 2
    synth: SynthesisResult = synthesize_continuous_voice(
        full_text=full_spoken_text,
        work_dir=work_dir,
        tts_provider=tts_provider,
        voice=voice,
        rate=rate,
        speaker=doubao_speaker,
        resource_id=doubao_resource_id,
        custom_audio=custom_audio,
        max_target_dur=0.0 if is_long_form else 56.0,
        pronunciation=project.get("pronunciation"),
        act_texts=act_texts or None, act_tones=act_tones,
        reference_audio_path=reference_audio_path,
    )

    raw_dur = synth.duration_sec
    total_dur = raw_dur + max(0.0, tail_pad_sec)

    if synth.act_spans and len(synth.act_spans) == len(act_line_groups) and align_mode in ("auto", "vad", "proportional"):
        align_out = align_acts_to_audio(
            act_line_groups=act_line_groups,
            act_spans=synth.act_spans,
            audio_path=synth.audio_path,
            audio_dur=raw_dur,
            align_mode=align_mode,
        )
    else:
        align_out = align_lines_to_audio(
            flat_lines=flat_lines,
            audio_path=synth.audio_path,
            audio_dur=raw_dur,
            native_bounds=synth.word_bounds,
            align_mode=align_mode,
        )
    timed_scenes, subtitles, quote_ranges = _assemble_scenes_and_subtitles(
        scenes_cfg, align_out.spans, line_meta, total_dur, bpm=bpm, beat_times=project.get("beat_times")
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
    """无配音极速估算时间轴（同样完整解析关键词 cue 与 BPM 卡拍），供 Web 导演台与快拍预览使用。"""
    scenes_cfg = project.get("scenes") or []
    if not scenes_cfg:
        return 10.0, [], []
    audio_mode = str(project.get("audio_mode", "")).strip().lower()
    bpm = float(project.get("bpm") or 0.0)
    flat_lines, line_meta = _collect_flat_lines(scenes_cfg)
    if audio_mode in ("bgm_only", "beat_sync", "silent", "no_voice", "dialogue") or not flat_lines:
        total_dur, timed_scenes = _build_duration_only_scenes(scenes_cfg, bpm=bpm, beat_times=project.get("beat_times"))
        return total_dur, timed_scenes, _dialogue_subtitles(timed_scenes, atlas_only=audio_mode != "dialogue")

    total_chars = sum(max(1, len(clean_for_count(ln))) for _, ln in flat_lines)
    est_voice_dur = max(6.0, total_chars / max(1.5, chars_per_sec) + len(flat_lines) * 0.25)
    total_dur = est_voice_dur + tail_pad_sec
    spans = align_lines_proportional(flat_lines, est_voice_dur)
    timed_scenes, subtitles, _ = _assemble_scenes_and_subtitles(
        scenes_cfg, spans, line_meta, total_dur, bpm=bpm, beat_times=project.get("beat_times")
    )
    return total_dur, timed_scenes, subtitles
