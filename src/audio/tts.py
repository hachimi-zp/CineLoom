"""CineLoom 统一连贯配音引擎：Seed-Audio-1.5 / 豆包 V3 & V1 / Edge-TTS / 外置干声。

设计要点：
- 整段一次性合成，保留自然呼吸感与语调起伏；
- 当选择 `auto` 或请求 `seed_audio`/`doubao` 但未配置密钥时，支持优雅自动降级到零密钥 Edge-TTS，
  避免新用户开箱运行直接报错。
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
import re
import shutil
import subprocess
import time
import uuid
import wave
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

import edge_tts
import imageio_ffmpeg
import numpy as np
import requests

from ..config import DEFAULT_PRONUNCIATION_MAP, DOUBAO_RECOMMENDED_SPEAKERS, SEED_AUDIO_STYLES, reload_env
from .aligner import WordBound


@dataclass
class SynthesisResult:
    audio_path: Path
    duration_sec: float
    provider_used: str
    word_bounds: List[WordBound]
    note: str = ""
    act_spans: List[Tuple[float, float]] = field(default_factory=list)


def _run_coro_safe(coro):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


def get_audio_duration(audio_path: Path) -> float:
    """使用内置 FFmpeg 解析音频精确时长（秒）。"""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    res = subprocess.run(
        [ffmpeg_exe, "-i", str(audio_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
    )
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", res.stderr)
    if m:
        h, mi, s = int(m.group(1)), int(m.group(2)), float(m.group(3))
        return h * 3600 + mi * 60 + s
    return 3.0


async def _edge_tts_continuous_async(
    full_text: str,
    out_mp3: Path,
    voice: str,
    rate: str,
    pitch: str = "+0Hz",
) -> List[WordBound]:
    comm = edge_tts.Communicate(text=full_text, voice=voice, rate=rate, pitch=pitch)
    bounds: List[WordBound] = []
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    with open(out_mp3, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] in ("WordBoundary", "SentenceBoundary"):
                st = chunk["offset"] / 10_000_000.0
                du = chunk["duration"] / 10_000_000.0
                txt = str(chunk.get("text", ""))
                if txt:
                    bounds.append(WordBound(start=st, end=max(st + 0.01, st + du), text=txt))
    return bounds


def _synthesize_edge(full_text: str, out_mp3: Path, voice: str, rate: str, max_retries: int = 4, pitch: str = "+0Hz") -> List[WordBound]:
    last_exc: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            bounds = _run_coro_safe(_edge_tts_continuous_async(full_text, out_mp3, voice, rate, pitch))
            if out_mp3.exists() and out_mp3.stat().st_size > 1000:
                return bounds
        except Exception as exc:
            last_exc = exc
            if attempt < max_retries:
                time.sleep(0.8 * attempt)
            else:
                raise RuntimeError(f"Edge-TTS 整段合成失败（已重试 {max_retries} 次）: {exc}") from exc
    if last_exc:
        raise last_exc
    return []


def _synthesize_seed_audio_1_5(
    text: str,
    out_audio: Path,
    style: str = "susu_female",
    reference_audio_url: str = "",
) -> Path:
    reload_env()
    ark_key = os.getenv("ARK_API_KEY", "").strip()
    if not ark_key:
        raise RuntimeError("未在 .env 中配置 ARK_API_KEY")

    base_url = os.getenv("ARK_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3").rstrip("/")
    model = os.getenv("ARK_AUDIO_MODEL", "doubao-seed-audio-1-5-261128").strip()

    style_prompt = SEED_AUDIO_STYLES.get(style, style)
    clean_text = text.strip().replace('"', "”").replace("\n", "")
    full_prompt = f"{style_prompt}“{clean_text}”"

    content_items: list = [{"type": "text", "text": full_prompt}]
    if reference_audio_url:
        content_items.append(
            {
                "type": "audio_url",
                "role": "reference_audio",
                "audio_url": {"url": reference_audio_url},
            }
        )

    headers = {
        "Authorization": f"Bearer {ark_key}",
        "Content-Type": "application/json",
    }
    resp = requests.post(
        f"{base_url}/contents/generations",
        headers=headers,
        json={"model": model, "content": content_items},
        timeout=180,
    )
    if resp.status_code != 200:
        raise RuntimeError(f"Doubao-Seed-Audio-1.5 请求失败 (HTTP {resp.status_code}): {resp.text[:400]}")

    data = resp.json()
    audios = (data.get("content") or {}).get("audios") or []
    if not audios or not audios[0].get("url"):
        raise RuntimeError(f"Doubao-Seed-Audio-1.5 未返回音频 URL: {str(data)[:400]}")

    dl = requests.get(audios[0]["url"], timeout=90)
    dl.raise_for_status()
    out_audio.parent.mkdir(parents=True, exist_ok=True)
    out_audio.write_bytes(dl.content)
    return out_audio


def _synthesize_doubao_v1(
    text: str,
    out_mp3: Path,
    app_id: str,
    token: str,
    cluster: str,
    speaker: str,
    speech_rate: int,
) -> List[WordBound]:
    url = "https://openspeech.bytedance.com/api/v1/tts"
    headers = {"Authorization": f"Bearer;{token}", "Content-Type": "application/json"}
    speed_ratio = round(max(0.5, min(2.0, 1.0 + speech_rate / 100.0)), 2)
    payload = {
        "app": {"appid": app_id, "token": token, "cluster": cluster},
        "user": {"uid": "cineloom_studio"},
        "audio": {"voice_type": speaker, "encoding": "mp3", "speed_ratio": speed_ratio},
        "request": {
            "reqid": str(uuid.uuid4()),
            "text": text,
            "text_type": "plain",
            "operation": "query",
            "with_frontend": 1,
            "frontend_type": "unitTson",
        },
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=45)
    if resp.status_code != 200:
        raise RuntimeError(f"豆包 V1 TTS 请求失败 (HTTP {resp.status_code}): {resp.text[:400]}")
    data = resp.json()
    if data.get("code") != 3000 or not data.get("data"):
        raise RuntimeError(f"豆包 V1 TTS 返回错误: {data}")
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    out_mp3.write_bytes(base64.b64decode(data["data"]))
    return []


def _synthesize_doubao(
    text: str,
    out_mp3: Path,
    speaker: str = "",
    resource_id: str = "",
    speech_rate: int = 8,
    sample_rate: int = 24000,
) -> List[WordBound]:
    reload_env()
    api_key = os.getenv("DOUBAO_TTS_API_KEY", "").strip()
    app_id = os.getenv("DOUBAO_TTS_APP_ID", "").strip()
    access_token = os.getenv("DOUBAO_TTS_ACCESS_TOKEN", "").strip()
    cluster = os.getenv("DOUBAO_TTS_CLUSTER", "").strip()

    if speaker in DOUBAO_RECOMMENDED_SPEAKERS:
        def_res, spk_id, _ = DOUBAO_RECOMMENDED_SPEAKERS[speaker]
        speaker = spk_id
        if not resource_id:
            resource_id = def_res

    speaker = speaker or os.getenv("DOUBAO_TTS_SPEAKER", "zh_female_vv_uranus_bigtts").strip()
    resource_id = resource_id or os.getenv("DOUBAO_TTS_RESOURCE_ID", "seed-tts-2.0").strip()

    if cluster and app_id and (access_token or api_key):
        return _synthesize_doubao_v1(text, out_mp3, app_id, access_token or api_key, cluster, speaker, speech_rate)

    if not api_key and not (app_id and access_token):
        raise RuntimeError("未在 .env 中配置豆包 TTS 凭证（DOUBAO_TTS_API_KEY 或 DOUBAO_TTS_APP_ID + DOUBAO_TTS_ACCESS_TOKEN）")

    url = "https://openspeech.bytedance.com/api/v3/tts/unidirectional"
    headers = {
        "Content-Type": "application/json",
        "X-Api-Resource-Id": resource_id,
        "X-Api-Request-Id": str(uuid.uuid4()),
    }
    if app_id and access_token:
        headers["X-Api-App-Key"] = app_id
        headers["X-Api-Access-Key"] = access_token
    else:
        headers["X-Api-Key"] = api_key

    payload = {
        "user": {"uid": "cineloom_studio"},
        "req_params": {
            "text": text,
            "speaker": speaker,
            "audio_params": {
                "format": "mp3",
                "sample_rate": sample_rate,
                "speech_rate": max(-50, min(50, int(speech_rate))),
                "enable_timestamp": True,
            },
        },
    }

    resp = requests.post(url, headers=headers, json=payload, stream=True, timeout=60)
    if resp.status_code != 200:
        raise RuntimeError(f"豆包 TTS 请求失败 (HTTP {resp.status_code}): {resp.text[:400]}")

    audio_bytes = bytearray()
    boundaries: List[WordBound] = []
    last_error = None

    for raw_line in resp.iter_lines():
        if not raw_line:
            continue
        try:
            ev = json.loads(raw_line.decode("utf-8"))
        except Exception:
            continue
        code = ev.get("code", 0)
        if code not in (0, 20000000):
            last_error = ev
        if ev.get("data"):
            audio_bytes.extend(base64.b64decode(ev["data"]))
        sent = ev.get("sentence")
        if isinstance(sent, dict):
            for w in sent.get("words") or []:
                wt = str(w.get("word", ""))
                st = float(w.get("startTime", w.get("start_time", 0.0)))
                ed = float(w.get("endTime", w.get("end_time", st)))
                if ed > 1000.0 or st > 1000.0:
                    st /= 1000.0
                    ed /= 1000.0
                if wt:
                    boundaries.append(WordBound(start=st, end=max(st + 0.02, ed), text=wt))

    if not audio_bytes:
        raise RuntimeError(f"豆包 TTS 未返回音频数据: {last_error}")

    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    out_mp3.write_bytes(audio_bytes)
    return boundaries


def _has_ark_key() -> bool:
    reload_env()
    return bool(os.getenv("ARK_API_KEY", "").strip())


def _has_doubao_key() -> bool:
    reload_env()
    return bool(
        os.getenv("DOUBAO_TTS_API_KEY", "").strip()
        or (os.getenv("DOUBAO_TTS_APP_ID", "").strip() and os.getenv("DOUBAO_TTS_ACCESS_TOKEN", "").strip())
    )


def apply_pronunciation_map(
    text: str,
    overrides: Dict[str, str] | bool | None = None,
) -> str:
    """将常见易读错品牌/术语替换为中文口播友好读法（仅用于 TTS 输入，不修改字幕原文）。"""
    if overrides is False or not text:
        return text
    mapping: Dict[str, str] = dict(DEFAULT_PRONUNCIATION_MAP)
    if isinstance(overrides, dict):
        for k, v in overrides.items():
            key = str(k).strip()
            if not key:
                continue
            if v is None or v is False:
                mapping.pop(key, None)
            else:
                mapping[key] = str(v)
    if not mapping:
        return text

    out = text
    for key in sorted(mapping.keys(), key=len, reverse=True):
        val = mapping[key]
        if key == val:
            continue
        if all(ord(ch) < 128 for ch in key):
            # 英文/数字词在左边界与非字母右边界匹配（让 Qwen3 也能替换成 千问3）
            pattern = re.compile(rf"(?<![A-Za-z]){re.escape(key)}(?![A-Za-z])", re.IGNORECASE)
            out = pattern.sub(val, out)
        else:
            out = out.replace(key, val)
    return out


def _read_mono_f32(audio_path: Path, sr: int = 24000) -> np.ndarray:
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    res = subprocess.run(
        [ff, "-v", "error", "-i", str(audio_path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "pipe:1"],
        capture_output=True,
        check=True,
    )
    if not res.stdout:
        return np.zeros(0, dtype=np.float32)
    return np.frombuffer(res.stdout, dtype="<f4").copy()


def _write_mono_wav(samples: np.ndarray, out_wav: Path, sr: int = 24000) -> Path:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(samples, -0.99, 0.99)
    pcm16 = (clipped * 32767.0).astype("<i2")
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm16.tobytes())
    return out_wav


def _active_rms(samples: np.ndarray, floor: float = 0.01) -> float:
    if samples.size == 0:
        return 0.0
    active = samples[np.abs(samples) > floor]
    src = active if active.size >= 64 else samples
    return float(np.sqrt(np.mean(np.square(src.astype(np.float64))) + 1e-12))


def _match_rms(samples: np.ndarray, target_rms: float, max_gain: float = 2.5) -> np.ndarray:
    cur = _active_rms(samples)
    if cur <= 1e-5 or target_rms <= 1e-5:
        return samples
    gain = max(1.0 / max_gain, min(max_gain, target_rms / cur))
    return np.tanh(samples * gain * 1.02) / 1.02


def _trim_edges(samples: np.ndarray, sr: int = 24000, thresh: float = 0.008, pad_sec: float = 0.035) -> np.ndarray:
    if samples.size == 0:
        return samples
    idx = np.flatnonzero(np.abs(samples) > thresh)
    if idx.size == 0:
        return samples
    pad = int(round(sr * pad_sec))
    lo = max(0, int(idx[0]) - pad)
    hi = min(samples.size, int(idx[-1]) + pad)
    return samples[lo:hi]


def _extract_reference_audio_data_uri(audio_path: Path, max_sec: float = 10.0) -> str:
    """将参考音轨前 max_sec 秒转码为轻量单声道 MP3 Data URI，供 Seed-Audio-1.5 克隆音色。"""
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    res = subprocess.run(
        [
            ff, "-v", "error", "-i", str(audio_path),
            "-t", f"{max_sec:.2f}", "-ac", "1", "-ar", "24000",
            "-b:a", "64k", "-f", "mp3", "pipe:1",
        ],
        capture_output=True,
        check=True,
    )
    b64 = base64.b64encode(res.stdout).decode("ascii")
    return f"data:audio/mp3;base64,{b64}"


def split_text_into_acts(
    full_text: str,
    max_chars_per_act: int = 185,
) -> List[str]:
    """将长口播按句边界均匀拆分为多幕，避免单次合成过长或强行变速。"""
    clean = re.sub(r"\s+", " ", (full_text or "").strip())
    if not clean:
        return []
    if len(clean) <= max_chars_per_act:
        return [clean]
    parts = [p.strip() for p in re.split(r"(?<=[。！？!?；;])", clean) if p.strip()]
    if not parts:
        return [clean]
    acts: List[str] = []
    buf: List[str] = []
    buf_len = 0
    for seg in parts:
        if buf and buf_len + len(seg) > max_chars_per_act:
            acts.append("".join(buf))
            buf = [seg]
            buf_len = len(seg)
        else:
            buf.append(seg)
            buf_len += len(seg)
    if buf:
        if len(acts) >= 1 and buf_len < max_chars_per_act * 0.25:
            acts[-1] += "".join(buf)
        else:
            acts.append("".join(buf))
    return acts


TONES = {
    "hook": ("开门见山，自然从容地反问，语气平和干脆、绝不尖锐提高音调。", 3, 2),
    "reveal": ("揭开答案，节奏清晰利落，关键数字咬清、语气稳重。", 5, 0),
    "debate": ("给出两种选择，语速略放缓，温柔自然地追问听众。", -3, 0),
}


def _tone_style(style, tone):
    if not tone:
        return style
    return TONES[tone][0] + SEED_AUDIO_STYLES.get(style, style)


def _trim_lead(result, sr=24000):
    """Keep a short consonant pre-roll and move native word boundaries with it."""
    samples = _read_mono_f32(result.audio_path, sr)
    active = np.flatnonzero(np.abs(samples) > .008)
    if not active.size:
        raise ValueError("配音没有可用的人声信号")
    cut = int(active[0]) - round(.035*sr)
    if cut > 0:
        result.audio_path = _write_mono_wav(samples[cut:], result.audio_path.with_name("voice_trimmed.wav"), sr)
        result.duration_sec = (len(samples)-cut)/sr
        shift = cut/sr
        result.word_bounds = [WordBound(max(0, w.start-shift), w.end-shift, w.text)
                              for w in result.word_bounds if w.end > shift]
    return result


def synthesize_multi_act_voice(
    act_texts: Sequence[str],
    work_dir: Path,
    style: str = "susu_female",
    pause_sec: float = 0.38,
    pronunciation: Dict[str, str] | bool | None = None,
    reference_audio_path: Path | None = None,
    sr: int = 24000,
    act_tones: Sequence[str] = (),
    edge_voice: str = "",
    edge_rate: str = "+0%",
) -> SynthesisResult:
    """
    多幕连贯音色克隆合成（Doubao-Seed-Audio-1.5）：
    - 先合成第 1 幕并立即留档备份；
    - 自动截取第 1 幕（或外部 reference_audio_path）前 10 秒作为 reference_audio 驱动第 2..N 幕；
    - 统一各幕主动 RMS 响度并以平滑淡入淡出和气口停顿拼接，杜绝长片后半段音色突变。
    """
    cleaned = [t.strip() for t in act_texts if str(t or "").strip()]
    if not cleaned:
        raise ValueError("act_texts 不能为空")

    acts_dir = work_dir / "acts"
    acts_dir.mkdir(parents=True, exist_ok=True)
    ref_uri = _extract_reference_audio_data_uri(reference_audio_path) if (reference_audio_path and reference_audio_path.exists()) else ""

    segments: List[np.ndarray] = []
    manifest_acts: List[Dict[str, Any]] = []
    target_rms = 0.0
    cursor = 0.0
    fade_n = max(1, int(round(sr * 0.012)))
    gap = np.zeros(max(0, int(round(sr * pause_sec))), dtype=np.float32)

    for idx, raw_act in enumerate(cleaned, start=1):
        spoken = apply_pronunciation_map(raw_act, pronunciation)
        tone = act_tones[idx-1] if idx <= len(act_tones) else ""
        if edge_voice:
            act_wav = acts_dir / f"act_{idx:02d}.mp3"
            _, speed, pitch = TONES.get(tone, ("", 0, 0))
            rate = int(edge_rate.rstrip("%")) + speed
            _synthesize_edge(spoken, act_wav, edge_voice, f"{rate:+d}%", pitch=f"{pitch:+d}Hz")
        else:
            act_wav = acts_dir / f"act_{idx:02d}.wav"
            _synthesize_seed_audio_1_5(
                text=spoken, out_audio=act_wav, style=_tone_style(style, tone),
                reference_audio_url=ref_uri,
            )
            if not ref_uri:
                ref_uri = _extract_reference_audio_data_uri(act_wav)

        samples = _trim_edges(_read_mono_f32(act_wav, sr=sr), sr=sr)
        if idx == 1:
            target_rms = _active_rms(samples)
        else:
            samples = _match_rms(samples, target_rms)

        if samples.size > fade_n * 2:
            ramp = np.linspace(0.0, 1.0, fade_n, dtype=np.float32)
            samples[:fade_n] *= ramp
            samples[-fade_n:] *= ramp[::-1]

        dur = samples.size / float(sr)
        manifest_acts.append(
            {
                "act": idx,
                "raw_text": raw_act,
                "spoken_text": spoken,
                "audio_path": str(act_wav.resolve()),
                "start_sec": round(cursor, 4),
                "end_sec": round(cursor + dur, 4),
                "duration_sec": round(dur, 4),
                "tone": tone,
                "cloned_from_act1": not edge_voice and idx > 1 and not reference_audio_path,
            }
        )
        segments.append(samples)
        cursor += dur
        if idx < len(cleaned) and gap.size > 0:
            segments.append(gap)
            cursor += pause_sec

    stitched = np.concatenate(segments) if segments else np.zeros(sr, dtype=np.float32)
    out_wav = _write_mono_wav(stitched, work_dir / "continuous_voice.wav", sr=sr)
    (acts_dir / "manifest.json").write_text(
        json.dumps(
            {
                "sr": sr,
                "style": edge_voice or style,
                "pause_sec": pause_sec,
                "audio_path": str(out_wav.resolve()),
                "acts": manifest_acts,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return SynthesisResult(
        audio_path=out_wav,
        duration_sec=round(stitched.size / float(sr), 4),
        provider_used="edge" if edge_voice else "seed_audio",
        word_bounds=[],
        note=f"Edge-TTS ({edge_voice}) · 分幕语速与音调" if edge_voice else f"Doubao-Seed-Audio-1.5 多幕音色克隆（{len(cleaned)} 幕 · 首幕锁定 + RMS 统一）",
        act_spans=[(float(a["start_sec"]), float(a["end_sec"])) for a in manifest_acts],
    )


def patch_voice_segment(
    base_audio: Path,
    start_sec: float,
    end_sec: float,
    new_text: str,
    out_audio: Path,
    *,
    reference_audio: Path | None = None,
    tts_provider: str = "auto",
    speaker: str = "susu_female",
    voice: str = "zh-CN-XiaoxiaoNeural",
    rate: str = "+14%",
    resource_id: str = "",
    pronunciation: Dict[str, str] | bool | None = None,
    crossfade_ms: float = 18.0,
    sr: int = 24000,
) -> Dict[str, Any]:
    """
    局部重配单句/片段并无缝拼接回原音轨：
    - 默认抽取原音轨（或 reference_audio）前 10 秒做音色参考；
    - 对新片段应用读音词典、去首尾静音、匹配原音轨主动 RMS 响度，并用余弦交叉淡变无缝替换 [start_sec, end_sec]。
    """
    if not base_audio.exists():
        raise FileNotFoundError(f"找不到原始配音文件: {base_audio}")
    clean_text = str(new_text or "").strip()
    if not clean_text:
        raise ValueError("补录文本 new_text 不能为空")
    if start_sec < 0 or end_sec <= start_sec:
        raise ValueError(f"无效的替换区间 [{start_sec}, {end_sec}]")

    base_samples = _read_mono_f32(base_audio, sr=sr)
    total_old = base_samples.size / float(sr)
    s_idx = max(0, min(base_samples.size, int(round(start_sec * sr))))
    e_idx = max(s_idx, min(base_samples.size, int(round(end_sec * sr))))

    patch_dir = out_audio.parent / f"_patch_{uuid.uuid4().hex[:6]}"
    patch_dir.mkdir(parents=True, exist_ok=True)
    try:
        spoken = apply_pronunciation_map(clean_text, pronunciation)
        req = (tts_provider or "auto").lower().strip()
        if req == "auto":
            req = "seed_audio" if _has_ark_key() else ("doubao" if _has_doubao_key() else "edge")

        if req == "seed_audio" and _has_ark_key():
            ref_src = reference_audio if (reference_audio and reference_audio.exists()) else base_audio
            ref_uri = _extract_reference_audio_data_uri(ref_src)
            clip_path = patch_dir / "clip.wav"
            _synthesize_seed_audio_1_5(spoken, clip_path, style=speaker or "susu_female", reference_audio_url=ref_uri)
            provider_used = "seed_audio"
        elif req == "doubao" and _has_doubao_key():
            clip_path = patch_dir / "clip.mp3"
            m_r = re.search(r"([+-]?\d+)", str(rate))
            rate_num = max(-50, min(50, int(m_r.group(1)))) if m_r else 8
            _synthesize_doubao(spoken, clip_path, speaker=speaker, resource_id=resource_id, speech_rate=rate_num)
            provider_used = "doubao"
        else:
            clip_path = patch_dir / "clip.mp3"
            _synthesize_edge(spoken, clip_path, voice=voice, rate=rate)
            provider_used = "edge"

        clip_samples = _trim_edges(_read_mono_f32(clip_path, sr=sr), sr=sr)
        target_rms = _active_rms(base_samples[s_idx:e_idx]) or _active_rms(base_samples)
        clip_samples = _match_rms(clip_samples, target_rms)

        head = base_samples[:s_idx]
        tail = base_samples[e_idx:]
        xf = max(0, int(round(sr * (crossfade_ms / 1000.0))))

        def _join(a: np.ndarray, b: np.ndarray) -> np.ndarray:
            if a.size == 0:
                return b
            if b.size == 0:
                return a
            n = min(xf, a.size // 2, b.size // 2)
            if n <= 1:
                return np.concatenate([a, b])
            t = np.linspace(0.0, np.pi * 0.5, n, dtype=np.float32)
            fade_out = np.cos(t) ** 2
            fade_in = np.sin(t) ** 2
            mid = a[-n:] * fade_out + b[:n] * fade_in
            return np.concatenate([a[:-n], mid, b[n:]])

        merged = _join(_join(head, clip_samples), tail)
        _write_mono_wav(merged, out_audio, sr=sr)
        new_dur = clip_samples.size / float(sr)
        old_dur = (e_idx - s_idx) / float(sr)
        return {
            "audio_path": str(out_audio.resolve()),
            "provider_used": provider_used,
            "spoken_text": spoken,
            "old_span": [round(s_idx / float(sr), 4), round(e_idx / float(sr), 4)],
            "new_span": [round(s_idx / float(sr), 4), round(s_idx / float(sr) + new_dur, 4)],
            "delta_sec": round(new_dur - old_dur, 4),
            "old_total_dur": round(total_old, 4),
            "total_dur": round(merged.size / float(sr), 4),
        }
    finally:
        shutil.rmtree(patch_dir, ignore_errors=True)


def synthesize_continuous_voice(
    full_text: str,
    work_dir: Path,
    tts_provider: str = "auto",
    voice: str = "zh-CN-XiaoxiaoNeural",
    rate: str = "+14%",
    speaker: str = "susu_female",
    resource_id: str = "",
    custom_audio: Path | None = None,
    max_target_dur: float = 56.0,
    allow_fallback: bool = True,
    pronunciation: Dict[str, str] | bool | None = None,
    act_texts: Sequence[str] | None = None,
    reference_audio_path: Path | None = None,
    auto_split_chars: int = 190,
    act_tones: Sequence[str] = (),
) -> SynthesisResult:
    """
    统一配音路由：
    - 传入 custom_audio：直接导入外置干声；
    - tts_provider='auto'：若配置了 ARK_API_KEY 优先用 Seed-Audio-1.5，其次豆包，否则零密钥 Edge-TTS；
    - Seed-Audio-1.5 面对多幕或长文本（>auto_split_chars 字）自动拆幕并用首幕 reference_audio 全程克隆音色；
    - 所有 TTS 引擎自动经过读音纠音词典（仅改口播，不改显示字幕）。
    """
    work_dir.mkdir(parents=True, exist_ok=True)
    if custom_audio and custom_audio.exists():
        ext = custom_audio.suffix.lower() or ".mp3"
        dest = work_dir / f"continuous_voice{ext}"
        shutil.copy2(custom_audio, dest)
        return SynthesisResult(
            audio_path=dest,
            duration_sec=get_audio_duration(dest),
            provider_used="custom_audio",
            word_bounds=[],
            note=f"使用外置干声: {custom_audio.name}",
        )

    requested = (tts_provider or "auto").lower().strip()
    note = ""

    if requested == "auto":
        if _has_ark_key():
            requested = "seed_audio"
        elif _has_doubao_key():
            requested = "doubao"
        else:
            requested = "edge"
            note = "未检测到火山方舟/豆包密钥，自动使用免费 Edge-TTS"

    if reference_audio_path and (not reference_audio_path.is_file() or requested != "seed_audio" or not _has_ark_key()):
        raise ValueError("--voice-ref 需要本地参考音频与可用的 Seed-Audio 配置")
    if requested == "seed_audio" and not _has_ark_key():
        if allow_fallback:
            requested = "edge"
            note = "未配置 ARK_API_KEY，已自动降级为免费 Edge-TTS（可在 .env 中填入密钥启用 Seed-Audio-1.5）"
        else:
            raise RuntimeError("未在 .env 中配置 ARK_API_KEY")

    if requested == "doubao" and not _has_doubao_key():
        if allow_fallback:
            requested = "edge"
            note = "未配置豆包 TTS 密钥，已自动降级为免费 Edge-TTS"
        else:
            raise RuntimeError("未在 .env 中配置豆包 TTS 密钥")

    spoken_full = apply_pronunciation_map(full_text, pronunciation)
    if requested == "edge" and any(act_tones) and act_texts:
        return synthesize_multi_act_voice(act_texts, work_dir, pronunciation=pronunciation,
            pause_sec=.21, act_tones=act_tones, edge_voice=voice, edge_rate=rate)

    if requested == "seed_audio":
        acts = [t.strip() for t in (act_texts or []) if str(t or "").strip()]
        if len(acts) <= 1 and len(full_text.strip()) > auto_split_chars:
            acts = split_text_into_acts(full_text, max_chars_per_act=auto_split_chars)
        if len(acts) >= 2:
            return synthesize_multi_act_voice(
                act_texts=acts,
                work_dir=work_dir,
                style=speaker or "susu_female",
                pronunciation=pronunciation,
                reference_audio_path=reference_audio_path, act_tones=act_tones,
            )

        voice_wav = work_dir / "continuous_voice.wav"
        ref_uri = (
            _extract_reference_audio_data_uri(reference_audio_path)
            if (reference_audio_path and reference_audio_path.exists())
            else ""
        )
        _synthesize_seed_audio_1_5(
            text=spoken_full,
            out_audio=voice_wav,
            style=_tone_style(speaker or "susu_female", act_tones[0] if act_tones else ""),
            reference_audio_url=ref_uri,
        )
        raw_d = get_audio_duration(voice_wav)
        if max_target_dur > 0 and raw_d > max_target_dur:
            tempo = min(1.22, round(raw_d / max(20.0, max_target_dur - 4.0), 3))
            fitted = work_dir / "continuous_voice_fit.wav"
            ff_exe = imageio_ffmpeg.get_ffmpeg_exe()
            subprocess.run(
                [ff_exe, "-y", "-i", str(voice_wav), "-af", f"atempo={tempo}", str(fitted)],
                check=True,
                capture_output=True,
            )
            voice_wav = fitted
            raw_d = get_audio_duration(voice_wav)
        return _trim_lead(SynthesisResult(
            audio_path=voice_wav,
            duration_sec=raw_d,
            provider_used="seed_audio",
            word_bounds=[],
            note=note or "Doubao-Seed-Audio-1.5 情感人声",
        ))

    if requested == "doubao":
        voice_mp3 = work_dir / "continuous_voice.mp3"
        rate_num = 8
        m_r = re.search(r"([+-]?\d+)", str(rate))
        if m_r:
            rate_num = max(-50, min(50, int(m_r.group(1))))
        bounds = _synthesize_doubao(
            text=spoken_full,
            out_mp3=voice_mp3,
            speaker=speaker,
            resource_id=resource_id,
            speech_rate=rate_num,
        )
        return _trim_lead(SynthesisResult(
            audio_path=voice_mp3,
            duration_sec=get_audio_duration(voice_mp3),
            provider_used="doubao",
            word_bounds=bounds,
            note=note or "火山引擎豆包语音合成",
        ))

    # 默认 / 降级：免费 Edge-TTS
    voice_mp3 = work_dir / "continuous_voice.mp3"
    bounds = _synthesize_edge(full_text=spoken_full, out_mp3=voice_mp3, voice=voice, rate=rate)
    return _trim_lead(SynthesisResult(
        audio_path=voice_mp3,
        duration_sec=get_audio_duration(voice_mp3),
        provider_used="edge",
        word_bounds=bounds,
        note=note or f"Edge-TTS ({voice})",
    ))
