"""测试半程序化混合引擎舞台构建、经典剧本兼容、3:4 封面构建与 Web 导演台 API。"""

from __future__ import annotations

import json
import unittest

from app import app as flask_app
from src.config import PRESETS_DIR
from src.engine.cover_builder import build_vertical_cover_html
from src.engine.stage_builder import build_master_stage_html, list_available_silhouettes
from src.engine.timeline import build_preview_timeline


class TestHybridStageAndWebAPI(unittest.TestCase):
    def test_hybrid_preset_inlines_silhouettes_and_builds_stage(self):
        preset = json.loads((PRESETS_DIR / "sushi_dingfengbo_hybrid.json").read_text(encoding="utf-8"))
        total_dur, scenes, subs = build_preview_timeline(preset)
        self.assertGreater(total_dur, 20.0)
        self.assertEqual(len(scenes), 6)
        self.assertGreaterEqual(len(subs), 10)

        stage_html = build_master_stage_html(preset, scenes, subs, total_dur)
        self.assertIn("CineHybridEngine", stage_html)
        self.assertIn("data:image/svg+xml;base64,", stage_html)
        self.assertIn("silhouettes/poet_walking_rain.svg", stage_html)
        self.assertIn("__assetsReady", stage_html)

        cover_html = build_vertical_cover_html(preset)
        self.assertIn("一蓑烟雨任平生", cover_html)
        self.assertIn("data:image/svg+xml;base64,", cover_html)

    def test_classic_tagore_preset_remains_compatible(self):
        preset = json.loads((PRESETS_DIR / "v4_tagore_living.json").read_text(encoding="utf-8"))
        total_dur, scenes, subs = build_preview_timeline(preset)
        self.assertEqual(len(scenes), 6)
        self.assertEqual(scenes[0].scene_id, "courtyard_hook")

        stage_html = build_master_stage_html(preset, scenes, subs, total_dur)
        self.assertIn("CineClassicScenes", stage_html)
        self.assertIn("rainy_river_boat", stage_html)

    def test_silhouettes_library_populated(self):
        items = list_available_silhouettes()
        ids = {it["id"] for it in items}
        self.assertIn("silhouettes/poet_walking_rain.svg", ids)
        self.assertIn("silhouettes/bamboo_grove.svg", ids)
        self.assertIn("silhouettes/lighthouse.svg", ids)

    def test_web_director_api_routes(self):
        client = flask_app.test_client()
        meta = client.get("/api/meta")
        self.assertEqual(meta.status_code, 200)
        mdata = meta.get_json()
        self.assertGreaterEqual(len(mdata["presets"]), 2)
        self.assertGreaterEqual(len(mdata["silhouettes"]), 8)

        proj = mdata["presets"][0]
        p_stage = client.post("/api/preview-stage", json={"project": proj})
        self.assertEqual(p_stage.status_code, 200)
        self.assertIn("__renderAt", p_stage.get_json()["html"])

        p_cover = client.post("/api/preview-cover", json={"project": proj})
        self.assertEqual(p_cover.status_code, 200)
        self.assertIn("<svg", p_cover.get_json()["html"])

    def test_cli_parser_builds_on_py314(self):
        from cineloom import build_parser

        parser = build_parser()
        help_text = parser.format_help()
        self.assertIn("--align", help_text)
        self.assertIn("+10% ~ +18%", help_text)


if __name__ == "__main__":
    unittest.main()
