"""Regression checks for shared atlas captions, motion sampling and MG layers."""
import json
import tempfile
import unittest
from pathlib import Path

from src.config import PRESETS_DIR
from src.engine.director_review import review_project, review_shots
from src.engine.exporter import export_publish_pack
from src.engine.timeline import build_preview_timeline, build_voice_and_timeline


def preset(name):
    return json.loads((PRESETS_DIR / (name + ".json")).read_text(encoding="utf-8"))


class AtlasIntegration(unittest.TestCase):
    def test_silent_caption_export(self):
        doc = preset("v12_lab")
        duration, scenes, subs = build_preview_timeline(doc)
        self.assertEqual(len(subs), 7)
        self.assertEqual(subs[0].start_sec, 0)
        self.assertAlmostEqual(subs[-1].end_sec, 22.05)
        with tempfile.TemporaryDirectory() as d:
            result = build_voice_and_timeline(doc, Path(d))
            self.assertEqual(result.subtitles, subs)
            pack = export_publish_pack(doc, scenes, subs, duration, Path(d), "lab")
            srt = Path(pack["srt_path"]).read_text(encoding="utf-8")
            self.assertEqual(srt.count("-->"), 7)
            self.assertIn("00:00:22,050", srt)

    def test_no_subtitles_no_file(self):
        doc = preset("v12_lab")
        for scene in doc["scenes"]:
            scene["composition"]["atlas_stage"].pop("caption")
        duration, scenes, subs = build_preview_timeline(doc)
        with tempfile.TemporaryDirectory() as d:
            pack = export_publish_pack(doc, scenes, subs, duration, Path(d), "no_caption")
            self.assertFalse(pack["srt_path"])
            self.assertFalse(list(Path(d).glob("*.srt")))

    def test_windows_override_caption_and_preserve_gaps(self):
        doc = preset("v12_card_graphics")
        stage = doc["scenes"][0]["composition"]["atlas_stage"]
        stage["timed_captions"] = [dict(text="甲", start=.1, end=.8), dict(text="乙", start=2, end=3)]
        for mode in ("silent", "dialogue"):
            doc["audio_mode"] = mode
            _, _, subs = build_preview_timeline(doc)
            self.assertEqual([(s.start_sec, s.end_sec) for s in subs], [(.1, .8), (2, 3)])

    def test_review_all_follow_shots(self):
        _, scenes, _ = build_preview_timeline(preset("v11_prompt_journey"))
        seen = 0
        for scene in scenes:
            flight = scene.composition["atlas_stage"].get("flight")
            if flight:
                seen += 1
                rows = review_shots(scene)
                times = [s["time_sec"] for s in rows]
                self.assertEqual(times, sorted(set(times)))
                landing = scene.start_sec + flight["duration"]
                self.assertTrue(any(scene.start_sec < t < landing-.1 for t in times))
                for side in (-1, 1):
                    self.assertTrue(any(0 < side*(t-landing) < .1 for t in times))
        self.assertEqual(seen, 9)

    def test_layer_clock_and_review(self):
        doc = preset("v12_card_graphics")
        stage = doc["scenes"][0]["composition"]["atlas_stage"]
        stage["word_marks"] = [dict(text="复核", t=4)]
        layer = stage["nodes"][0]["graphics"][-1]
        del layer["t"]
        layer["on_word"] = "复核"
        _, scenes, _ = build_preview_timeline(doc)
        stamp = scenes[0].composition["atlas_stage"]["nodes"][0]["graphics"][-1]
        self.assertEqual(stamp["start"], 4)
        self.assertTrue(any("图形完成" in r["reason"] for r in review_project(doc)["shots"]))

    def test_reject_invalid_layers(self):
        for change in (dict(type="unknown"), dict(duration=-1), dict(w=0), dict(x=float("nan")), dict(t=5.99)):
            doc = preset("v12_card_graphics")
            doc["scenes"][0]["composition"]["atlas_stage"]["nodes"][0]["graphics"][0].update(change)
            with self.assertRaisesRegex(ValueError, "atlas_stage"):
                build_preview_timeline(doc)
