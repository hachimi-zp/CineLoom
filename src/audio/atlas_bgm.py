"""CineLoom V11 四乐章极简科技科普 BGM 合成器（112 BPM · 纯 NumPy 48kHz 立体声）。

贴合《AI 混战 1000 天》式 Apple/瑞士极简纪录片听感：
- Act 1（开钩）：清透玻璃钟琴琶音 + 轻暖大九和弦底垫；
- Act 2（铺陈）：叠加柔和脉冲拨弦与八分音符微低音；
- Act 3（高潮）：切入紧致低通底鼓 + 轻擦节奏 + 高八度钟琴闪光；
- Act 4（尾声）：退去鼓点回归辽阔暖和弦再现并平滑淡出。
"""

from __future__ import annotations

import wave
from pathlib import Path
from typing import Sequence

import numpy as np


def _midi_hz(midi: float) -> float:
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


def _resolve_movement_bounds(total_dur: float, scene_boundaries: Sequence[float] | None) -> tuple[float, float, float]:
    """根据分幕边界或总时长划分 4 乐章切点 (b1, b2, b3)。"""
    d = max(4.0, float(total_dur))
    default = (d * 0.22, d * 0.50, d * 0.80)
    if not scene_boundaries:
        return default
    clean = sorted({float(x) for x in scene_boundaries if 0.5 < float(x) < d - 0.5})
    if len(clean) < 3:
        return default

    def _nearest(target: float) -> float:
        return min(clean, key=lambda x: abs(x - target))

    b1, b2, b3 = _nearest(default[0]), _nearest(default[1]), _nearest(default[2])
    if b1 < b2 < b3:
        return (b1, b2, b3)
    return default


