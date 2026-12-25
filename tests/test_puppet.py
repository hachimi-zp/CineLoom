"""Articulated pose references and fallback behavior."""
import unittest

from src.engine.stage_builder import build_master_stage_html
from src.engine.timeline import build_preview_timeline
from src.engine.validator import validate_project


class TestPuppet(unittest.TestCase):
    def setUp(self):
        self.rig = {
            "width": 600, "action": "offer", "prop": [100, 250],
            "layers": [{"id": "hand", "pivot": [124, 340], "box": [0, 0, 400, 420],
                        "path": "M100 250 L200 300 L320 400Z"}],
            "front": ["hand"],
        }
        self.asset = {"src": "editorial/quill_pen.png", "puppet": self.rig}
        self.project = {"audio_mode": "silent", "scenes": [{
            "scene_id": "hybrid", "duration_sec": 2,
            "composition": {"print_stage": {"layout": "title"}, "assets": [self.asset]},
        }]}

    def test_stage_order_and_original_fallback(self):
        self.assertTrue(validate_project(self.project).ok)
        duration, scenes, subs = build_preview_timeline(self.project)
        html = build_master_stage_html(self.project, scenes, subs, duration)
        self.assertLess(html.index("global.CinePuppet ="), html.index("global.CinePrint ="))
        self.assertIn('"pivot": [124, 340]', html)
        del self.asset["puppet"]
        self.assertTrue(validate_project(self.project).ok)

    def test_missing_joint_and_bad_bounds(self):
        for spec in ({"front": ["missing"]}, {"prop": [9]}, {"width": 0}, {"wings": {}}, {"layers": []}):
            self.asset["puppet"] = dict(self.rig, **spec)
            self.assertFalse(validate_project(self.project).ok)
        self.asset["puppet"] = self.rig
        self.rig["layers"][0]["box"][2] = -1
        self.assertFalse(validate_project(self.project).ok)
