"""CineLoom 情绪标签驱动的电影音景合成器（纯 NumPy 立体声混响）与自定义 BGM 管理。

彻底解耦具体 scene_id：
- 按每幕的 `mood`（dark / melancholy / tense / climax / calm）平滑过渡和弦与钢琴琶音；
- 按每幕的 `ambience`（["rain"] / ["wind"]）自动淡入淡出环境音；
- 自动在年份/里程碑切换点打入清脆的机械翻页双响咔哒声；
- 同时向下兼容经典 V4 剧本（根据旧 scene_id 自动推断 mood 与 ambience）。
"""

from __future__ import annotations

import math
import subprocess
import wave
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

import imageio_ffmpeg
import numpy as np

from ..config import BGM_DIR


def _stereo_reverb(sig_l: np.ndarray, sig_r: np.ndarray, sr: int, mix: float = 0.36) -> Tuple[np.ndarray, np.ndarray]:
    out_l = sig_l.copy()
    out_r = sig_r.copy()
    for d_ms, g in ((29, 0.36), (53, 0.29), (87, 0.22), (131, 0.16), (189, 0.11)):
        d = int(sr * d_ms / 1000.0)
        if d < len(sig_l):
            out_l[d:] += sig_r[:-d] * g * mix
            out_r[d:] += sig_l[:-d] * g * mix
    return out_l, out_r


def _infer_scene_mood(scene: Any) -> str:
    explicit = str(getattr(scene, "mood", "") or "").strip().lower()
    if explicit:
        return explicit
    sid = str(getattr(scene, "scene_id", "") or "")
    if sid in ("sunset_to_stars_epic", "starlight_outro"):
        return "climax"
    if sid in ("four_lanterns_loss",):
        return "tense"
    if sid in ("rainy_river_boat", "study_rain_lamp"):
        return "melancholy"
    return "dark"


def _infer_scene_ambience(scene: Any) -> List[str]:
    explicit = getattr(scene, "ambience", None)
    if isinstance(explicit, list) and explicit:
        return [str(x).lower() for x in explicit]
    # 也从半程序化混合场景的 particles 中自动识别雨/风氛围
    comp = getattr(scene, "composition", None) or {}
    inferred: List[str] = []
    for pt in comp.get("particles") or []:
        ptype = str(pt.get("type", "")).lower()
        if ptype == "rain":
            inferred.append("rain")
        elif ptype in ("bamboo_leaves", "petals", "snow"):
            inferred.append("wind")
    if inferred:
        return list(dict.fromkeys(inferred))

    sid = str(getattr(scene, "scene_id", "") or "")
    if sid in ("rainy_river_boat", "study_rain_lamp"):
        return ["rain"]
    return []


