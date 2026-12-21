"""时间轴模型与音频-分幕-字幕无缝对轨器。"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Tuple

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
    composition: Dict[str, Any] | None = None
    params: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TimelineBundle:
    voice_audio: Path | None
    total_dur: float
    timed_scenes: List[TimedScene]
    subtitles: List[TimedSubtitle]
    provider_used: str
    align_method: str
    align_detail: str
    voice_note: str = ""


def _collect_flat_lines(scenes_cfg: List[Dict[str, Any]]) -> List[Tuple[int, str]]:
    flat_lines: List[Tuple[int, str]] = []
    for s_idx, sc in enumerate(scenes_cfg):
        for ln in sc.get("lines") or []:
            t = str(ln).strip()
            if t:
                flat_lines.append((s_idx, t))
    return flat_lines


def _assemble_scenes_and_subtitles(
    scenes_cfg: List[Dict[str, Any]],
    spans: List[AlignedLineSpan],
    total_dur: float,
) -> Tuple[List[TimedScene], List[TimedSubtitle]]:
    subtitles = [
        TimedSubtitle(start_sec=sp.start_sec, end_sec=sp.end_sec, raw_text=sp.raw_text)
        for sp in spans
    ]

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
                composition=comp if isinstance(comp, dict) else None,
                params=dict(sc.get("params") or {}),
            )
        )

    # 强制相邻场景严丝合缝，杜绝黑帧间隙
    for i in range(len(timed_scenes) - 1):
        mid = 0.5 * (timed_scenes[i].end_sec + timed_scenes[i + 1].start_sec)
        timed_scenes[i].end_sec = mid
        timed_scenes[i + 1].start_sec = mid
    if timed_scenes:
        timed_scenes[0].start_sec = 0.0
        timed_scenes[-1].end_sec = total_dur

    return timed_scenes, subtitles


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
    """合成或加载整段连贯配音，并通过三层强制对齐器精确生成分幕与字幕时间轴。"""
    scenes_cfg = project.get("scenes") or []
    if not scenes_cfg:
        raise ValueError("剧本中缺少 scenes 数组")

    flat_lines = _collect_flat_lines(scenes_cfg)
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
    timed_scenes, subtitles = _assemble_scenes_and_subtitles(scenes_cfg, align_out.spans, total_dur)

    return TimelineBundle(
        voice_audio=synth.audio_path,
        total_dur=total_dur,
        timed_scenes=timed_scenes,
        subtitles=subtitles,
        provider_used=synth.provider_used,
        align_method=align_out.method_used,
        align_detail=align_out.detail,
        voice_note=synth.note,
    )


def build_preview_timeline(
    project: Dict[str, Any],
    chars_per_sec: float = 4.5,
    tail_pad_sec: float = 1.15,
) -> Tuple[float, List[TimedScene], List[TimedSubtitle]]:
    """无配音极速估算时间轴，供 Web 导演台毫秒级实时预览与拖动进度条使用。"""
    scenes_cfg = project.get("scenes") or []
    if not scenes_cfg:
        return 10.0, [], []
    flat_lines = _collect_flat_lines(scenes_cfg)
    if not flat_lines:
        return 10.0, [], []

    total_chars = sum(max(1, len(clean_for_count(ln))) for _, ln in flat_lines)
    est_voice_dur = max(6.0, total_chars / max(1.5, chars_per_sec) + len(flat_lines) * 0.25)
    total_dur = est_voice_dur + tail_pad_sec
    spans = align_lines_proportional(flat_lines, est_voice_dur)
    timed_scenes, subtitles = _assemble_scenes_and_subtitles(scenes_cfg, spans, total_dur)
    return total_dur, timed_scenes, subtitles
