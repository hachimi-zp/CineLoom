"""CineLoom 三层自适应强制对齐引擎（Forced Alignment）。

解决 Seed-Audio-1.5 与外部真人干声无词级时间戳导致的字幕/翻页时钟漂移问题：
  Tier 1 (native)       : Edge-TTS / 豆包 V3 原生词边界 → 字符精确映射
  Tier 2 (whisper_api / : 远程 Whisper verbose_json API 或本地 faster-whisper 提取真实词时间戳
          whisper_local)  + SequenceMatcher 字符级动态规划强制对齐到原剧本精确文本（100% 保留【关键词】）
  Tier 3 (vad)          : 零额外依赖纯 NumPy 音频能量 VAD 静音气口检测 + 边界智能吸附
  Fallback (proportional): 字数 + 标点停顿权重估算
"""

from __future__ import annotations

import difflib
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

import imageio_ffmpeg
import numpy as np
import requests

from ..config import reload_env


@dataclass
class WordBound:
    start: float
    end: float
    text: str


@dataclass
class AlignedLineSpan:
    scene_index: int
    start_sec: float
    end_sec: float
    raw_text: str


@dataclass
class AlignmentOutput:
    spans: List[AlignedLineSpan]
    method_used: str
    detail: str = ""


def strip_markers(text: str) -> str:
    return text.replace("【", "").replace("】", "")


def clean_for_count(text: str) -> str:
    return re.sub(r"[\s。！？!?；;，,、：:“”\"'《》【】（）()—\-·….,]+", "", strip_markers(text))


# ---------------------------------------------------------------------
# 1. 字符级序列强制对齐算法（将任意 ASR / TTS 词时间轴无损映射到原剧本行）
# ---------------------------------------------------------------------
def _expand_word_bounds_to_chars(word_bounds: Sequence[WordBound]) -> Tuple[str, List[Tuple[float, float]]]:
    """将词/短语级时间戳展开为归一化单字序列及每字起止时间。"""
    chars: List[str] = []
    times: List[Tuple[float, float]] = []
    for wb in word_bounds:
        tok = clean_for_count(wb.text)
        if not tok:
            continue
        dur = max(0.01, wb.end - wb.start)
        step = dur / len(tok)
        for i, ch in enumerate(tok):
            chars.append(ch.lower())
            times.append((wb.start + i * step, wb.start + (i + 1) * step))
    return "".join(chars), times


