"""CineLoom 情绪标签驱动的电影音景合成器（支持真实 Foley 采样混音 + 雷闪/翻页同步音效）。

支持：
- 按每幕 `mood`（dark / melancholy / tense / climax / calm）平滑转调弦乐与钢琴琶音；
- 自动优先加载 `assets/sfx/` 中的真实 Foley 环境采样（如 rain.wav / wind.wav / thunder.wav / clock_click.wav），
  不存在时无缝回退到高质量纯 NumPy 物理合成，零外部依赖即可出片；
- 响应 `resolved_cues`（如 `lightning_flash` 触发远雷轰鸣、`star_burst` 触发晶莹星铃和声、`rain_surge` 触发雨声瞬时增强）；
- 精确同步 `milestones` 解析后的时间戳打入机械翻页双响咔哒声。
"""

from __future__ import annotations

import math
import subprocess
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import imageio_ffmpeg
import numpy as np

from ..config import BGM_DIR, SFX_DIR


def _stereo_reverb(sig_l: np.ndarray, sig_r: np.ndarray, sr: int, mix: float = 0.36) -> Tuple[np.ndarray, np.ndarray]:
    out_l = sig_l.copy()
    out_r = sig_r.copy()
    for d_ms, g in ((29, 0.36), (53, 0.29), (87, 0.22), (131, 0.16), (189, 0.11)):
        d = int(sr * d_ms / 1000.0)
        if d < len(sig_l):
            out_l[d:] += sig_r[:-d] * g * mix
            out_r[d:] += sig_l[:-d] * g * mix
    return out_l, out_r


def _find_foley_file(stem_name: str) -> Optional[Path]:
    if not SFX_DIR.exists():
        return None
    for ext in (".wav", ".mp3", ".flac", ".m4a", ".ogg"):
        cand = SFX_DIR / f"{stem_name}{ext}"
        if cand.exists() and cand.is_file():
            return cand
    return None


def _load_stereo_sample(audio_path: Path, sr: int) -> Optional[Tuple[np.ndarray, np.ndarray]]:
    """使用内置 FFmpeg 将任意本地 Foley 采样解码为指定采样率的立体声 float64 数组。"""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    try:
        res = subprocess.run(
            [
                ffmpeg_exe,
                "-v", "error",
                "-i", str(audio_path),
                "-ac", "2",
                "-ar", str(sr),
                "-f", "s16le",
                "pipe:1",
            ],
            capture_output=True,
            check=True,
        )
        if not res.stdout or len(res.stdout) < 64:
            return None
        pcm = np.frombuffer(res.stdout, dtype=np.int16).astype(np.float64) / 32768.0
        stereo = pcm.reshape(-1, 2)
        return stereo[:, 0], stereo[:, 1]
    except Exception:
        return None


def _tile_to_length(sig: np.ndarray, n: int) -> np.ndarray:
    if len(sig) >= n:
        return sig[:n]
    reps = int(math.ceil(n / max(1, len(sig))))
    return np.tile(sig, reps)[:n]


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


def _synth_thunder_rumble(sr: int, rng: np.random.Generator, dur: float = 1.9) -> Tuple[np.ndarray, np.ndarray]:
    """合成低沉逼真的远雷轰鸣（先裂响再低频滚动衰减）。"""
    m = int(dur * sr)
    t = np.arange(m, dtype=np.float64) / sr
    noise = rng.normal(0.0, 1.0, m)
    k_lo = np.exp(-np.linspace(0, 3.0, 140))
    k_lo /= k_lo.sum()
    rumble = np.convolve(noise, k_lo, mode="same")
    crack = noise * np.exp(-t * 28.0) * 0.25
    env = np.minimum(1.0, t / 0.04) * np.exp(-t * 1.45) * (0.7 + 0.3 * np.sin(2 * np.pi * 4.5 * t))
    sig = (rumble * 2.2 + crack) * env * 0.32
    return sig, np.roll(sig, int(0.018 * sr))


