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
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

import edge_tts
import imageio_ffmpeg
import requests

from ..config import DOUBAO_RECOMMENDED_SPEAKERS, SEED_AUDIO_STYLES, reload_env
from .aligner import WordBound


@dataclass
class SynthesisResult:
    audio_path: Path
    duration_sec: float
    provider_used: str
    word_bounds: List[WordBound]
    note: str = ""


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
) -> List[WordBound]:
    comm = edge_tts.Communicate(text=full_text, voice=voice, rate=rate)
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


def _synthesize_edge(full_text: str, out_mp3: Path, voice: str, rate: str, max_retries: int = 4) -> List[WordBound]:
    last_exc: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            bounds = _run_coro_safe(_edge_tts_continuous_async(full_text, out_mp3, voice, rate))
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
) -> SynthesisResult:
    """
    统一配音路由：
    - 传入 custom_audio：直接导入外置干声；
    - tts_provider='auto'：若配置了 ARK_API_KEY 优先用 Seed-Audio-1.5，其次豆包，否则零密钥 Edge-TTS；
    - 显式指定 seed_audio / doubao 但未配密钥时，若 allow_fallback=True 则优雅降级为 Edge-TTS。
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

    if requested == "seed_audio":
        voice_wav = work_dir / "continuous_voice.wav"
        _synthesize_seed_audio_1_5(text=full_text, out_audio=voice_wav, style=speaker or "susu_female")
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
        return SynthesisResult(
            audio_path=voice_wav,
            duration_sec=raw_d,
            provider_used="seed_audio",
            word_bounds=[],
            note=note or "Doubao-Seed-Audio-1.5 情感人声",
        )

    if requested == "doubao":
        voice_mp3 = work_dir / "continuous_voice.mp3"
        rate_num = 8
        m_r = re.search(r"([+-]?\d+)", str(rate))
        if m_r:
            rate_num = max(-50, min(50, int(m_r.group(1))))
        bounds = _synthesize_doubao(
            text=full_text,
            out_mp3=voice_mp3,
            speaker=speaker,
            resource_id=resource_id,
            speech_rate=rate_num,
        )
        return SynthesisResult(
            audio_path=voice_mp3,
            duration_sec=get_audio_duration(voice_mp3),
            provider_used="doubao",
            word_bounds=bounds,
            note=note or "火山引擎豆包语音合成",
        )

    # 默认 / 降级：免费 Edge-TTS
    voice_mp3 = work_dir / "continuous_voice.mp3"
    bounds = _synthesize_edge(full_text=full_text, out_mp3=voice_mp3, voice=voice, rate=rate)
    return SynthesisResult(
        audio_path=voice_mp3,
        duration_sec=get_audio_duration(voice_mp3),
        provider_used="edge",
        word_bounds=bounds,
        note=note or f"Edge-TTS ({voice})",
    )
