"""Preview envelope and lightweight onset hints, independent of the project beat grid."""

import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np


def _samples(path: Path):
    ext = path.suffix.lower()
    if ext == ".wav":
        try:
            with wave.open(str(path), "rb") as stream:
                dtype = {1: "u1", 2: "<i2", 4: "<i4"}.get(stream.getsampwidth())
                if dtype:
                    data = stream.readframes(stream.getnframes())
                    pcm = np.frombuffer(data, dtype=dtype).astype(np.float32)
                    if dtype == "u1":
                        pcm -= 128
                    return pcm.reshape(-1, stream.getnchannels()).mean(axis=1), stream.getframerate()
        except wave.Error:
            pass  # Float / extended WAV, or 24-bit PCM below.

    rate = 16000
    # Force an audio demuxer so a disguised playlist cannot open other resources.
    fmt = {".m4a": "mov"}.get(ext, ext.lstrip("."))
    pcm = subprocess.run(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-nostdin", "-protocol_whitelist", "file",
         "-f", fmt, "-i", str(path), "-vn", "-ac", "1", "-ar", str(rate), "-f", "s16le", "pipe:1"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60, check=True,
    ).stdout
    return np.frombuffer(pcm, dtype="<i2").astype(np.float32), rate


def audio_peaks(path: Path, bins: int):
    samples, rate = _samples(path)
    if not len(samples) or rate <= 0:
        raise ValueError("音频为空")
    bins = max(64, min(1200, bins))
    np.abs(samples, out=samples)
    # Repeated indices give one sample per bin even for very short clips.
    edges = np.arange(bins, dtype=np.int64) * len(samples) // bins
    peaks = np.maximum.reduceat(samples, edges)
    if peaks.max():
        peaks /= peaks.max()

    hop = max(1, round(rate * .02))
    energy = np.add.reduceat(samples, np.arange(0, len(samples), hop)) / hop
    flux = np.maximum(0, np.diff(energy, prepend=0.0))
    threshold = flux.mean() + 1.5 * flux.std()
    beats = []
    for i in np.flatnonzero((flux > threshold) & (flux >= np.r_[0, flux[:-1]]) & (flux > np.r_[flux[1:], 0])):
        t = int(i) * hop / rate
        if not beats or t - beats[-1] >= .14:
            beats.append(round(t, 4))
            if len(beats) >= 1200:
                break
    return dict(duration_sec=len(samples) / rate, bins=bins, peaks=peaks.tolist(), beats=beats)
