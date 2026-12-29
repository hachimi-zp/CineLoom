import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from src.audio.lip_sync import attach_lips, mouth_levels
from src.engine.timeline import build_voice_and_timeline
from src.engine.validator import validate_project
from tests.portrait_stage_checks import PortraitStageChecks


class TestDialogue(PortraitStageChecks, unittest.TestCase):
    filename = "claude_dialogue.json"
    field = "dialogue_stage"
    renderer = "CineDialogue"
    bgm = "none"
    total = (17, 18)
    span = (2, 4)
    layouts = ["portrait", "duet", "chart", "experiment", "duet", "timeline"]

    def test_envelope(self):
        self.assertEqual([], mouth_levels(np.array([])))
        self.assertEqual([0, 0], mouth_levels(np.zeros(801)))
        levels = mouth_levels(np.repeat([0., 0., .2, .2, 0., 0.], 800))
        self.assertEqual((0, 0), (levels[0], levels[-1]))
        self.assertGreater(levels[2], 75)

    def test_dry_track(self):
        voice = Path("speech.wav")
        bundle = build_voice_and_timeline(self.project, Path("."), custom_audio=voice)
        self.assertEqual(voice, bundle.voice_audio)
        self.assertEqual([b["line"] for b in self.boards], [s.raw_text for s in bundle.subtitles])
        scenes = bundle.timed_scenes
        pcm = np.zeros(round(24000*bundle.total_dur))
        pcm[:round(24000*scenes[0].end_sec)] = .2
        with patch("src.audio.lip_sync.decode_mono_pcm", return_value=pcm):
            attach_lips(scenes, voice)
        self.assertGreater(max(scenes[0].composition[self.field]["levels"]), 80)
        self.assertEqual(0, max(scenes[1].composition[self.field]["levels"]))

    def test_bad_tracks(self):
        self.boards[0].update(levels=[110], cues=[{"at": -1}], speaker=2)
        self.boards[3]["values"] = [0, 100]
        errors = str(validate_project(self.project).errors)
        for key in ("levels", "cues", "speaker", "values"):
            self.assertIn(self.field + "." + key, errors)