def align_script_lines_with_word_timestamps(
    flat_lines: Sequence[Tuple[int, str]],
    word_bounds: Sequence[WordBound],
    audio_dur: float,
    min_line_dur: float = 0.35,
    *,
    min_chars: int = 4,
) -> Optional[List[AlignedLineSpan]]:
    """
    核心 DP 强制对齐器：
    通过 difflib.SequenceMatcher 将 ASR/TTS 识别字符流与原剧本字符流做全局最优匹配，
    对识别同音字、漏字、多字区域自动在锚点间做单调线性插值，
    从而 100% 保留原剧本的汉字、标点与【关键词】标注，同时获得真实语音级起止时间。
    """
    if not flat_lines or not word_bounds:
        return None

    asr_str, asr_times = _expand_word_bounds_to_chars(word_bounds)
    if len(asr_times) < min_chars:
        return None

    # 拼出原剧本字符流及每行在字符流中的起止索引 [s_idx, e_idx)
    script_chars_parts: List[str] = []
    line_char_ranges: List[Tuple[int, int]] = []
    cursor = 0
    for _, raw_ln in flat_lines:
        cleaned = clean_for_count(raw_ln).lower()
        n = len(cleaned)
        line_char_ranges.append((cursor, cursor + n))
        script_chars_parts.append(cleaned)
        cursor += n

    script_str = "".join(script_chars_parts)
    total_sc = len(script_str)
    if total_sc == 0:
        return None

    matcher = difflib.SequenceMatcher(None, script_str, asr_str, autojunk=False)
    blocks = [b for b in matcher.get_matching_blocks() if b.size > 0]
    matched_chars = sum(b.size for b in blocks)
    # 若完全是两段无关文本（匹配率过低且长度严重失配），放弃强对齐回退到 VAD
    coverage = matched_chars / max(1, total_sc)
    len_ratio = len(asr_str) / max(1, total_sc)
    if coverage < 0.25 and not (0.75 <= len_ratio <= 1.25):
        return None

    # 为每个剧本字符构造锚点时间 [start, end]
    sc_starts: List[Optional[float]] = [None] * total_sc
    sc_ends: List[Optional[float]] = [None] * total_sc

    for blk in blocks:
        for k in range(blk.size):
            si = blk.a + k
            ai = blk.b + k
            sc_starts[si] = asr_times[ai][0]
            sc_ends[si] = asr_times[ai][1]

    # 对未直接命中的同音字/漏字字符，在左右最近锚点之间单调插值
    known_indices = [i for i, v in enumerate(sc_starts) if v is not None]
    if not known_indices:
        # 纯比例对齐到 asr_times 跨度
        t0 = asr_times[0][0]
        t1 = max(t0 + 0.5, asr_times[-1][1])
        step = (t1 - t0) / total_sc
        for i in range(total_sc):
            sc_starts[i] = t0 + i * step
            sc_ends[i] = t0 + (i + 1) * step
    else:
        first_k = known_indices[0]
        if first_k > 0:
            t_start = max(0.0, asr_times[0][0])
            t_end = sc_starts[first_k]
            assert t_end is not None
            span = max(0.02 * first_k, t_end - t_start)
            t_base = max(0.0, t_end - span)
            step = (t_end - t_base) / first_k
            for i in range(first_k):
                sc_starts[i] = t_base + i * step
                sc_ends[i] = t_base + (i + 1) * step

        for idx_pos in range(len(known_indices) - 1):
            left = known_indices[idx_pos]
            right = known_indices[idx_pos + 1]
            gap = right - left - 1
            if gap <= 0:
                continue
            t_l = sc_ends[left]
            t_r = sc_starts[right]
            assert t_l is not None and t_r is not None
            if t_r < t_l:
                t_r = t_l
            step = (t_r - t_l) / gap
            for k in range(gap):
                pos = left + 1 + k
                sc_starts[pos] = t_l + k * step
                sc_ends[pos] = t_l + (k + 1) * step

        last_k = known_indices[-1]
        if last_k < total_sc - 1:
            rem = total_sc - 1 - last_k
            t_l = sc_ends[last_k]
            assert t_l is not None
            t_r = max(t_l + 0.04 * rem, min(audio_dur, asr_times[-1][1]))
            step = (t_r - t_l) / rem
            for k in range(rem):
                pos = last_k + 1 + k
                sc_starts[pos] = t_l + k * step
                sc_ends[pos] = t_l + (k + 1) * step

    spans: List[AlignedLineSpan] = []
    prev_end = 0.0
    for i, ((s_idx, raw_ln), (c0, c1)) in enumerate(zip(flat_lines, line_char_ranges)):
        if c1 > c0:
            st = float(sc_starts[c0] if sc_starts[c0] is not None else prev_end)
            ed = float(sc_ends[c1 - 1] if sc_ends[c1 - 1] is not None else st + min_line_dur)
        else:
            st = prev_end
            ed = min(audio_dur, st + min_line_dur)
        st = max(prev_end, st)
        ed = max(st + min_line_dur, ed)
        if i == len(flat_lines) - 1:
            ed = max(ed, audio_dur)
        spans.append(AlignedLineSpan(scene_index=s_idx, start_sec=st, end_sec=ed, raw_text=raw_ln))
        prev_end = st  # 允许轻微压缩，下面统一平滑间隙

    _smooth_adjacent_spans(spans, audio_dur, max_gap=0.28)
    return spans


