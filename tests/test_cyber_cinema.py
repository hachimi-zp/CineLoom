"""Unit tests for the CineLoom Cyber-Cinema stage engine (cyber_stage & cyber_poster)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from app import app
from src.engine.cover_builder import build_vertical_cover_html
from src.engine.stage_builder import build_master_stage_html
from src.engine.timeline import build_voice_and_timeline
from src.engine.validator import validate_project
from src.renderer.scene_cache import compute_scene_cache_entries


class TestCyberStudio(unittest.TestCase):
    def setUp(self):
        self.stage = {"layout": "pose_snap", "think_src": "character_packs/faceless/pearl/gpt_think.png",
                      "point_src": "character_packs/faceless/pearl/gpt_point.png"}
        self.project = {
            "title": "赛博分镜",
            "audio_mode": "beat_sync",
            "bpm": 120,
            "scenes": [{"scene_id": "hybrid", "beats": 4, "composition": {"cyber_stage": self.stage}}],
            "cover": {"theme": "cyber_poster", "panels": [{"src": "character_packs/faceless/pearl/gpt_stand.png"}]},
        }

    def test_valid_layouts_and_poster(self):
        for layout in ("monolith_title", "crt_terminal", "cryo_winter", "neural_burst",
                       "pose_snap", "chronicle_runway", "panoramic_gallery"):
            with self.subTest(layout=layout):
                self.stage["layout"] = layout
                report = validate_project(self.project)
                self.assertTrue(report.ok, report.errors)
                self.assertEqual(report.missing_assets, [])

    def test_invalid_layout(self):
        self.stage["layout"] = "cyber_poster"
        report = validate_project(self.project)
        self.assertFalse(report.ok)
        self.assertTrue(any("cyber_stage.layout" in error for error in report.errors))

    def test_missing_stage_and_poster_images(self):
        expected = {"cover.panels[0].src": "missing_cover.png"}
        self.project["cover"]["panels"] = [{"src": "missing_cover.png"}]
        for key in ("think_src", "point_src", "src"):
            self.stage[key] = expected[f"cyber_stage.{key}"] = f"missing_{key}.png"
        for key in ("panels", "items", "cast"):
            path = expected[f"cyber_stage.{key}[0].src"] = f"missing_{key}.png"
            self.stage[key] = [{"src": path}]
        report = validate_project(self.project)
        self.assertFalse(report.ok)
        self.assertCountEqual(report.missing_assets, expected.values())
        for field, path in expected.items():
            self.assertTrue(any(field in e and path in e for e in report.errors), field)

    def test_studio_controls_and_preview_routes(self):
        with app.test_client() as client:
            with client.get("/") as page:
                self.assertEqual(page.status_code, 200)
                html = page.get_data(as_text=True)
            for control in ("cyberLayout", "cyberFields", "coverTheme", "coverEyebrow", "coverTitle", "coverSub"):
                self.assertIn(f'id="{control}"', html)
            for label in ("赛博星门", "磷光终端", "信号冻结", "神经奇点", "双姿闪切", "编年史走秀", "极光星廊", "赛博海报"):
                self.assertIn(label, html)
            for route, marker in (("preview-stage", "pose_snap"), ("preview-cover", "cyber_poster")):
                response = client.post(f"/api/{route}", json={"project": self.project})
                self.assertEqual(response.status_code, 200)
                preview = response.get_json()["html"]
                self.assertIn(marker, preview)
                self.assertIn("data:image/png;base64,", preview)


class TestCyberCinemaStage(unittest.TestCase):
    def _make_png(self, path: Path, color: tuple[int, int, int, int]) -> Path:
        Image.new("RGBA", (32, 48), color).save(path)
        return path

    def test_cyber_stage_inlines_assets_and_bundles_engine(self):
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            p_panel = self._make_png(td_p / "panel.png", (120, 80, 220, 255))
            p_think = self._make_png(td_p / "think.png", (80, 140, 240, 255))
            p_point = self._make_png(td_p / "point.png", (240, 160, 80, 255))
            p_runway = self._make_png(td_p / "runway.png", (60, 200, 180, 255))

            project = {
                "title": "Cyber Cinema Unit Test",
                "audio_mode": "beat_sync",
                "bpm": 120.0,
                "scenes": [
                    {
                        "scene_id": "hybrid",
                        "chapter": "01",
                        "beats": 4,
                        "composition": {
                            "cyber_stage": {
                                "layout": "monolith_title",
                                "title": "七十年豪赌",
                                "panels": [{"src": str(p_panel), "name": "GPT", "debut": "2018.06"}],
                            }
                        },
                    },
                    {
                        "scene_id": "hybrid",
                        "chapter": "02",
                        "beats": 4,
                        "composition": {
                            "cyber_stage": {
                                "layout": "pose_snap",
                                "snap_fx": "gate_reveal",
                                "think_src": str(p_think),
                                "point_src": str(p_point),
                                "name": "GPT",
                            }
                        },
                    },
                    {
                        "scene_id": "hybrid",
                        "chapter": "03",
                        "beats": 4,
                        "composition": {
                            "cyber_stage": {
                                "layout": "chronicle_runway",
                                "items": [{"src": str(p_runway), "name": "GLM", "debut": "2021.03"}],
                            }
                        },
                    },
                ],
            }

            bundle = build_voice_and_timeline(project, td_p / "work")
            html = build_master_stage_html(project, bundle.timed_scenes, [], bundle.total_dur)

            self.assertIn("global.CineCyber", html)
            self.assertIn("renderChronicleRunway", html)
            self.assertIn("data:image/png;base64,", html)
            for p in (p_panel, p_think, p_point, p_runway):
                self.assertIn(json.dumps(str(p)), html)

    def test_cyber_poster_cover_renders_panels_and_escapes_script(self):
        with tempfile.TemporaryDirectory() as td:
            p_hero = self._make_png(Path(td) / "hero.png", (180, 120, 255, 255))
            project = {
                "title": "Test",
                "cover": {
                    "theme": "cyber_poster",
                    "eyebrow": "1956 ── 2026",
                    "title": "</script>七十年豪赌",
                    "sub": "14 AI MODELS",
                    "panels": [{"src": str(p_hero), "name": "GPT", "debut": "2018.06", "accent": "#C3A8FF"}],
                },
            }
            html = build_vertical_cover_html(project)
            self.assertIn("CineCyber.render", html)
            self.assertIn("data:image/png;base64,", html)
            self.assertNotIn("</script>七十年豪赌", html)
            self.assertIn("\\u003c/script>七十年豪赌", html)

    def test_scene_cache_tracks_cyber_stage_asset_updates(self):
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            art = self._make_png(td_p / "char.png", (40, 120, 220, 255))
            project = {
                "title": "Cache Track Test",
                "audio_mode": "beat_sync",
                "bpm": 120.0,
                "scenes": [
                    {
                        "scene_id": "hybrid",
                        "chapter": "01",
                        "beats": 4,
                        "composition": {
                            "cyber_stage": {
                                "layout": "panoramic_gallery",
                                "mode": "gallery_pan",
                                "cast": [{"src": str(art), "name": "DeepSeek", "debut": "2023.11"}],
                            }
                        },
                    }
                ],
            }
            bundle = build_voice_and_timeline(project, td_p / "work1")
            e1 = compute_scene_cache_entries(project, bundle.timed_scenes, [], 60, 30, 1920, 1080, "16:9")

            # Replace file bytes with same path -> cache hash must change
            self._make_png(art, (240, 90, 90, 255))
            e2 = compute_scene_cache_entries(project, bundle.timed_scenes, [], 60, 30, 1920, 1080, "16:9")
            self.assertNotEqual(e1[0].cache_key, e2[0].cache_key)


if __name__ == "__main__":
    unittest.main()