def _synth_star_chime(sr: int, dur: float = 1.6) -> Tuple[np.ndarray, np.ndarray]:
    """合成晶莹星光绽放泛音铃声（匹配 star_burst cue）。"""
    m = int(dur * sr)
    t = np.arange(m, dtype=np.float64) / sr
    env = np.minimum(1.0, t / 0.015) * np.exp(-t * 2.6)
    chime = (
        np.sin(2 * np.pi * 1046.5 * t) * 0.45
        + np.sin(2 * np.pi * 1318.5 * t) * 0.32
        + np.sin(2 * np.pi * 1568.0 * t) * 0.24
        + np.sin(2 * np.pi * 2093.0 * t) * 0.16 * np.exp(-t * 4.0)
    ) * env * 0.14
    return chime * 0.6, chime * 0.4


def _synth_impact_boom(sr: int, rng: np.random.Generator, dur: float = 1.15) -> Tuple[np.ndarray, np.ndarray]:
    """合成电影预告片级低频冲击波（匹配 camera_shake cue）。"""
    m = int(dur * sr)
    t = np.arange(m, dtype=np.float64) / sr
    # 频率从 115Hz 快速俯冲到 34Hz 的 Sub-Bass 冲击 + 短促瞬态击打
    freq = 34.0 + 82.0 * np.exp(-t * 9.5)
    phase = 2.0 * np.pi * np.cumsum(freq) / sr
    sub = np.sin(phase) * np.exp(-t * 2.8)
    hit = rng.normal(0.0, 1.0, m) * np.exp(-t * 36.0) * 0.32
    env = np.minimum(1.0, t / 0.008)
    sig = (sub * 0.82 + hit) * env * 0.34
    return sig, np.roll(sig, int(0.006 * sr))


def _synth_glow_swell(sr: int, dur: float = 1.8) -> Tuple[np.ndarray, np.ndarray]:
    """合成柔和温暖的弦乐泛音潮汐（匹配 glow_pulse cue）。"""
    m = int(dur * sr)
    t = np.arange(m, dtype=np.float64) / sr
    env = np.sin(np.pi * np.clip(t / dur, 0.0, 1.0)) ** 1.6
    sig_l = (
        np.sin(2 * np.pi * 261.63 * t) * 0.35
        + np.sin(2 * np.pi * 392.00 * t) * 0.28
        + np.sin(2 * np.pi * 523.25 * t) * 0.22
    ) * env * 0.14
    sig_r = (
        np.sin(2 * np.pi * 262.10 * t + 0.5) * 0.35
        + np.sin(2 * np.pi * 392.80 * t + 0.8) * 0.28
        + np.sin(2 * np.pi * 659.25 * t) * 0.18
    ) * env * 0.14
    return sig_l, sig_r


