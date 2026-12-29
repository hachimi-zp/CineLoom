"""Checks across the V10/V11 boundary using the same timed project."""
import json
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

import numpy as np

import app
from src.audio.micro_sfx import project_effects
from src.config import PRESETS_DIR
from src.engine.timeline import build_voice_and_timeline
from src.engine.validator import validate_project


class StageIntegration(unittest.TestCase):
    def setUp(self):
        self.project = json.loads((PRESETS_DIR / "parallel_pens.json").read_text(encoding="utf8"))

    def test_mixed_preview(self):
        self.assertFalse(validate_project(self.project).errors)
        with app.app.test_client() as client:
            res = client.post("/api/preview-stage", json=dict(project=self.project, fps=60, shutter_angle=0))
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["total_dur"], 14)
        self.assertEqual([s["start"] for s in data["scenes"]], [0, 3.5, 6.5, 9.5])
        for marker in ('"fps": 60', '"shutter_angle": 0', 'CineSpace.render', 'CineComic',
                       'CineDialogue', 'CineSpatialBoard', 'CinePortrait'):
            self.assertIn(marker, data["html"])

    def test_effects_share_one_stereo_bus(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            bundle = build_voice_and_timeline(self.project, root)
            self.assertIsNone(bundle.voice_audio)
            self.assertIsNone(project_effects(self.project, bundle, root, enabled=False))
            output = project_effects(self.project, bundle, root)
            with wave.open(str(output)) as f:
                self.assertEqual((f.getframerate(), f.getnchannels()), (48000, 2))
                data = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2").reshape(-1, 2)
            self.assertGreater(np.abs(data[:48000]).max(), 100)
            self.assertGreater(np.abs(data[-4*48000:]).max(), 100)
            self.assertLess(np.abs(data).max(), 32767)
            self.assertIsNone(bundle.voice_audio)

    def test_space_audio_preview_obeys_master_switch(self):
        project = json.loads((PRESETS_DIR / "space_presenters.json").read_text(encoding="utf8"))
        with tempfile.TemporaryDirectory() as folder, patch.object(app, "OUTPUT_DIR", Path(folder)), \
                app.app.test_client() as client:
            res = client.post("/api/preview-audio", json={"project":project, "micro_sfx":False})
            self.assertEqual(res.status_code, 400)
            res = client.post("/api/preview-audio", json={"project":project, "fps":60})
            self.assertEqual(res.status_code, 200)
            self.assertTrue(res.get_json()["audio_url"].endswith("/micro_sfx.wav"))