def _smooth_adjacent_spans(spans: List[AlignedLineSpan], audio_dur: float, max_gap: float = 0.28) -> None:
    for i in range(len(spans) - 1):
        if spans[i].end_sec > spans[i + 1].start_sec:
            mid = 0.5 * (spans[i].end_sec + spans[i + 1].start_sec)
            spans[i].end_sec = max(spans[i].start_sec + 0.2, mid)
            spans[i + 1].start_sec = spans[i].end_sec
        elif spans[i + 1].start_sec - spans[i].end_sec < max_gap:
            spans[i].end_sec = spans[i + 1].start_sec
    if spans:
        spans[-1].end_sec = max(spans[-1].end_sec, audio_dur)


# ---------------------------------------------------------------------
# 2. Tier 2: 远程 Whisper API & 本地 faster-whisper 词级提取
# ---------------------------------------------------------------------
def _transcribe_whisper_api(audio_path: Path, prompt_hint: str = "") -> List[WordBound]:
    reload_env()
    api_key = os.getenv("WHISPER_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("未配置 WHISPER_API_KEY")
    base_url = os.getenv("WHISPER_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("WHISPER_MODEL", "whisper-1").strip()

    with open(audio_path, "rb") as f:
        files = {"file": (audio_path.name, f, "application/octet-stream")}
        data = [
            ("model", model),
            ("response_format", "verbose_json"),
            ("timestamp_granularities[]", "word"),
            ("timestamp_granularities[]", "segment"),
            ("language", "zh"),
        ]
        if prompt_hint:
            data.append(("prompt", prompt_hint[:220]))
        resp = requests.post(
            f"{base_url}/audio/transcriptions",
            headers={"Authorization": f"Bearer {api_key}"},
            files=files,
            data=data,
            timeout=120,
        )
    if resp.status_code != 200:
        raise RuntimeError(f"Whisper API 失败 (HTTP {resp.status_code}): {resp.text[:300]}")

    payload = resp.json()
    bounds: List[WordBound] = []
    for w in payload.get("words") or []:
        txt = str(w.get("word", "")).strip()
        st = float(w.get("start", 0.0))
        ed = float(w.get("end", st + 0.05))
        if txt:
            bounds.append(WordBound(start=st, end=max(st + 0.02, ed), text=txt))
    if not bounds:
        for seg in payload.get("segments") or []:
            txt = str(seg.get("text", "")).strip()
            st = float(seg.get("start", 0.0))
            ed = float(seg.get("end", st + 0.1))
            if txt:
                bounds.append(WordBound(start=st, end=max(st + 0.05, ed), text=txt))
    return bounds


def _transcribe_whisper_local(audio_path: Path, prompt_hint: str = "") -> List[WordBound]:
    try:
        from faster_whisper import WhisperModel  # type: ignore
    except ImportError as exc:
        raise RuntimeError("未安装 faster-whisper（可执行 pip install -r requirements-align.txt）") from exc

    reload_env()
    model_size = os.getenv("WHISPER_LOCAL_MODEL", "base").strip() or "base"
    model = WhisperModel(model_size, device="auto", compute_type="int8")
    segments, _ = model.transcribe(
        str(audio_path),
        language="zh",
        word_timestamps=True,
        initial_prompt=prompt_hint[:220] if prompt_hint else None,
        vad_filter=True,
    )
    bounds: List[WordBound] = []
    for seg in segments:
        words = getattr(seg, "words", None) or []
        if words:
            for w in words:
                txt = str(getattr(w, "word", "")).strip()
                st = float(getattr(w, "start", 0.0))
                ed = float(getattr(w, "end", st + 0.05))
                if txt:
                    bounds.append(WordBound(start=st, end=max(st + 0.02, ed), text=txt))
        else:
            txt = str(getattr(seg, "text", "")).strip()
            if txt:
                bounds.append(WordBound(start=float(seg.start), end=float(seg.end), text=txt))
    return bounds


# ---------------------------------------------------------------------
# 3. Tier 3: 零依赖纯 NumPy 音频能量 VAD 静音气口吸附对齐
# ---------------------------------------------------------------------
def decode_mono_pcm(audio_path: Path, sample_rate: int = 16000) -> np.ndarray:
    """使用内置 FFmpeg 将任意音频快速解码为 16kHz float32 单声道数组 [-1, 1]。"""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    res = subprocess.run(
        [
            ffmpeg_exe,
            "-v", "error",
            "-i", str(audio_path),
            "-ac", "1",
            "-ar", str(sample_rate),
            "-f", "s16le",
            "pipe:1",
        ],
        capture_output=True,
        check=True,
    )
    if not res.stdout:
        return np.zeros(sample_rate, dtype=np.float32)
    samples = np.frombuffer(res.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    return samples


def detect_speech_pauses(
    samples: np.ndarray,
    sample_rate: int = 16000,
    frame_ms: float = 20.0,
    min_pause_sec: float = 0.12,
) -> Tuple[float, float, List[Tuple[float, float, float]]]:
    """
    基于短时 RMS 能量与自适应双分位阈值检测语音起止点及内部静音气口。
    返回: (speech_start, speech_end, [(pause_start, pause_end, pause_center), ...])
    """
    samples = np.nan_to_num(samples, nan=0.0, posinf=0.0, neginf=0.0)
    total_dur = len(samples) / float(sample_rate)
    if len(samples) < int(sample_rate * 0.2):
        return 0.0, total_dur, []

    hop = max(1, int(round(sample_rate * frame_ms / 1000.0)))
    n_frames = len(samples) // hop
    if n_frames < 5:
        return 0.0, total_dur, []

    framed = samples[: n_frames * hop].reshape(n_frames, hop)
    rms = np.sqrt(np.mean(framed * framed, axis=1) + 1e-12)
    # 3 帧中值/平滑抑制瞬态噪声尖峰
    kernel = np.array([0.25, 0.5, 0.25], dtype=np.float32)
    smooth_rms = np.convolve(rms, kernel, mode="same")

    p15 = float(np.percentile(smooth_rms, 15))
    p85 = float(np.percentile(smooth_rms, 85))
    if p85 < 1e-4:
        return 0.0, total_dur, []

    # 自适应静音阈值：贴近底噪但低于语音主能量
    thresh = max(p15 * 2.2, p15 + (p85 - p15) * 0.14)
    is_speech = smooth_rms >= thresh
    speech_idx = np.where(is_speech)[0]
    if len(speech_idx) == 0:
        return 0.0, total_dur, []

    frame_sec = hop / float(sample_rate)
    speech_start = max(0.0, float(speech_idx[0]) * frame_sec - 0.04)
    speech_end = min(total_dur, float(speech_idx[-1] + 1) * frame_sec + 0.06)

    pauses: List[Tuple[float, float, float]] = []
    in_silence = False
    sil_start = 0
    for i in range(int(speech_idx[0]), int(speech_idx[-1]) + 1):
        if not is_speech[i] and not in_silence:
            in_silence = True
            sil_start = i
        elif is_speech[i] and in_silence:
            in_silence = False
            dur = (i - sil_start) * frame_sec
            if dur >= min_pause_sec:
                ps = sil_start * frame_sec
                pe = i * frame_sec
                pauses.append((ps, pe, 0.5 * (ps + pe)))

    return speech_start, speech_end, pauses


def align_lines_with_numpy_vad(
    flat_lines: Sequence[Tuple[int, str]],
    samples: np.ndarray,
    audio_dur: float,
    sample_rate: int = 16000,
) -> Tuple[List[AlignedLineSpan], int]:
    """
    零依赖 VAD 全局动态规划气口吸附对齐：
    1. 精确锁定整段语音的真实起止点（消除前导/尾随静音偏移）；
    2. 按字数 + 句尾标点权重计算初始预期切分点；
    3. 使用全局最优动态规划将句边界吸附到长句间停顿气口（优先长静音、避免被逗号短停顿带偏）。
    """
    if not flat_lines:
        return [], 0

    speech_start, speech_end, pauses = detect_speech_pauses(samples, sample_rate=sample_rate, min_pause_sec=0.10)
    usable = max(0.8, speech_end - speech_start)
    weights = _line_weights(flat_lines)
    total_w = sum(weights)

    n = len(flat_lines)
    if n == 1:
        return [AlignedLineSpan(scene_index=flat_lines[0][0], start_sec=speech_start, end_sec=max(speech_end, audio_dur), raw_text=flat_lines[0][1])], 0

    expected_cuts: List[float] = []
    acc = 0.0
    for i in range(n - 1):
        acc += weights[i]
        expected_cuts.append(speech_start + usable * (acc / total_w))

    # 过滤位于合法有效区间内的停顿候选
    valid_pauses = [
        (ps, pe, pc, pe - ps)
        for (ps, pe, pc) in pauses
        if speech_start + 0.35 < pc < speech_end - 0.35
    ]

    # 对每个边界 i (0..n-2)，用动态规划在「选一个停顿候选 p」或「保留预期点（带轻微惩罚）」间求全局最小代价
    m = len(valid_pauses)
    snapped_cuts = list(expected_cuts)
    snapped_count = 0

    if m > 0:
        # DP 状态：dp[i][j] = 前 i 个边界匹配完毕，且上一个所用停顿索引 <= j 时的最小总代价
        # 这里状态数为 (n-1) x (m+1)，通常 < 30 x 80，毫秒级求全局最优
        INF = 1e9
        n_cuts = n - 1
        radii = [
            min(2.2, max(0.65, 0.55 * min(usable * weights[i] / total_w, usable * weights[i + 1] / total_w)))
            for i in range(n_cuts)
        ]

        # 离散搜索：每个边界可选「某停顿 p_idx」或「不吸附 None」
        # 状态：pos in [-1..m-1] 表示上一边界选用的停顿（-1 表示尚未选过）
        dp: List[List[float]] = [[INF] * (m + 1) for _ in range(n_cuts + 1)]
        parent: List[List[Tuple[int, int]]] = [[(-1, -1)] * (m + 1) for _ in range(n_cuts + 1)]
        dp[0][0] = 0.0  # col 0 表示 last_pause = -1；col p+1 表示 last_pause = p

        for i in range(n_cuts):
            exp_t = expected_cuts[i]
            rad = radii[i]
            # 1) 不吸附该边界（保留 expected_t），罚分随可用停顿密度适中设置
            miss_penalty = 0.95
            for col in range(m + 1):
                if dp[i][col] >= INF * 0.5:
                    continue
                if dp[i][col] + miss_penalty < dp[i + 1][col]:
                    dp[i + 1][col] = dp[i][col] + miss_penalty
                    parent[i + 1][col] = (col, -1)

            # 2) 吸附到停顿 p_idx（要求严格单调递增且相邻停顿间隔 >= 0.45s）
            for p_idx in range(m):
                _, _, pc, pdur = valid_pauses[p_idx]
                dist = abs(pc - exp_t)
                if dist > rad:
                    continue
                # 奖励真正的句间长停顿（>=0.22s），轻微抑制极短逗号停顿
                dur_bonus = min(0.70, pdur * 1.65)
                step_cost = dist - dur_bonus
                for prev_col in range(p_idx + 1):  # prev_p < p_idx
                    if dp[i][prev_col] >= INF * 0.5:
                        continue
                    if prev_col > 0 and (pc - valid_pauses[prev_col - 1][2]) < 0.45:
                        continue
                    cand = dp[i][prev_col] + step_cost
                    if cand < dp[i + 1][p_idx + 1]:
                        dp[i + 1][p_idx + 1] = cand
                        parent[i + 1][p_idx + 1] = (prev_col, p_idx)

        best_col = min(range(m + 1), key=lambda c: dp[n_cuts][c])
        chosen = [-1] * n_cuts
        cur_col = best_col
        for i in range(n_cuts, 0, -1):
            prev_col, p_idx = parent[i][cur_col]
            chosen[i - 1] = p_idx
            cur_col = prev_col

        prev_t = speech_start
        for i in range(n_cuts):
            if chosen[i] >= 0:
                snapped_cuts[i] = valid_pauses[chosen[i]][2]
                snapped_count += 1
            else:
                # 在左右已吸附锚点之间按权重线性插值，避免局部飘移
                snapped_cuts[i] = max(prev_t + 0.35, min(speech_end - 0.35, expected_cuts[i]))
            prev_t = snapped_cuts[i]

    # 对未吸附的边界在前后已吸附锚点间做局部权重插值
    boundaries = [speech_start] + snapped_cuts + [max(speech_end, audio_dur)]
    spans: List[AlignedLineSpan] = []
    for i, (s_idx, raw_ln) in enumerate(flat_lines):
        st = boundaries[i]
        ed = max(st + 0.3, boundaries[i + 1])
        spans.append(AlignedLineSpan(scene_index=s_idx, start_sec=st, end_sec=ed, raw_text=raw_ln))

    return spans, snapped_count


def align_acts_to_audio(
    act_line_groups: Sequence[Sequence[Tuple[int, str]]],
    act_spans: Sequence[Tuple[float, float]],
    audio_path: Path,
    audio_dur: float,
    align_mode: str = "auto",
    sample_rate: int = 16000,
) -> AlignmentOutput:
    """
    分幕锁定精确对齐：在每一幕已知的真实 [act_start, act_end] 音频窗口内独立执行 VAD DP 对齐，
    彻底消除长片多幕语速差异带来的累积时间飘移。
    """
    if len(act_line_groups) != len(act_spans) or not act_line_groups:
        flat = [item for grp in act_line_groups for item in grp]
        return align_lines_to_audio(flat, audio_path, audio_dur, align_mode=align_mode)

    samples = decode_mono_pcm(audio_path, sample_rate=sample_rate)
    all_spans: List[AlignedLineSpan] = []
    total_snapped = 0
    total_internal = 0

    for g_idx, (group, (a_start, a_end)) in enumerate(zip(act_line_groups, act_spans)):
        if not group:
            continue
        s0 = max(0, min(len(samples), int(round(a_start * sample_rate))))
        s1 = max(s0 + 1, min(len(samples), int(round(a_end * sample_rate))))
        sub_samples = samples[s0:s1]
        sub_dur = max(0.35, (s1 - s0) / float(sample_rate))

        if (align_mode or "auto").lower().strip() == "proportional":
            local_spans = align_lines_proportional(group, sub_dur)
            snapped = 0
        else:
            local_spans, snapped = align_lines_with_numpy_vad(group, sub_samples, sub_dur, sample_rate=sample_rate)

        total_snapped += snapped
        total_internal += max(0, len(group) - 1)
        next_act_start = act_spans[g_idx + 1][0] if g_idx + 1 < len(act_spans) else audio_dur
        for i, sp in enumerate(local_spans):
            st = a_start + sp.start_sec
            ed = a_start + sp.end_sec
            if i == len(local_spans) - 1:
                ed = max(ed, min(next_act_start, a_end + 0.18))
            all_spans.append(AlignedLineSpan(scene_index=sp.scene_index, start_sec=st, end_sec=ed, raw_text=sp.raw_text))

    if all_spans:
        all_spans[-1].end_sec = max(all_spans[-1].end_sec, audio_dur)
    return AlignmentOutput(
        spans=all_spans,
        method_used="per_act_vad",
        detail=f"分幕锁定 DP-VAD 对齐（{len(act_spans)} 幕锚定 · 命中 {total_snapped}/{total_internal} 处句间停顿）",
    )


def _spoken_units(text: str) -> float:
    """估算中英混排句子的近似口播音节权重（避免 DeepSeek/Claude/Gemini/Token 等英文词按字母数虚高 2.5 倍）。"""
    plain = strip_markers(text)
    if not plain:
        return 1.0
    units = 0.0
    for tok in re.findall(r"[A-Z]{2,}|[A-Za-z]+|\d+|[\u4e00-\u9fff]", plain):
        if tok.isdigit():
            units += len(tok) * 0.95
        elif tok.isupper() and len(tok) <= 5:
            # 逐字母读出的缩写（如 GPT / API / MoE / GPU）
            units += len(tok) * 0.85
        elif tok.isascii():
            # 普通英文词（如 Claude / Gemini / DeepSeek / Token）
            units += max(1.3, len(tok) * 0.42)
        else:
            units += 1.0
    # 句内逗号/顿号停顿权重
    units += len(re.findall(r"[，,、：:]", plain)) * 0.55
    return max(1.0, units)


def _line_weights(flat_lines: Sequence[Tuple[int, str]]) -> List[float]:
    weights: List[float] = []
    for _, raw_ln in flat_lines:
        ln_units = _spoken_units(raw_ln)
        tail_bonus = 1.6 if raw_ln and raw_ln[-1] in "。！？?!" else (0.9 if raw_ln and raw_ln[-1] in "；;，," else 0.5)
        weights.append(ln_units + tail_bonus)
    return weights


def align_lines_proportional(
    flat_lines: Sequence[Tuple[int, str]],
    audio_dur: float,
) -> List[AlignedLineSpan]:
    weights = _line_weights(flat_lines)
    tw = sum(weights) or 1.0
    cur_t = 0.08
    usable = max(0.8, audio_dur - 0.14)
    spans: List[AlignedLineSpan] = []
    for (s_idx, raw_ln), w in zip(flat_lines, weights):
        d = usable * (w / tw)
        spans.append(AlignedLineSpan(scene_index=s_idx, start_sec=cur_t, end_sec=cur_t + d, raw_text=raw_ln))
        cur_t += d
    if spans:
        spans[-1].end_sec = max(spans[-1].end_sec, audio_dur)
    return spans


# ---------------------------------------------------------------------
# 4. 统一对外调度入口
# ---------------------------------------------------------------------
def _align_with_stable_ts(flat_lines, audio_path, audio_dur):
    """Stabilize Chinese word boundaries, then align to the original marked script."""
    import stable_whisper  # type: ignore

    model_name = os.getenv("WHISPER_MODEL", "").strip() or "base"
    model = stable_whisper.load_model(model_name)
    result = model.transcribe(str(audio_path), language="zh", vad=True, word_timestamps=True)

    def field(obj, key):
        return obj.get(key) if isinstance(obj, dict) else getattr(obj, key, None)

    bounds = []
    for segment in field(result, "segments") or []:
        for word in field(segment, "words") or []:
            start, end = field(word, "start"), field(word, "end")
            text = field(word, "word")
            if (text and start is not None and end is not None
                    and 0 <= start < audio_dur and start < end <= audio_dur + .1):
                bounds.append(WordBound(float(start), min(float(end), audio_dur), text))
    # Allow very short Chinese scripts while retaining the legacy coverage guard on long ones.
    count = sum(len(clean_for_count(line)) for _, line in flat_lines)
    spans = align_script_lines_with_word_timestamps(
        flat_lines, bounds, audio_dur, min_line_dur=.05, min_chars=max(1, min(4, count))
    )
    if not spans:
        raise ValueError("词时间戳不足或未匹配到剧本")
    spans[-1].end_sec = audio_dur
    if any(not 0 <= s.start_sec < s.end_sec <= audio_dur for s in spans):
        raise ValueError("词时间戳越界")
    return AlignmentOutput(spans, "stable_ts", f"stable-ts 中文词级对齐（{model_name}，{len(bounds)} 词）")


def align_lines_to_audio(
    flat_lines: Sequence[Tuple[int, str]],
    audio_path: Path,
    audio_dur: float,
    native_bounds: Sequence[WordBound] = (),
    align_mode: str = "auto",
) -> AlignmentOutput:
    """
    根据 align_mode 智能选择最佳时间轴对齐策略：
    auto / native / whisper_api / whisper_local / stable_ts / vad / proportional
    """
    mode = (align_mode or "auto").lower().strip()
    full_prompt = " ".join(strip_markers(ln) for _, ln in flat_lines)

    # 1) 原生词边界（仅在 auto 或 native 模式启用）
    if mode in ("auto", "native") and len(native_bounds) >= 6:
        aligned = align_script_lines_with_word_timestamps(flat_lines, native_bounds, audio_dur)
        if aligned:
            return AlignmentOutput(spans=aligned, method_used="native_bounds", detail=f"原生词边界 DP 对齐（{len(native_bounds)} 词）")

    # 2) Optional local stable-ts never falls through to a remote provider.
    reload_env()
    fallback = ""
    if mode == "stable_ts":
        try:
            return _align_with_stable_ts(flat_lines, audio_path, audio_dur)
        except Exception as exc:
            missing = isinstance(exc, ModuleNotFoundError) and exc.name == "stable_whisper"
            reason = "未安装 stable_whisper" if missing else str(exc)
            fallback = f"stable_ts 不可用（{reason}），回退到 "

    # 远程 Whisper API 强制对齐
    has_whisper_api = bool(os.getenv("WHISPER_API_KEY", "").strip())
    if mode == "whisper_api" or (mode == "auto" and has_whisper_api):
        try:
            w_bounds = _transcribe_whisper_api(audio_path, prompt_hint=full_prompt)
            aligned = align_script_lines_with_word_timestamps(flat_lines, w_bounds, audio_dur)
            if aligned:
                return AlignmentOutput(spans=aligned, method_used="whisper_api", detail=f"Whisper API 强制对齐（{len(w_bounds)} 词）")
        except Exception as exc:
            if mode == "whisper_api":
                raise RuntimeError(f"Whisper API 强制对齐失败: {exc}") from exc

    # 3) 本地 faster-whisper 强制对齐
    if mode in ("whisper_local", "auto"):
        try:
            w_bounds = _transcribe_whisper_local(audio_path, prompt_hint=full_prompt)
            aligned = align_script_lines_with_word_timestamps(flat_lines, w_bounds, audio_dur)
            if aligned:
                return AlignmentOutput(spans=aligned, method_used="whisper_local", detail=f"本地 faster-whisper 强制对齐（{len(w_bounds)} 词）")
        except Exception as exc:
            if mode == "whisper_local":
                raise RuntimeError(f"本地 faster-whisper 强制对齐失败: {exc}") from exc

    # 4) 零依赖纯 NumPy VAD 静音气口吸附对齐
    if mode in ("auto", "vad", "stable_ts"):
        try:
            samples = decode_mono_pcm(audio_path, sample_rate=16000)
            spans, snapped = align_lines_with_numpy_vad(flat_lines, samples, audio_dur, sample_rate=16000)
            if spans:
                return AlignmentOutput(
                    spans=spans,
                    method_used="numpy_vad",
                    detail=f"{fallback}NumPy VAD 气口吸附对齐（命中 {snapped}/{max(0, len(flat_lines) - 1)} 处停顿）",
                )
        except Exception:
            if mode == "vad":
                raise

    # 5) 最终保底：字数权重分配
    return AlignmentOutput(
        spans=align_lines_proportional(flat_lines, audio_dur),
        method_used="proportional",
        detail=f"{fallback}字数与标点停顿权重估算",
    )
