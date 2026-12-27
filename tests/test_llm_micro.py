"""Integration checks for the inference microscope and its poster."""
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from src.engine.cover_builder import build_vertical_cover_html
from src.engine.stage_builder import build_master_stage_html, file_to_data_uri
from src.engine.timeline import build_voice_and_timeline
from src.engine.validator import validate_project
from src.renderer.scene_cache import compute_scene_cache_entries


LAYOUTS = ("enter_hook", "token_shatter", "embedding_galaxy",
           "attention_web", "softmax_slot", "storm_finale")


class TestMicroStage(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.files = [self.root / f"{i}.png" for i in range(4)]
        for i, path in enumerate(self.files):
            Image.new("RGB", (12, 24), (20 * i, 120, 220)).save(path)
        self.cfg = {
            "layout": "enter_hook", "src": str(self.files[0]), "guide_src": str(self.files[1]),
            "cast": [{"src": str(self.files[2]), "name": "GPT"}],
        }
        self.project = {
            "title": "Micro", "audio_mode": "beat_sync", "bpm": 120,
            "scenes": [{"scene_id": "hybrid", "beats": 4, "composition": {"micro_stage": self.cfg}}],
            "cover": {"theme": "micro_poster", "cast": [{"src": str(self.files[3])}]},
        }

    def test_bundle_and_asset_hashes(self):
        bundle = build_voice_and_timeline(self.project, self.root / "work")
        html = build_master_stage_html(self.project, bundle.timed_scenes, [], bundle.total_dur)
        self.assertLess(html.index("global.CineCyber"), html.index("global.CineLlmMicro ="))
        self.assertLess(html.index("global.CineLlmMicro ="), html.index("global.CineHybridEngine ="))
        for path in self.files[:3]:
            self.assertIn(file_to_data_uri(path), html)

        def cache_key():
            entries = compute_scene_cache_entries(
                self.project, bundle.timed_scenes, [], 60, 30, 1920, 1080, "16:9")
            return entries[0].cache_key

        previous = cache_key()
        self.assertEqual(previous, cache_key())
        for path in self.files[:3]:
            Image.new("RGB", (12, 24), "red").save(path)
            current = cache_key()
            self.assertNotEqual(previous, current, path)
            previous = current

    def test_poster(self):
        self.project["cover"].update(title="</script>回车", sub="<unsafe>")
        html = build_vertical_cover_html(self.project)
        self.assertIn("CineLlmMicro.render", html)
        self.assertIn("setViewport(1080,1440,'3:4')", html)
        self.assertIn('"layout": "micro_poster"', html)
        self.assertIn(file_to_data_uri(self.files[3]), html)
        self.assertIn(r"\u003c/script>回车", html)
        self.assertNotIn("</script>回车", html)
        self.assertNotIn("<unsafe>", html)

    def test_scene_layouts(self):
        for layout in LAYOUTS:
            with self.subTest(layout=layout):
                self.cfg["layout"] = layout
                report = validate_project(self.project)
                self.assertTrue(report.ok, report.errors)
        for invalid in ("micro_poster", "unknown", None):
            self.cfg["layout"] = invalid
            report = validate_project(self.project)
            self.assertTrue(any("micro_stage.layout" in e for e in report.errors))

    def test_missing_assets(self):
        self.cfg.update(src="missing-source.png", guide_src="missing-guide.png",
                        cast=[{"src": "missing-member.png"}])
        self.project["cover"]["cast"] = [{"src": "missing-cover.png"}]
        report = validate_project(self.project)
        self.assertFalse(report.ok)
        self.assertCountEqual(report.missing_assets, [
            "missing-source.png", "missing-guide.png", "missing-member.png", "missing-cover.png"])
        for field in ("micro_stage.src", "micro_stage.guide_src", "micro_stage.cast[0].src",
                      "cover.cast[0].src"):
            self.assertTrue(any(field in e for e in report.errors), field)