def synth_cinematic_soundscape(
    timed_scenes: Sequence[Any],
    total_dur: float,
    out_wav: Path,
    sr: int = 44100,
) -> Path:
    """按分幕情绪标签与环境音声明，动态合成 44.1kHz 立体声零版权电影音景。"""
    n = int(round((total_dur + 0.5) * sr))
    t = np.arange(n, dtype=np.float64) / sr
    rng = np.random.default_rng(1916)

    l_buf = np.zeros(n, dtype=np.float64)
    r_buf = np.zeros(n, dtype=np.float64)

    chord_bank = {
        "dark": [
            [146.83, 220.00, 261.63, 329.63],  # Dm9
            [116.54, 174.61, 220.00, 293.66],  # Bbmaj7
            [130.81, 196.00, 246.94, 293.66],  # C6/9
            [110.00, 164.81, 220.00, 261.63],  # Am7
        ],
        "melancholy": [
            [146.83, 220.00, 261.63, 329.63],
            [110.00, 164.81, 220.00, 261.63],
            [116.54, 174.61, 220.00, 293.66],
            [130.81, 196.00, 246.94, 293.66],
        ],
        "tense": [
            [110.00, 164.81, 220.00, 261.63],
            [116.54, 174.61, 207.65, 293.66],
            [123.47, 174.61, 220.00, 293.66],
            [110.00, 164.81, 207.65, 261.63],
        ],
        "climax": [
            [174.61, 220.00, 261.63, 329.63, 523.25],  # Fmaj7
            [130.81, 196.00, 246.94, 329.63, 587.33],  # Cmaj9
            [146.83, 220.00, 261.63, 349.23, 523.25],  # Dm7
            [196.00, 246.94, 293.66, 392.00, 493.88],  # G6
        ],
        "calm": [
            [130.81, 196.00, 246.94, 329.63, 493.88],
            [174.61, 220.00, 261.63, 329.63, 523.25],
            [196.00, 246.94, 293.66, 392.00, 493.88],
            [130.81, 196.00, 261.63, 329.63, 523.25],
        ],
    }

    def _mood_at(sec: float) -> str:
        for sc in timed_scenes:
            if sc.start_sec <= sec < sc.end_sec:
                return _infer_scene_mood(sc)
        return _infer_scene_mood(timed_scenes[-1]) if timed_scenes else "dark"

    bar_dur = 4.2
    n_bars = int(math.ceil(total_dur / bar_dur)) + 1
    for bi in range(n_bars):
        b_st = bi * bar_dur
        b_ed = min(total_dur + 0.3, (bi + 1) * bar_dur)
        i0 = int(b_st * sr)
        i1 = min(n, int(b_ed * sr))
        if i1 <= i0:
            continue
        lt = t[i0:i1] - b_st
        seg_d = max(0.2, (i1 - i0) / sr)
        env = np.clip(np.minimum(1.0, lt / 0.85) * np.minimum(1.0, (seg_d - lt) / 0.95), 0.0, 1.0)

        mood = _mood_at(b_st + bar_dur * 0.4)
        is_bright = mood in ("climax", "calm")
        chords = chord_bank.get(mood, chord_bank["dark"])
        freqs = chords[bi % len(chords)]

        pad_l = np.zeros(i1 - i0, dtype=np.float64)
        pad_r = np.zeros(i1 - i0, dtype=np.float64)
        for fi, f0 in enumerate(freqs):
            w1 = np.sin(2 * np.pi * f0 * lt) + 0.24 * np.sin(2 * np.pi * (f0 * 2.0) * lt)
            w2 = np.sin(2 * np.pi * (f0 * 1.0025) * lt + 0.7) + 0.18 * np.sin(2 * np.pi * (f0 * 2.003) * lt)
            amp = 0.065 if fi == 0 else (0.042 if fi < 3 else 0.025)
            pan = 0.35 if fi % 2 == 0 else 0.65
            pad_l += (w1 * (1 - pan) + w2 * pan) * amp
            pad_r += (w2 * (1 - pan) + w1 * pan) * amp

        gain_boost = 1.22 if mood == "climax" else (1.05 if mood == "calm" else 0.92)
        l_buf[i0:i1] += pad_l * env * gain_boost
        r_buf[i0:i1] += pad_r * env * gain_boost

        # 温柔钢琴/钟琴点缀
        arp_times = [0.0, 1.05, 2.1, 3.15] if is_bright else [0.0, 1.6, 2.9]
        for ai, off in enumerate(arp_times):
            p_st = b_st + off
            if p_st >= total_dur - 0.5:
                continue
            f_note = freqs[ai % len(freqs)] * (2.0 if is_bright else 1.0)
            p0 = int(p_st * sr)
            p_len = min(n - p0, int(2.4 * sr))
            if p_len <= 10:
                continue
            pt = np.arange(p_len, dtype=np.float64) / sr
            penv = np.minimum(1.0, pt / 0.012) * np.exp(-pt * (2.2 if is_bright else 2.8))
            note = (
                np.sin(2 * np.pi * f_note * pt) * 0.72
                + np.sin(2 * np.pi * f_note * 2.0 * pt) * 0.22 * np.exp(-pt * 4.5)
                + np.sin(2 * np.pi * f_note * 3.0 * pt) * 0.08 * np.exp(-pt * 7.0)
            ) * penv * (0.092 if mood == "climax" else 0.070)
            l_buf[p0 : p0 + p_len] += note * (0.58 if ai % 2 == 0 else 0.42)
            r_buf[p0 : p0 + p_len] += note * (0.42 if ai % 2 == 0 else 0.58)

    # 2) 按 ambience 标签淡入环境雨声 / 微风竹涛声
    raw_noise = rng.normal(0.0, 1.0, n)
    k_rain = np.exp(-np.linspace(0, 4.5, 21))
    k_rain /= k_rain.sum()
    rain_bed = np.convolve(raw_noise, k_rain, mode="same")

    k_wind = np.exp(-np.linspace(0, 3.2, 85))
    k_wind /= k_wind.sum()
    wind_bed = np.convolve(raw_noise, k_wind, mode="same") * (0.65 + 0.35 * np.sin(2 * np.pi * 0.16 * t))

    rain_env = np.zeros(n, dtype=np.float64)
    wind_env = np.zeros(n, dtype=np.float64)

    for sc in timed_scenes:
        ambs = _infer_scene_ambience(sc)
        if not ambs:
            continue
        i0 = max(0, int((sc.start_sec - 0.3) * sr))
        i1 = min(n, int((sc.end_sec + 0.3) * sr))
        if i1 <= i0:
            continue
        lt = np.linspace(0.0, 1.0, i1 - i0)
        fade = np.minimum(1.0, lt / 0.14) * np.minimum(1.0, (1.0 - lt) / 0.14)
        if "rain" in ambs:
            rain_env[i0:i1] = np.maximum(rain_env[i0:i1], fade * 0.040)
        if "wind" in ambs:
            wind_env[i0:i1] = np.maximum(wind_env[i0:i1], fade * 0.030)

    l_buf += rain_bed * rain_env + wind_bed * wind_env
    r_buf += np.roll(rain_bed, 370) * rain_env + np.roll(wind_bed, 610) * wind_env

    # 立体声大厅混响
    l_buf, r_buf = _stereo_reverb(l_buf, r_buf, sr, mix=0.38)

    # 3) 机械翻页时钟双响咔哒声
    click_times: List[float] = []
    prev_y = ""
    for sc in timed_scenes:
        if sc.year and sc.year != prev_y:
            click_times.append(sc.start_sec + 0.18)
            prev_y = sc.year
        milestones = (sc.params or {}).get("milestones") or []
        if len(milestones) > 1:
            span = sc.end_sec - sc.start_sec
            for mi in range(1, len(milestones)):
                frac = float(milestones[mi].get("at", mi / len(milestones)))
                click_times.append(sc.start_sec + span * frac)

    for ct in click_times:
        c0 = int(ct * sr)
        clen = int(0.075 * sr)
        if 0 <= c0 < n - clen:
            ct_arr = np.arange(clen, dtype=np.float64) / sr
            c1 = (rng.normal(0, 1, clen) * 0.45 + np.sin(2 * np.pi * 1420 * ct_arr) * 0.55) * np.exp(-ct_arr * 85)
            c2 = np.where(ct_arr > 0.026, np.sin(2 * np.pi * 960 * (ct_arr - 0.026)) * np.exp(-(ct_arr - 0.026) * 95), 0.0)
            clk = (c1 + c2 * 0.7) * 0.15
            l_buf[c0 : c0 + clen] += clk
            r_buf[c0 : c0 + clen] += clk

    # 首尾柔和淡入淡出 + 安全限幅
    fade_in = np.minimum(1.0, t / 0.8)
    fade_out = np.minimum(1.0, np.maximum(0.0, (total_dur - t) / 1.5))
    master_env = fade_in * fade_out
    l_buf = np.tanh(l_buf * master_env * 1.15) * 0.88
    r_buf = np.tanh(r_buf * master_env * 1.15) * 0.88

    stereo = np.stack([l_buf, r_buf], axis=1)
    pcm = (np.clip(stereo, -1.0, 1.0) * 32767.0).astype(np.int16)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return out_wav