def generate_builtin_foley_pack(target_dir: Path | None = None, sr: int = 22050, overwrite: bool = False) -> List[Path]:
    """生成轻量、零版权、无缝循环/瞬态高拟真物理声学 Foley 采样包存入 assets/sfx/。"""
    dest = target_dir or SFX_DIR
    dest.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(20261222)
    created: List[Path] = []

    def _write_wav(path: Path, left: np.ndarray, right: np.ndarray) -> None:
        if path.exists() and not overwrite:
            return
        stereo = np.stack([left, right], axis=1)
        pcm = (np.clip(stereo, -0.96, 0.96) * 32767.0).astype(np.int16)
        with wave.open(str(path), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(pcm.tobytes())
        created.append(path)

    def _seamless_loop(sig_l: np.ndarray, sig_r: np.ndarray, xf_sec: float = 0.25) -> Tuple[np.ndarray, np.ndarray]:
        xf = min(len(sig_l) // 4, int(xf_sec * sr))
        if xf <= 10:
            return sig_l, sig_r
        w = np.linspace(0.0, 1.0, xf)
        out_l = sig_l[:-xf].copy()
        out_r = sig_r[:-xf].copy()
        out_l[:xf] = out_l[:xf] * w + sig_l[-xf:] * (1.0 - w)
        out_r[:xf] = out_r[:xf] * w + sig_r[-xf:] * (1.0 - w)
        return out_l, out_r

    # 1) rain.wav：多频段细雨底噪 + 随机离散雨滴瞬态敲击，无缝循环
    n_rain = int(2.6 * sr)
    raw = rng.normal(0.0, 1.0, n_rain)
    k_body = np.exp(-np.linspace(0, 4.2, 19))
    k_body /= k_body.sum()
    rain_body = np.convolve(raw, k_body, mode="same") * 0.24
    drops_l = np.zeros(n_rain, dtype=np.float64)
    drops_r = np.zeros(n_rain, dtype=np.float64)
    for _ in range(110):
        pos = int(rng.integers(0, n_rain - 400))
        dlen = int(rng.integers(90, 260))
        dt = np.arange(dlen, dtype=np.float64) / sr
        dfreq = float(rng.uniform(1800, 4600))
        drop = np.sin(2 * np.pi * dfreq * dt) * np.exp(-dt * 65.0) * float(rng.uniform(0.05, 0.16))
        pan = float(rng.uniform(0.15, 0.85))
        drops_l[pos : pos + dlen] += drop * pan
        drops_r[pos : pos + dlen] += drop * (1.0 - pan)
    rl, rr = _seamless_loop(rain_body + drops_l, np.roll(rain_body, 210) + drops_r)
    _write_wav(dest / "rain.wav", rl * 0.9, rr * 0.9)

    # 2) wind.wav：双峰共振低频夜风呼吸，无缝循环
    n_wind = int(2.8 * sr)
    t_w = np.arange(n_wind, dtype=np.float64) / sr
    wn = rng.normal(0.0, 1.0, n_wind)
    k_w = np.exp(-np.linspace(0, 3.0, 75))
    k_w /= k_w.sum()
    wb = np.convolve(wn, k_w, mode="same")
    gust = 0.55 + 0.45 * np.sin(2 * np.pi * t_w / (n_wind / sr))
    wl, wr = _seamless_loop(wb * gust * 0.62, np.roll(wb, 380) * gust * 0.62)
    _write_wav(dest / "wind.wav", wl, wr)

    # 3) thunder.wav：远雷裂响与深沉滚动衰减
    tl, tr = _synth_thunder_rumble(sr, rng, dur=1.8)
    _write_wav(dest / "thunder.wav", tl * 1.4, tr * 1.4)

    # 4) clock_click.wav：清脆机械翻牌双响
    clen = int(0.11 * sr)
    ct = np.arange(clen, dtype=np.float64) / sr
    c1 = (rng.normal(0, 1, clen) * 0.48 + np.sin(2 * np.pi * 1480 * ct) * 0.52) * np.exp(-ct * 88)
    c2 = np.where(ct > 0.028, (rng.normal(0, 1, clen) * 0.3 + np.sin(2 * np.pi * 920 * (ct - 0.028)) * 0.7) * np.exp(-(ct - 0.028) * 95), 0.0)
    clk = (c1 + c2 * 0.75) * 0.52
    _write_wav(dest / "clock_click.wav", clk, np.roll(clk, 12))

    # 5) impact_boom.wav：电影低频冲击波
    il, ir = _synth_impact_boom(sr, rng, dur=1.15)
    _write_wav(dest / "impact_boom.wav", il * 1.4, ir * 1.4)

    return created


_BUILTIN_FOLEY_READY = False


def ensure_builtin_foley_pack() -> None:
    """若 assets/sfx/ 尚未初始化内置零版权 Foley 采样包，则自动快速生成（不覆盖用户自定义采样）。"""
    global _BUILTIN_FOLEY_READY
    if _BUILTIN_FOLEY_READY:
        return
    try:
        generate_builtin_foley_pack(SFX_DIR, overwrite=False)
    finally:
        _BUILTIN_FOLEY_READY = True


def synth_cinematic_soundscape(
    timed_scenes: Sequence[Any],
    total_dur: float,
    out_wav: Path,
    sr: int = 44100,
) -> Path:
    """按分幕情绪、真实 Foley 采样（若有）与关键词 cue，合成 44.1kHz 立体声电影音景。"""
    ensure_builtin_foley_pack()
    n = int(round((total_dur + 0.5) * sr))
    t = np.arange(n, dtype=np.float64) / sr
    rng = np.random.default_rng(1916)

    l_buf = np.zeros(n, dtype=np.float64)
    r_buf = np.zeros(n, dtype=np.float64)

    chord_bank = {
        "dark": [
            [146.83, 220.00, 261.63, 329.63],
            [116.54, 174.61, 220.00, 293.66],
            [130.81, 196.00, 246.94, 293.66],
            [110.00, 164.81, 220.00, 261.63],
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
            [174.61, 220.00, 261.63, 329.63, 523.25],
            [130.81, 196.00, 246.94, 329.63, 587.33],
            [146.83, 220.00, 261.63, 349.23, 523.25],
            [196.00, 246.94, 293.66, 392.00, 493.88],
        ],
        "calm": [
            [130.81, 196.00, 246.94, 329.63, 493.88],
            [174.61, 220.00, 261.63, 329.63, 523.25],
            [196.00, 246.94, 293.66, 392.00, 493.88],
            [130.81, 220.00, 261.63, 329.63, 523.25],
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

    # 2) 环境音层：优先加载 assets/sfx/{rain,wind}.* 真实 Foley 采样，缺省时用程序化滤波白噪
    raw_noise = rng.normal(0.0, 1.0, n)

    rain_foley = _find_foley_file("rain")
    loaded_rain = _load_stereo_sample(rain_foley, sr) if rain_foley else None
    if loaded_rain:
        rain_l = _tile_to_length(loaded_rain[0], n) * 0.42
        rain_r = _tile_to_length(loaded_rain[1], n) * 0.42
    else:
        k_rain = np.exp(-np.linspace(0, 4.5, 21))
        k_rain /= k_rain.sum()
        rb = np.convolve(raw_noise, k_rain, mode="same")
        rain_l, rain_r = rb, np.roll(rb, 370)

    wind_foley = _find_foley_file("wind")
    loaded_wind = _load_stereo_sample(wind_foley, sr) if wind_foley else None
    if loaded_wind:
        wind_l = _tile_to_length(loaded_wind[0], n) * 0.36
        wind_r = _tile_to_length(loaded_wind[1], n) * 0.36
    else:
        k_wind = np.exp(-np.linspace(0, 3.2, 85))
        k_wind /= k_wind.sum()
        wb = np.convolve(raw_noise, k_wind, mode="same") * (0.65 + 0.35 * np.sin(2 * np.pi * 0.16 * t))
        wind_l, wind_r = wb, np.roll(wb, 610)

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
            rain_env[i0:i1] = np.maximum(rain_env[i0:i1], fade * (0.35 if loaded_rain else 0.042))
        if "wind" in ambs:
            wind_env[i0:i1] = np.maximum(wind_env[i0:i1], fade * (0.30 if loaded_wind else 0.030))

    # 若分幕内有 rain_surge cue，对应时刻瞬时抬升雨声能量
    for sc in timed_scenes:
        for cue in getattr(sc, "resolved_cues", None) or []:
            if cue.action == "rain_surge":
                c0 = max(0, int(cue.t * sr))
                c1 = min(n, int((cue.t + max(0.8, cue.duration)) * sr))
                if c1 > c0:
                    lt = np.linspace(0.0, 1.0, c1 - c0)
                    bump = np.sin(np.pi * lt) * (0.32 if loaded_rain else 0.045) * max(0.5, cue.intensity)
                    rain_env[c0:c1] += bump

    l_buf += rain_l * rain_env + wind_l * wind_env
    r_buf += rain_r * rain_env + wind_r * wind_env

    # 立体声大厅混响
    l_buf, r_buf = _stereo_reverb(l_buf, r_buf, sr, mix=0.38)

    # 3) 关键词 cue 同步特效声（远雷、星铃或自定义 assets/sfx/<name>）
    thunder_foley = _find_foley_file("thunder")
    loaded_thunder = _load_stereo_sample(thunder_foley, sr) if thunder_foley else None

    for sc in timed_scenes:
        for cue in getattr(sc, "resolved_cues", None) or []:
            c0 = int(cue.t * sr)
            if c0 < 0 or c0 >= n:
                continue
            sfx_l: Optional[np.ndarray] = None
            sfx_r: Optional[np.ndarray] = None
            if cue.sfx:
                custom_sfx = _find_foley_file(Path(cue.sfx).stem)
                if custom_sfx:
                    loaded = _load_stereo_sample(custom_sfx, sr)
                    if loaded:
                        sfx_l, sfx_r = loaded[0] * 0.35, loaded[1] * 0.35
            if sfx_l is None and cue.action == "lightning_flash":
                if loaded_thunder:
                    sfx_l, sfx_r = loaded_thunder[0] * 0.38, loaded_thunder[1] * 0.38
                else:
                    sfx_l, sfx_r = _synth_thunder_rumble(sr, rng)
            elif sfx_l is None and cue.action == "star_burst":
                sfx_l, sfx_r = _synth_star_chime(sr)
            elif sfx_l is None and cue.action == "camera_shake":
                imp_foley = _find_foley_file("impact_boom")
                loaded_imp = _load_stereo_sample(imp_foley, sr) if imp_foley else None
                if loaded_imp:
                    sfx_l, sfx_r = loaded_imp[0] * 0.32, loaded_imp[1] * 0.32
                else:
                    sfx_l, sfx_r = _synth_impact_boom(sr, rng)
            elif sfx_l is None and cue.action == "glow_pulse":
                sfx_l, sfx_r = _synth_glow_swell(sr)

            if sfx_l is not None and sfx_r is not None:
                seg_len = min(len(sfx_l), n - c0)
                l_buf[c0 : c0 + seg_len] += sfx_l[:seg_len] * min(1.5, cue.intensity)
                r_buf[c0 : c0 + seg_len] += sfx_r[:seg_len] * min(1.5, cue.intensity)

    # 4) 机械翻页时钟咔哒声（优先使用解析后的精确 milestone.t！）
    click_foley = _find_foley_file("clock_click")
    loaded_click = _load_stereo_sample(click_foley, sr) if click_foley else None

    click_times: List[float] = []
    prev_y = ""
    for sc in timed_scenes:
        milestones = (sc.params or {}).get("milestones") or []
        if milestones:
            for mi, m in enumerate(milestones):
                y = str(m.get("year", ""))
                if y and y != prev_y:
                    t_ev = float(m["t"]) if "t" in m else (sc.start_sec + (sc.end_sec - sc.start_sec) * float(m.get("at", mi / len(milestones))))
                    click_times.append(t_ev + (0.14 if mi == 0 else 0.0))
                    prev_y = y
        elif sc.year and sc.year != prev_y:
            click_times.append(sc.start_sec + 0.16)
            prev_y = sc.year
        elif not sc.year:
            prev_y = ""

    for ct in click_times:
        c0 = int(ct * sr)
        if loaded_click:
            seg_len = min(len(loaded_click[0]), n - c0)
            if 0 <= c0 < n and seg_len > 0:
                l_buf[c0 : c0 + seg_len] += loaded_click[0][:seg_len] * 0.35
                r_buf[c0 : c0 + seg_len] += loaded_click[1][:seg_len] * 0.35
            continue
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
        {"id": "auto", "name": "曲库 · 按剧本情绪选曲（缺曲回退内置科技配乐）"},
        {"id": "tension_tech", "name": "曲库 · 科技悬念"},
        {"id": "upbeat_explain", "name": "曲库 · 轻快讲解"},
        {"id": "epic_versus", "name": "曲库 · 史诗对决"},
        {"id": "atlas_tech", "name": "内置 · V11 四乐章极简科技纪录片 BGM（112 BPM · 自动贴合分幕）"},
        {"id": "soundscape", "name": "内置 · 分幕情绪电影音景（弦乐 + Foley/合成雨风雷声 + 机械翻页声）"},
        {"id": "none", "name": "纯人声模式（无 BGM，方便发布页挂载平台官方热歌）"},
    ]
    if BGM_DIR.exists():
        for ext in ("*.mp3", "*.wav", "*.flac", "*.m4a", "*.aac"):
            for f in sorted(BGM_DIR.glob(ext)):
                items.append({"id": str(f.name), "name": f"自定义 BGM · {f.stem}"})
    return items


def list_available_sfx(*, ensure_builtin: bool = True) -> List[Dict[str, str]]:
    """列出 assets/sfx/ 下的真实/内置 Foley 采样文件（首次调用自动补齐内置零版权包）。"""
    if ensure_builtin:
        ensure_builtin_foley_pack()
    items: List[Dict[str, str]] = []
    if SFX_DIR.exists():
        for ext in ("*.wav", "*.mp3", "*.flac", "*.m4a", "*.ogg"):
            for f in sorted(SFX_DIR.glob(ext)):
                items.append({"id": f.stem, "filename": f.name})
    return items
