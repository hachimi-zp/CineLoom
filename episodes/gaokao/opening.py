"""Assemble the 20s opening from the archived dry narration. No TTS required."""
import subprocess
import sys
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

RATE = 48000
# Original in/out, new in. Cut in pauses on each side of a phrase.
EDITS = [(0, 3.32, 0), (9.55, 12.56, 3.36), (65.95, 67.95, 6.43),
         (78.48, 80.32, 8.44), (80.96, 87.34, 10.45), (15.65, 18.04, 17.14)]


def assemble(target):
    raw = subprocess.check_output([
        imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", str(Path(__file__).with_name("voice.flac")),
        "-t", "88", "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"])
    source = np.frombuffer(raw, "<i2")
    track = np.zeros(20*RATE, dtype="<i2")
    fade = np.linspace(0, 1, RATE//100)
    for start, end, dest in EDITS:
        clip = source[round(start*RATE):round(end*RATE)].copy()
        clip[:len(fade)] = clip[:len(fade)] * fade
        clip[-len(fade):] = clip[-len(fade):] * fade[::-1]
        offset = round(dest*RATE)
        track[offset:offset+len(clip)] = clip
    target.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(target), "wb") as wav:
        wav.setparams((1, 2, RATE, 0, "NONE", ""))
        wav.writeframes(track.tobytes())


if __name__ == "__main__":
    assemble(Path(sys.argv[1]) if len(sys.argv)>1 else Path("output/gaokao15-voice.wav"))
