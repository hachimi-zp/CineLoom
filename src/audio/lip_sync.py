"""30 Hz, seekable mouth-opening tracks from dry narration."""
from pathlib import Path
import numpy as np

from .aligner import decode_mono_pcm


def mouth_levels(samples: np.ndarray, rate: int = 24000) -> list[int]:
    """Measure RMS around each frame, gate silence and tame loud consonants."""
    if not len(samples):
        return []
    hop = rate // 30
    frames = np.pad(samples, (0, (-len(samples)) % hop)).reshape(-1, hop)
    rms = np.sqrt(np.mean(frames.astype(float) ** 2, axis=1))
    peak = max(.02, float(np.percentile(rms, 90)))
    energy = np.clip((rms - .006) / peak, 0, 1) ** .64
    smooth = np.convolve(np.pad(energy, (1, 1)), [.15, .7, .15], mode="valid")
    return np.rint(100 * smooth).astype(int).tolist()


def attach_lips(scenes, voice: Path) -> None:
    rate = 24000
    pcm = decode_mono_pcm(voice, rate)
    for scene in scenes:
        stage = (scene.composition or {}).get("dialogue_stage")
        atlas = (scene.composition or {}).get("atlas_stage")
        if atlas and (atlas.get("take") or any(a["type"] == "gesture" for a in atlas.get("actions", []))):
            stage = atlas
        if stage:
            start, end = round(scene.start_sec * rate), round(scene.end_sec * rate)
            stage["levels"] = mouth_levels(pcm[start:end], rate) or [0]