def extract_audio_from_video(video_path: Path, out_wav: Path | None = None) -> Path:
    """用内置 FFmpeg 从 .mp4/.mov/.mkv 提取立体声 WAV 音轨作为自定义 BGM。"""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    target = out_wav or (BGM_DIR / f"{video_path.stem}_extracted.wav")
    target.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg_exe,
        "-y",
        "-i", str(video_path),
        "-vn",
        "-ar", "44100",
        "-ac", "2",
        "-c:a", "pcm_s16le",
        str(target),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
    if res.returncode != 0 or not target.exists() or target.stat().st_size < 1000:
        raise RuntimeError(f"从视频提取音频失败: {res.stderr[-250:]}")
    return target


def list_available_bgms() -> List[Dict[str, str]]:
    items = [
        {"id": "soundscape", "name": "内置 · 分幕情绪电影音景（弦乐 + 雨/风声 + 机械翻页声 · 零版权）"},
        {"id": "none", "name": "纯人声模式（无 BGM，方便发布页挂载平台官方热歌）"},
    ]
    if BGM_DIR.exists():
        for ext in ("*.mp3", "*.wav", "*.flac", "*.m4a", "*.aac"):
            for f in sorted(BGM_DIR.glob(ext)):
                items.append({"id": str(f.name), "name": f"自定义 BGM · {f.stem}"})
    return items
