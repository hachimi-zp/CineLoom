"""CineLoom V8.0 BGM 节拍检测与高燃卡拍电子音景引擎（Beat-Sync Engine）。

功能：
  1. `detect_audio_beats(audio_path)`：零外部重依赖（仅 NumPy + 内置 FFmpeg），对任意用户上传的 MP3/WAV
     BGM 自动提取能量突变包络（Onset Flux）、估算 BPM，并生成精准的拍点与小节时间戳列表；
  2. `synth_pv_electronic_bgm(out_wav, ...)`：当未提供外置 BGM 时，按精确 BPM 合成一首可直接用于
     无旁白快剪 OP/PV 的旋律电子音景（温柔钢琴铺垫 → 紧张升压滚鼓 → 4/4 强鼓点侧链泵感 Drop），
     确保切镜、转场、数学家连拍与刀锋斜切 100% 锁定毫秒级鼓点！
  3. `build_beat_aligned_timeline(...)`：将剧本中以 `beats`（拍数）或 `duration_sec` 声明的分幕直接
     吸附到真实 BGM 节拍网格上。
"""

from __future__ import annotations

import math
import subprocess
import wave
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

import imageio_ffmpeg
import numpy as np


def _decode_audio_mono(audio_path: Path, sr: int = 22050) -> np.ndarray:
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    res = subprocess.run(
        [ff, "-v", "error", "-i", str(audio_path), "-ac", "1", "-ar", str(sr), "-f", "s16le", "pipe:1"],
        capture_output=True,
        check=True,
    )
    if not res.stdout:
        return np.zeros(sr, dtype=np.float32)
    return np.frombuffer(res.stdout, dtype=np.int16).astype(np.float32) / 32768.0