def synth_atlas_documentary_bgm(
    out_wav: Path,
    total_dur: float,
    scene_boundaries: Sequence[float] | None = None,
    bpm: float = 112.0,
    sr: int = 48000,
) -> Path:
    """合成 48kHz 立体声四乐章极简科技纪录片 BGM 并写入 out_wav。"""
    dur = max(3.0, float(total_dur))
    n = int(round(dur * sr))
    t = np.arange(n, dtype=np.float32) / float(sr)
    b1, b2, b3 = _resolve_movement_bounds(dur, scene_boundaries)

    beat_sec = 60.0 / max(60.0, min(160.0, float(bpm)))
    bar_sec = beat_sec * 4.0
    eighth_sec = beat_sec * 0.5

    # 平滑乐章包络（避免切点突兀，保留清晰段落感）
    def _ramp(x: np.ndarray, edge: float, width: float = 0.8) -> np.ndarray:
        return np.clip((x - edge) / max(0.05, width), 0.0, 1.0).astype(np.float32)

    w_act2 = _ramp(t, b1, 0.9) * (1.0 - _ramp(t, b3, 1.1))
    w_act3 = _ramp(t, b2, 0.7) * (1.0 - _ramp(t, b3, 0.9))
    w_act4 = _ramp(t, b3, 1.0)

    # D 大调 / B 小调极简科技四和弦进行：Dmaj9 -> Bm9 -> Gmaj7 -> Asus4
    chords_midi = [
        (50, 57, 61, 64, 66),  # Dmaj9
        (47, 54, 59, 61, 66),  # Bm9
        (43, 50, 54, 59, 62),  # Gmaj7
        (45, 52, 57, 62, 64),  # Asus4
    ]
    bar_idx = (t / bar_sec).astype(np.int32)
    chord_slot = bar_idx % len(chords_midi)
    bar_phase = (t % bar_sec) / bar_sec

    left = np.zeros(n, dtype=np.float32)
    right = np.zeros(n, dtype=np.float32)

    # 1) 柔和温暖和弦底垫（全片铺底，第 4 乐章微增光泽）
    pad_gain = 0.14 + 0.05 * w_act4
    bar_swell = (0.78 + 0.22 * np.sin(np.pi * bar_phase)).astype(np.float32)
    for c_i, notes in enumerate(chords_midi):
        mask = (chord_slot == c_i).astype(np.float32)
        if not np.any(mask):
            continue
        pad_l = np.zeros(n, dtype=np.float32)
        pad_r = np.zeros(n, dtype=np.float32)
        for ni, midi in enumerate(notes):
            f = _midi_hz(midi)
            detune = 1.0 + (0.0022 if ni % 2 == 0 else -0.0022)
            s_l = np.sin(2.0 * np.pi * f * t, dtype=np.float32)
            s_r = np.sin(2.0 * np.pi * f * detune * t + 0.4, dtype=np.float32)
            amp = 0.26 if ni == 0 else 0.18
            pad_l += amp * s_l
            pad_r += amp * s_r
        left += mask * pad_l * bar_swell * pad_gain
        right += mask * pad_r * bar_swell * pad_gain

    # 2) 清透玻璃钟琴八分音符琶音（左右声道微摆，贯穿 Act 1–4）
    step_idx = (t / eighth_sec).astype(np.int32)
    step_t = (t - step_idx * eighth_sec).astype(np.float32)
    arp_env = np.exp(-step_t * 7.8) * np.minimum(1.0, step_t / 0.006)
    arp_pattern = [2, 3, 4, 3, 1, 4, 3, 2]
    arp_level = (0.16 + 0.05 * w_act3 + 0.04 * w_act4).astype(np.float32)
    for c_i, notes in enumerate(chords_midi):
        c_mask = chord_slot == c_i
        if not np.any(c_mask):
            continue
        for pat_pos, note_idx in enumerate(arp_pattern):
            m = c_mask & ((step_idx % 8) == pat_pos)
            if not np.any(m):
                continue
            midi_val = notes[note_idx] + (12 if pat_pos in (2, 5) else 0)
            f = _midi_hz(midi_val)
            tone = (
                0.78 * np.sin(2.0 * np.pi * f * t[m], dtype=np.float32)
                + 0.22 * np.sin(2.0 * np.pi * f * 2.0 * t[m], dtype=np.float32) * np.exp(-step_t[m] * 14.0)
            )
            sig = tone * arp_env[m] * arp_level[m]
            pan = 0.38 if (pat_pos % 2 == 0) else 0.62
            left[m] += sig * (1.0 - pan) * 1.4
            right[m] += sig * pan * 1.4

    # 3) Act 2 & Act 3：脉冲低音拨弦（柔和深沉，支撑节奏推进）
    bass_weight = np.clip(w_act2 + w_act3, 0.0, 1.0)
    if np.any(bass_weight > 0.01):
        bass_env = np.exp(-step_t * 8.5) * np.minimum(1.0, step_t / 0.005)
        accent_pat = np.where((step_idx % 4) == 0, 1.0, 0.62).astype(np.float32)
        for c_i, notes in enumerate(chords_midi):
            m = (chord_slot == c_i) & (bass_weight > 0.01)
            if not np.any(m):
                continue
            f = _midi_hz(notes[0] - 12)
            sub = (
                0.82 * np.sin(2.0 * np.pi * f * t[m], dtype=np.float32)
                + 0.18 * np.sin(2.0 * np.pi * f * 2.0 * t[m], dtype=np.float32)
            )
            sig = sub * bass_env[m] * accent_pat[m] * bass_weight[m] * 0.24
            left[m] += sig
            right[m] += sig

    # 4) Act 3 高潮段：紧致低通四拍底鼓 + 轻柔脉冲沙锤（保持高级克制，不吵人声）
    if np.any(w_act3 > 0.01):
        beat_t = (t % beat_sec).astype(np.float32)
        kick_freq = 48.0 + 78.0 * np.exp(-beat_t * 36.0)
        kick_phase = 2.0 * np.pi * (48.0 * beat_t + (78.0 / 36.0) * (1.0 - np.exp(-beat_t * 36.0)))
        kick = np.sin(kick_phase, dtype=np.float32) * np.exp(-beat_t * 14.0) * w_act3 * 0.24
        left += kick
        right += kick

        rng = np.random.default_rng(112026)
        noise = rng.standard_normal(n).astype(np.float32)
        # 简单一阶高通取轻柔刷片质感
        hp = np.empty_like(noise)
        hp[0] = noise[0]
        hp[1:] = noise[1:] - 0.88 * noise[:-1]
        off_beat = ((step_idx % 2) == 1).astype(np.float32)
        hat_env = np.exp(-step_t * 42.0) * off_beat
        hat = hp * hat_env * w_act3 * 0.032
        left += hat * 0.85
        right += hat * 1.15

    # 首尾平滑淡入淡出 + 软限幅归一化至 -2.5 dB
    fade_in = min(n // 4, int(round(sr * 0.45)))
    fade_out = min(n // 3, int(round(sr * 1.40)))
    if fade_in > 1:
        fi = np.linspace(0.0, 1.0, fade_in, dtype=np.float32)
        left[:fade_in] *= fi
        right[:fade_in] *= fi
    if fade_out > 1:
        fo = np.linspace(1.0, 0.0, fade_out, dtype=np.float32) ** 1.4
        left[-fade_out:] *= fo
        right[-fade_out:] *= fo

    peak = float(max(np.max(np.abs(left)), np.max(np.abs(right)), 1e-6))
    gain = min(1.8, 0.74 / peak)
    left = np.tanh(left * gain) * 0.92
    right = np.tanh(right * gain) * 0.92

    stereo = np.stack([left, right], axis=1)
    pcm16 = (np.clip(stereo, -0.99, 0.99) * 32767.0).astype("<i2")
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm16.tobytes())
    return out_wav
