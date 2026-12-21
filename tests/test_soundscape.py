"""测试情绪标签驱动的电影音景合成器。"""

from __future__ import annotations

import json
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np

from src.audio.soundscape import synth_cinematic_soundscape
from src.config import PRESETS_DIR
from src.engine.timeline import build_preview_timeline


class TestSoundscape(unittest.TestCase):
    def test_mood_driven_soundscape_generates_valid_stereo_wav(self):
        preset = json.loads((PRESETS_DIR / "sushi_dingfengbo_hybrid.json").read_text(encoding="utf-8"))
        total_dur, scenes, _ = build_preview_timeline(preset)
        with tempfile.TemporaryDirectory() as td:
            out_wav = Path(td) / "soundscape.wav"
            synth_cinematic_soundscape(scenes, total_dur=12.0, out_wav=out_wav, sr=22050)
            self.assertTrue(out_wav.exists())
            with wave.open(str(out_wav), "rb") as wf:
                self.assertEqual(wf.getnchannels(), 2)
                self.assertEqual(wf.getframerate(), 22050)
                frames = wf.readframes(wf.getnframes())
            pcm = np.frombuffer(frames, dtype=np.int16)
            self.assertGreater(len(pcm), 22050 * 10)
            self.assertGreater(int(np.max(np.abs(pcm))), 1000)


if __name__ == "__main__":
    unittest.main()
