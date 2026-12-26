"""Unit tests for the CineLoom Cyber-Cinema stage engine (cyber_stage & cyber_poster)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from src.engine.cover_builder import build_vertical_cover_html
from src.engine.stage_builder import build_master_stage_html
from src.engine.timeline import build_voice_and_timeline
from src.renderer.scene_cache import compute_scene_cache_entries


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