def _recommend_windows(y, sr, beats, period, target):
    """Slide a one-second RMS window every 100 ms. Beat zero is the inferred downbeat."""
    if len(beats) <= 9 or target <= period * 8:
        return []
    hop = max(1, sr // 10)
    # Prefix sums of short blocks avoid a second full-length float64 audio buffer.
    blocks = np.add.reduceat(y * y, np.arange(0, len(y), hop), dtype=np.float64)
    sums = np.r_[0., np.cumsum(blocks)]
    rms = np.sqrt(np.maximum(0., sums[10:] - sums[:-10]) / (10 * hop))
    times = np.arange(len(rms)) * hop / sr
    count = min(len(beats) - 1, max(9, round(min(target, len(y) / sr) / period)))
    ranked = []
    for i in range(0, len(beats) - count, 4):
        start, drop, end = beats[i], beats[i + 8], beats[i + count]
        before, after = np.interp([drop - 1, drop], times, rms)
        jump = float(after - before)
        lo, hi = np.searchsorted(times, [start, end - 1])
        energy = float(rms[lo:max(lo + 1, hi)].mean())
        ranked.append((jump + .35 * energy, {
            "bgm_start": start, "drop_time": drop, "end_time": end,
            "avg_energy": round(energy, 6), "drop_jump": round(jump, 6),
            "suggested_beats": count,
        }))
    ranked.sort(key=lambda pair: pair[0], reverse=True)
    return [window for _, window in ranked[:3]]


def detect_audio_beats(
    audio_path: Path,
    target_duration_sec: float = 35.0,
    *,
    sr: int = 22050,
    min_bpm: float = 84.0,
    max_bpm: float = 156.0,
) -> Dict[str, Any]:
    """从任意本地 BGM 音频中自动估算 BPM 并提取节拍网格（纯 NumPy + FFmpeg，零 librosa 依赖）。"""
    if not math.isfinite(target_duration_sec) or target_duration_sec <= 0:
        raise ValueError("target_duration_sec 必须是正有限秒数")
    src = Path(audio_path).resolve()
    if not src.exists():
        raise FileNotFoundError(f"找不到 BGM 音频文件: {src}")

    y = _decode_audio_mono(src, sr=sr)
    dur = float(len(y)) / float(sr)
    if len(y) < sr:
        return {"bpm": 120.0, "beat_period": .5, "beat_times": [t for t in (0., .5) if t < dur],
                "bar_times": [0.0], "duration_sec": round(dur, 3), "recommended_windows": []}

    hop = 512
    win = 1024
    n_frames = max(1, (len(y) - win) // hop + 1)
    hann = np.hanning(win).astype(np.float32)

    # 计算低频+全频对数频谱通量（对鼓点 Kick/Snare 极为敏感）
    flux = np.zeros(n_frames, dtype=np.float32)
    prev_mag = np.zeros(win // 2 + 1, dtype=np.float32)
    for i in range(n_frames):
        seg = y[i * hop : i * hop + win]
        if len(seg) < win:
            break
        mag = np.log1p(np.abs(np.fft.rfft(seg * hann)) * 8.0)
        diff = np.maximum(0.0, mag - prev_mag)
        # 略微加权低中频（Kick & Snare 区域 40Hz..3500Hz）
        flux[i] = float(np.mean(diff[: min(len(diff), 180)]))
        prev_mag = mag

    # 去局部均值得到纯净 onset 尖峰
    k = 15
    smooth = np.convolve(flux, np.ones(k, dtype=np.float32) / k, mode="same")
    onset = np.maximum(0.0, flux - smooth * 0.92)
    peak_max = float(np.max(onset)) or 1.0
    onset /= peak_max

    frame_dt = hop / float(sr)
    lag_min = max(4, int(round((60.0 / max_bpm) / frame_dt)))
    lag_max = min(len(onset) // 2, int(round((60.0 / min_bpm) / frame_dt)))

    best_lag = max(lag_min, int(round((60.0 / 120.0) / frame_dt)))
    if lag_max > lag_min + 2:
        ac = np.correlate(onset, onset, mode="full")[len(onset) - 1 :]
        # 温和偏好常见电子/OP 区间（105~138 BPM）避免倍频/半频误判
        scores = np.zeros(lag_max - lag_min + 1, dtype=np.float64)
        for idx, lag in enumerate(range(lag_min, lag_max + 1)):
            bpm_cand = 60.0 / (lag * frame_dt)
            prior = math.exp(-0.5 * ((bpm_cand - 122.0) / 22.0) ** 2)
            scores[idx] = float(ac[lag]) * (0.7 + 0.3 * prior)
        best_lag = lag_min + int(np.argmax(scores))

    beat_period = best_lag * frame_dt
    # Refine over 16 beats to limit accumulated hop rounding error on long tracks.
    if lag_max > lag_min + 2 and len(onset) > 32 * best_lag:
        center = 16 * best_lag
        region = ac[center - 8:center + 9]
        if region.max() > 0:
            beat_period = (center - 8 + int(region.argmax())) * frame_dt / 16
    bpm = round(60.0 / max(0.25, beat_period), 2)

    # 相位对齐：搜索最佳起始偏移使理论拍点落点能量之和最大
    best_phase = 0.0
    best_energy = -1.0
    for step in range(best_lag):
        ph = step * frame_dt
        e = 0.0
        t_cur = ph
        while t_cur < dur:
            fi = min(len(onset) - 1, int(round(t_cur / frame_dt)))
            e += float(onset[fi])
            t_cur += beat_period
        if e > best_energy:
            best_energy = e
            best_phase = ph

    # 生成拍点并做 ±35ms 局部真实鼓点吸附
    beat_times: List[float] = []
    # The FFT timestamp is the left edge of the analysis window. A kick near
    # zero may therefore wrap to the very end of the phase search.
    t_cur = best_phase - beat_period if best_phase + win / sr + frame_dt >= beat_period else best_phase
    snap_r = max(1, int(round(0.035 / frame_dt)))
    while t_cur + win / (2 * sr) < dur:
        fi = min(len(onset) - 1, int(round(t_cur / frame_dt)))
        fi = max(0, fi)
        lo = max(0, fi - snap_r)
        hi = min(len(onset), fi + snap_r + 1)
        loc_best = lo + int(np.argmax(onset[lo:hi]))
        snapped = loc_best * frame_dt if onset[loc_best] > 0.22 else t_cur
        stamp = max(0., float(snapped) + win / (2 * sr))
        if stamp < dur:
            beat_times.append(round(stamp, 4))
        t_cur += beat_period

    bar_times = [beat_times[i] for i in range(0, len(beat_times), 4)]
    return {
        "bpm": bpm,
        "beat_period": round(beat_period, 4),
        "beat_times": beat_times,
        "bar_times": bar_times,
        "recommended_windows": _recommend_windows(y, sr, beat_times, beat_period, target_duration_sec),
        "duration_sec": round(dur, 3),
    }


def _midi_to_hz(midi: float) -> float:
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


def _soft_stereo_reverb(l: np.ndarray, r: np.ndarray, sr: int, wet: float = 0.28) -> Tuple[np.ndarray, np.ndarray]:
    ol = l.copy()
    or_ = r.copy()
    for d_ms, gain in ((27, 0.34), (51, 0.26), (83, 0.20), (127, 0.14), (179, 0.09)):
        d = int(sr * d_ms / 1000.0)
        if d < len(l):
            ol[d:] += r[:-d] * gain * wet
            or_[d:] += l[:-d] * gain * wet
    return ol, or_


def _one_pole_lowpass(sig: np.ndarray, cutoff_hz: float, sr: int) -> np.ndarray:
    """快速一阶低通（向量化分段近似：用 FFT 频域平滑滚降，比 Python 循环快 100x）。"""
    n = len(sig)
    spec = np.fft.rfft(sig)
    freqs = np.fft.rfftfreq(n, 1.0 / sr)
    filt = 1.0 / np.sqrt(1.0 + (freqs / max(40.0, cutoff_hz)) ** 4)
    return np.fft.irfft(spec * filt, n=n).astype(np.float64)


def synth_pv_electronic_bgm(
    out_wav: Path,
    *,
    bpm: float = 124.0,
    total_dur: float = 31.0,
    drop_beat: int = 32,
    sr: int = 48000,
) -> Dict[str, Any]:
    """合成一首高燃旋律电音/动漫 OP 级无版权卡拍 BGM（48kHz 立体声 WAV）。

    结构设计（默认 124 BPM，1 拍 = 0.4839s，1 小节 4 拍 = 1.9355s）：
      - Beat 0..19  (0.0s..9.7s)   : 深夜星海钢琴 + 温暖铺底弦乐 + 细腻高音钟琴
      - Beat 20..30 (9.7s..14.5s)  : 史诗脉冲推进 + 渐强滚鼓 + 气流上升扫频
      - Beat 30..32 (14.5s..15.5s) : 屏息静默半拍（衬托“167 年，无人登顶。”）+ 重击落拍！
      - Beat 32..64 (15.5s..31.0s) : 4/4 强力 Kick + Snare + 侧链泵感立体声和弦 + 抓耳主旋律 Lead！
    """
    beat_sec = 60.0 / float(bpm)
    n_samples = int(round(total_dur * sr))
    t = np.arange(n_samples, dtype=np.float64) / float(sr)
    rng = np.random.default_rng(20260710)

    out_l = np.zeros(n_samples, dtype=np.float64)
    out_r = np.zeros(n_samples, dtype=np.float64)

    # 情感小调流行和弦进行（Dm - Bb - C - Am，每小节 4 拍）
    chords = [
        (50, [50, 57, 62, 65, 69]),  # Dm9
        (46, [46, 53, 58, 62, 65]),  # BbMaj7
        (48, [48, 55, 60, 64, 67]),  # C
        (45, [45, 52, 57, 60, 64]),  # Am7
    ]
    drop_sec = drop_beat * beat_sec
    break_start = max(0.0, (drop_beat - 2.0) * beat_sec)

    # 1) 温暖立体声合成铺底（Pad）+ 侧链泵感包络
    pad_l = np.zeros(n_samples, dtype=np.float64)
    pad_r = np.zeros(n_samples, dtype=np.float64)
    bass = np.zeros(n_samples, dtype=np.float64)
    n_bars = int(math.ceil(total_dur / (4.0 * beat_sec)))

    for bar in range(n_bars):
        b_st = bar * 4.0 * beat_sec
        b_ed = min(total_dur, (bar + 1) * 4.0 * beat_sec)
        i0 = int(round(b_st * sr))
        i1 = min(n_samples, int(round(b_ed * sr)))
        if i1 <= i0:
            continue
        tb = t[i0:i1] - b_st
        seg_dur = (i1 - i0) / float(sr)
        env = np.minimum(1.0, tb / 0.08) * np.minimum(1.0, (seg_dur - tb) / 0.08)

        root_m, notes = chords[bar % len(chords)]
        # 温暖双失谐 Saw/Tri 和弦
        ch_l = np.zeros(i1 - i0, dtype=np.float64)
        ch_r = np.zeros(i1 - i0, dtype=np.float64)
        for ni, m in enumerate(notes):
            f = _midi_to_hz(m)
            # 轻度谐波丰富音色（1 + 2 + 3 次谐波，温暖不刺耳）
            s1 = np.sin(2 * np.pi * f * 1.002 * tb) + 0.34 * np.sin(2 * np.pi * f * 2.004 * tb) + 0.14 * np.sin(2 * np.pi * f * 3.001 * tb)
            s2 = np.sin(2 * np.pi * f * 0.998 * tb) + 0.34 * np.sin(2 * np.pi * f * 1.996 * tb) + 0.14 * np.sin(2 * np.pi * f * 2.999 * tb)
            w_n = 0.22 if ni < 3 else 0.15
            ch_l += s1 * w_n
            ch_r += s2 * w_n
        pad_l[i0:i1] += ch_l * env
        pad_r[i0:i1] += ch_r * env

        # 深沉子低音（Sub Bass，Drop 后加八度弹性）
        fb = _midi_to_hz(root_m - 12)
        b_sig = np.sin(2 * np.pi * fb * tb) * 0.72 + np.sin(2 * np.pi * fb * 2.0 * tb) * 0.28
        bass[i0:i1] += b_sig * env

    # 按章节动态塑造 Pad 亮度与电平（开场柔暖，Drop 后宏大爆发，Break 处屏息）
    pad_warm_l = _one_pole_lowpass(pad_l, 950.0, sr)
    pad_warm_r = _one_pole_lowpass(pad_r, 950.0, sr)
    pad_bright_l = _one_pole_lowpass(pad_l, 3400.0, sr)
    pad_bright_r = _one_pole_lowpass(pad_r, 3400.0, sr)

    in_drop = t >= drop_sec
    in_break = (t >= break_start) & (t < drop_sec)
    # 侧链泵感包络（Drop 后每拍紧致呼吸）
    beat_phase = ((t - drop_sec) % beat_sec) / beat_sec
    sidechain = np.where(in_drop, 0.28 + 0.72 * (1.0 - np.exp(-beat_phase * 5.2)), 1.0)
    break_duck = np.where(in_break, 0.14, 1.0)

    out_l += np.where(in_drop, pad_bright_l * 0.34, pad_warm_l * 0.20) * sidechain * break_duck
    out_r += np.where(in_drop, pad_bright_r * 0.34, pad_warm_r * 0.20) * sidechain * break_duck
    out_l += bass * np.where(in_drop, 0.34, np.where(t >= 10.0 * beat_sec, 0.16, 0.10)) * sidechain * break_duck
    out_r += bass * np.where(in_drop, 0.34, np.where(t >= 10.0 * beat_sec, 0.16, 0.10)) * sidechain * break_duck

    # 2) 晶莹钢琴/Pluck 琶音与 Drop 主旋律 Hook
    arp_pattern = [0, 2, 3, 4, 2, 3, 4, 3]
    lead_melody_notes = [
        # 16 个半拍旋律（2 小节一循环，朗朗上口的燃系小调旋律！）
        (0.0, 74, 1.4), (1.5, 77, 0.5), (2.0, 76, 1.0), (3.0, 74, 1.0),
        (4.0, 72, 1.4), (5.5, 74, 0.5), (6.0, 69, 1.8),
        (8.0, 72, 1.4), (9.5, 74, 0.5), (10.0, 76, 1.0), (11.0, 79, 1.0),
        (12.0, 77, 1.4), (13.5, 76, 0.5), (14.0, 74, 1.8),
    ]

    def _add_pluck(start_s: float, midi: float, dur_beats: float, amp: float, pan: float = 0.0, bright: bool = False):
        i0 = int(round(start_s * sr))
        dur_s = min(total_dur - start_s, dur_beats * beat_sec + 0.12)
        if dur_s <= 0.02 or i0 >= n_samples:
            return
        m_len = min(n_samples - i0, int(round(dur_s * sr)))
        tt = np.arange(m_len, dtype=np.float64) / float(sr)
        f = _midi_to_hz(midi)
        env = np.minimum(1.0, tt / 0.006) * np.exp(-tt * (3.6 if not bright else 2.9))
        sig = (
            np.sin(2 * np.pi * f * tt)
            + (0.45 if bright else 0.24) * np.sin(2 * np.pi * f * 2.0 * tt) * np.exp(-tt * 5.0)
            + (0.22 if bright else 0.08) * np.sin(2 * np.pi * f * 3.0 * tt) * np.exp(-tt * 9.0)
        ) * env * amp
        gl = math.cos((pan + 1.0) * math.pi * 0.25)
        gr = math.sin((pan + 1.0) * math.pi * 0.25)
        out_l[i0 : i0 + m_len] += sig * gl
        out_r[i0 : i0 + m_len] += sig * gr

    total_eighths = int(total_dur / (beat_sec * 0.5))
    for ei in range(total_eighths):
        et = ei * beat_sec * 0.5
        if break_start <= et < drop_sec - 0.02:
            continue
        bar = ei // 8
        _, notes = chords[bar % len(chords)]
        m_note = notes[arp_pattern[ei % len(arp_pattern)] % len(notes)] + (12 if et >= drop_sec else 0)
        pan = -0.35 if (ei % 2 == 0) else 0.35
        amp = 0.13 if et < drop_sec else 0.16
        _add_pluck(et, m_note, 0.55, amp, pan=pan, bright=(et >= drop_sec))

    # Drop 段叠加明亮主旋律 Hook（抓耳动感！）
    n_drop_cycles = int(math.ceil((total_dur - drop_sec) / (16.0 * beat_sec)))
    for cyc in range(max(0, n_drop_cycles)):
        base_t = drop_sec + cyc * 16.0 * beat_sec
        for b_off, midi_n, dur_b in lead_melody_notes:
            nt = base_t + b_off * beat_sec
            if nt < total_dur - 0.15:
                _add_pluck(nt, midi_n, dur_b, 0.24, pan=0.08 * math.sin(b_off), bright=True)

    # 3) 精准鼓组（Kick / Clap-Snare / Hi-Hat / Riser Sweep）
    def _add_kick(start_s: float, amp: float = 0.72):
        i0 = int(round(start_s * sr))
        m_len = min(n_samples - i0, int(0.32 * sr))
        if m_len <= 16 or i0 < 0 or i0 >= n_samples:
            return
        tt = np.arange(m_len, dtype=np.float64) / float(sr)
        freq = 46.0 + 128.0 * np.exp(-tt * 28.0)
        phase = 2.0 * np.pi * np.cumsum(freq) / float(sr)
        body = np.sin(phase) * np.exp(-tt * 10.5)
        click = rng.normal(0.0, 1.0, m_len) * np.exp(-tt * 120.0) * 0.22
        k_sig = (body + click) * np.minimum(1.0, tt / 0.002) * amp
        out_l[i0 : i0 + m_len] += k_sig
        out_r[i0 : i0 + m_len] += k_sig

    def _add_clap_snare(start_s: float, amp: float = 0.34):
        i0 = int(round(start_s * sr))
        m_len = min(n_samples - i0, int(0.22 * sr))
        if m_len <= 16 or i0 < 0 or i0 >= n_samples:
            return
        tt = np.arange(m_len, dtype=np.float64) / float(sr)
        noise = rng.normal(0.0, 1.0, m_len)
        # 多重拍手微延迟 + 200Hz 鼓腔体
        snap = noise * (np.exp(-tt * 24.0) + 0.45 * np.exp(-np.maximum(0.0, tt - 0.011) * 32.0))
        tone = np.sin(2 * np.pi * 195.0 * tt) * np.exp(-tt * 28.0) * 0.45
        sig = (snap * 0.65 + tone) * amp
        out_l[i0 : i0 + m_len] += sig * 0.96
        out_r[i0 : i0 + m_len] += sig * 1.04

    def _add_hihat(start_s: float, amp: float = 0.11, open_hat: bool = False):
        i0 = int(round(start_s * sr))
        m_len = min(n_samples - i0, int((0.14 if open_hat else 0.045) * sr))
        if m_len <= 8 or i0 < 0 or i0 >= n_samples:
            return
        tt = np.arange(m_len, dtype=np.float64) / float(sr)
        noise = rng.normal(0.0, 1.0, m_len)
        # 高通差分突出清脆高频金属声
        hp = np.diff(noise, prepend=0.0)
        sig = hp * np.exp(-tt * (22.0 if open_hat else 78.0)) * amp
        out_l[i0 : i0 + m_len] += sig * 0.85
        out_r[i0 : i0 + m_len] += sig * 1.15

    total_beats = int(math.ceil(total_dur / beat_sec))
    beat_times: List[float] = []
    for b in range(total_beats):
        bt = b * beat_sec
        if bt >= total_dur:
            break
        beat_times.append(round(bt, 4))

        if 20 <= b < drop_beat - 2:
            # 紧张推进段：轻底鼓 + 递增滚鼓
            _add_kick(bt, amp=0.34)
            if b >= drop_beat - 6:
                _add_clap_snare(bt, amp=0.18 + 0.03 * (b - (drop_beat - 6)))
                _add_clap_snare(bt + beat_sec * 0.5, amp=0.16 + 0.03 * (b - (drop_beat - 6)))
        elif b >= drop_beat:
            # 高燃 Drop 段：完整 4/4 电音鼓组！
            _add_kick(bt, amp=0.72)
            if (b - drop_beat) % 2 == 1:
                _add_clap_snare(bt, amp=0.36)
            _add_hihat(bt + beat_sec * 0.5, amp=0.12, open_hat=True)
            _add_hihat(bt + beat_sec * 0.25, amp=0.06, open_hat=False)
            _add_hihat(bt + beat_sec * 0.75, amp=0.06, open_hat=False)

    # Drop 前 1.8 秒气流上升 Sweep + Drop 瞬间大 Crash
    sweep_i0 = max(0, int(round((drop_sec - 2.2) * sr)))
    sweep_i1 = min(n_samples, int(round(drop_sec * sr)))
    if sweep_i1 > sweep_i0:
        sw_n = sweep_i1 - sweep_i0
        u = np.linspace(0.0, 1.0, sw_n)
        sw_noise = rng.normal(0.0, 1.0, sw_n)
        sw_sig = sw_noise * (u ** 2.4) * 0.16
        out_l[sweep_i0:sweep_i1] += sw_sig
        out_r[sweep_i0:sweep_i1] += sw_sig

    crash_i0 = int(round(drop_sec * sr))
    crash_len = min(n_samples - crash_i0, int(1.6 * sr))
    if crash_len > 64:
        ct = np.arange(crash_len, dtype=np.float64) / float(sr)
        cn = np.diff(rng.normal(0.0, 1.0, crash_len), prepend=0.0) * np.exp(-ct * 2.4) * 0.22
        out_l[crash_i0 : crash_i0 + crash_len] += cn
        out_r[crash_i0 : crash_i0 + crash_len] += np.roll(cn, 9)

    # 立体声空间混响 + 柔和限幅 + 头尾淡入淡出
    out_l, out_r = _soft_stereo_reverb(out_l, out_r, sr, wet=0.22)
    fade_in = np.minimum(1.0, t / 0.35)
    fade_out = np.minimum(1.0, np.maximum(0.0, (total_dur - t) / 0.85))
    env_master = fade_in * fade_out
    out_l = np.tanh(out_l * env_master * 1.08) * 0.88
    out_r = np.tanh(out_r * env_master * 1.08) * 0.88

    interleaved = np.empty((n_samples, 2), dtype=np.int16)
    interleaved[:, 0] = np.clip(np.round(out_l * 32767.0), -32768, 32767).astype(np.int16)
    interleaved[:, 1] = np.clip(np.round(out_r * 32767.0), -32768, 32767).astype(np.int16)

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(interleaved.tobytes())

    bar_times = [beat_times[i] for i in range(0, len(beat_times), 4)]
    return {
        "wav_path": str(out_wav.resolve()),
        "bpm": bpm,
        "beat_period": round(beat_sec, 4),
        "drop_sec": round(drop_sec, 4),
        "beat_times": beat_times,
        "bar_times": bar_times,
        "duration_sec": round(total_dur, 3),
    }


def resolve_beat_scene_durations(
    scenes_cfg: Sequence[Dict[str, Any]],
    beat_period: float,
) -> List[float]:
    """将剧本中以 `beats` 声明的分幕时长换算为精确秒数（若未设 `beats` 则沿用 `duration_sec`）。"""
    durs: List[float] = []
    for sc in scenes_cfg:
        if sc.get("beats") is not None:
            durs.append(max(0.35, float(sc["beats"]) * float(beat_period)))
        else:
            durs.append(max(0.5, float(sc.get("duration_sec") or 4.0)))
    return durs
