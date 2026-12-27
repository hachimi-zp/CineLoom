"""Integration checks for the Crimson Verdict stage and cover."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from src.engine.cover_builder import build_vertical_cover_html
from src.engine.stage_builder import build_master_stage_html, file_to_data_uri
from src.engine.timeline import build_preview_timeline
from src.engine.validator import validate_project
from src.renderer.browser import find_browser_executable
from src.renderer.scene_cache import compute_scene_cache_entries
from src.renderer.snapshot import render_project_snapshots


LAYOUTS = ("verdict_hook", "clipping_slash", "duel_shatter", "wall_collapse",
           "human_spark", "verdict_outro")


class TestMythShatter(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.paths = [self.root / f"cast{i}.png" for i in range(5)]
        for i, path in enumerate(self.paths):
            Image.new("RGB", (16, 28), (20*i, 180, 210)).save(path)
        self.stage = {
            "layout": "verdict_hook", "title": "【七次】", "src": str(self.paths[0]),
            "guide_src": str(self.paths[1]), "character": {"src": str(self.paths[2])},
            "cast": [{"name": "A", "src": str(self.paths[3])}],
        }
        self.cover = {"theme": "shatter_poster", "cast": [{"src": str(self.paths[4])}]}
        self.project = {
            "title": "七次", "audio_mode": "beat_sync", "bpm": 120,
            "scenes": [{"scene_id": "hybrid", "beats": 4,
                        "composition": {"shatter_stage": self.stage}}],
            "cover": self.cover,
        }

    def test_layouts(self):
        for layout in LAYOUTS:
            self.stage["layout"] = layout
            self.assertEqual([], validate_project(self.project).errors, layout)
        for layout in ("shatter_poster", None, "other"):
            self.stage["layout"] = layout
            self.assertIn("shatter_stage.layout", str(validate_project(self.project).errors))

    def test_missing_images(self):
        for path in self.paths:
            path.unlink()
        report = validate_project(self.project)
        self.assertCountEqual(report.missing_assets, map(str, self.paths))
        for field in ("shatter_stage.src", "shatter_stage.guide_src", "shatter_stage.character.src",
                      "shatter_stage.cast[0].src", "cover.cast[0].src"):
            self.assertIn(field, str(report.errors))

    def test_stage_and_cache(self):
        duration, scenes, subs = build_preview_timeline(self.project)
        html = build_master_stage_html(self.project, scenes, subs, duration)
        self.assertLess(html.index("global.CineLlmMicro ="), html.index("global.CineMythShatter ="))
        self.assertLess(html.index("global.CineMythShatter ="), html.index("global.CineHybridEngine ="))

        def key():
            return compute_scene_cache_entries(
                self.project, scenes, subs, 60, 30, 1920, 1080, "16:9")[0].cache_key

        for path in self.paths[:4]:
            self.assertIn(file_to_data_uri(path), html)
            before = key()
            Image.new("RGB", (16, 28), "red").save(path)
            self.assertNotEqual(before, key(), path)

    def test_poster(self):
        self.cover.update(title="</script>【七次】", myth_banner="<tag>")
        for field in ("cast", "assets"):
            if field == "assets":
                self.cover["assets"] = self.cover.pop("cast")
            html = build_vertical_cover_html(self.project)
            self.assertIn("CineMythShatter.render", html)
            self.assertIn("setViewport(1080,1440,'3:4')", html)
            self.assertIn('"layout": "shatter_poster"', html)
            self.assertIn(file_to_data_uri(self.paths[4]), html)
            self.assertIn(r"\u003c/script>【七次】", html)
            self.assertNotIn("<tag>", html)

    def test_javascript(self):
        node = shutil.which("node")
        if node:
            script = Path(__file__).resolve().parents[1] / "web/stage/myth_shatter.js"
            subprocess.run([node, "--check", str(script)], check=True)
            return
        try:
            find_browser_executable()
        except FileNotFoundError:
            self.skipTest("No Node or Chromium installed")
        render_project_snapshots(self.project, "both", self.root, include_cover=False)
        for aspect in ("16x9", "9x16"):
            with Image.open(self.root / f"scene_01_{aspect}.jpg") as frame:
                # The cyan test portrait must have made it through preload and dispatch.
                sample = frame.resize((96, 96))
                pixels = sample.get_flattened_data() if hasattr(sample, "get_flattened_data") else sample.getdata()
                self.assertTrue(any(b > 135 and g > 115 and r < 105 for r, g, b in pixels), aspect)
