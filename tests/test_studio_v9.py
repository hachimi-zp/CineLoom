"""Unit tests for CineLoom Web Director Studio V9 (Actions Pose Pack + Dedicated Stage Inspector)."""

from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

import app as studio_app


class TestStudioV9(unittest.TestCase):
    def _make_png(self, path: Path, color: tuple[int, int, int, int]) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGBA", (64, 48), color).save(path)
        return path

    def test_api_assets_discovers_actions_and_handles_missing_dir(self):
        with tempfile.TemporaryDirectory() as td:
            assets_root = Path(td)
            # Missing actions/ directory should succeed cleanly with empty list
            with patch.object(studio_app, "ASSETS_DIR", assets_root):
                with studio_app.app.test_client() as client:
                    res = client.get("/api/assets")
                    self.assertEqual(res.status_code, 200)
                    payload = res.get_json()
                    self.assertEqual(payload["action_poses"], [])
                    self.assertIsInstance(payload["editorial_scenes"], list)

            # Populate sample jp_daily + actions poses and verify parsing, priority & preview URLs
            self._make_png(assets_root / "character_packs" / "jp_daily" / "gpt_school_smile.png", (230, 230, 255, 255))
            self._make_png(assets_root / "character_packs" / "actions" / "gpt_work.png", (180, 140, 255, 255))
            self._make_png(assets_root / "character_packs" / "actions" / "claude_scholar_lamp.png", (245, 160, 80, 255))
            self._make_png(assets_root / "character_packs" / "actions" / "ignored.png", (100, 100, 100, 255))

            with patch.object(studio_app, "ASSETS_DIR", assets_root):
                with studio_app.app.test_client() as client:
                    res = client.get("/api/assets")
                    self.assertEqual(res.status_code, 200)
                    poses = res.get_json()["action_poses"]
                    self.assertEqual([p["id"] for p in poses], ["gpt_school_smile", "claude_scholar_lamp", "gpt_work"])
                    self.assertEqual(poses[0]["pack"], "jp_daily")
                    self.assertEqual(poses[0]["src"], "character_packs/jp_daily/gpt_school_smile.png")
                    self.assertEqual(poses[1]["character"], "claude")
                    self.assertEqual(poses[1]["pose"], "scholar_lamp")
                    self.assertEqual(poses[1]["name"], "scholar lamp")
                    self.assertEqual(poses[1]["src"], "character_packs/actions/claude_scholar_lamp.png")
                    self.assertIn("character_packs/actions/claude_scholar_lamp.png", poses[1]["preview_url"])

    def test_studio_html_has_unique_poster_themes_and_v9_hooks(self):
        with studio_app.app.test_client() as client:
            with client.get("/") as page:
                self.assertEqual(page.status_code, 200)
                html = page.get_data(as_text=True)

        match = re.search(r'<select id="coverTheme"[^>]*>(.*?)</select>', html, re.S)
        self.assertIsNotNone(match)
        values = re.findall(r'<option value="([^"]+)"', match.group(1))
        self.assertEqual(len(values), len(set(values)), f"Duplicate coverTheme options: {values}")
        for theme in (
            "print_stage",
            "cyber_poster",
            "micro_poster",
            "shatter_poster",
            "hallucination_poster",
            "arena_poster",
            "chinese_room_poster",
        ):
            self.assertIn(theme, values)

        for marker in (
            'id="stageInspector"',
            'id="stageLayout"',
            'id="stageFields"',
            'id="stageJson"',
            'id="actionLibrary"',
            'id="actionCharacter"',
            'id="actionGrid"',
            "loadStudioAssets",
            "renderActions",
            "insertActionPose",
            "/api/assets",
        ):
            self.assertIn(marker, html)

    def test_preview_stage_renders_new_dedicated_engines_in_9x16(self):
        with tempfile.TemporaryDirectory() as td:
            art = str(self._make_png(Path(td) / "portrait.png", (90, 190, 240, 255)))
            cases = [
                (
                    "hallucination_stage",
                    "CineHallucinationLab",
                    {
                        "layout": "polygraph_hook",
                        "title": "为什么 AI 总爱胡说八道",
                        "cast": [{"src": art, "name": "GPT"}],
                    },
                ),
                (
                    "arena_stage",
                    "CineArenaCards",
                    {
                        "layout": "arena_hook",
                        "title": "35 秒选对 AI",
                        "cast": [{"src": art, "name": "Claude", "class_tag": "代码架构"}],
                    },
                ),
                (
                    "room_stage",
                    "CineChineseRoom",
                    {
                        "layout": "room_hook",
                        "title": "中文屋密室",
                        "cast": [{"src": art, "name": "GPT"}],
                    },
                ),
            ]
            with studio_app.app.test_client() as client:
                for engine_key, engine_global, stage_cfg in cases:
                    with self.subTest(engine=engine_key):
                        project = {
                            "title": f"Preview {engine_key}",
                            "audio_mode": "beat_sync",
                            "bpm": 120,
                            "scenes": [
                                {
                                    "scene_id": "hybrid",
                                    "chapter": "01",
                                    "beats": 4,
                                    "composition": {engine_key: stage_cfg},
                                }
                            ],
                        }
                        res = client.post("/api/preview-stage", json={"project": project, "aspect": "9:16"})
                        self.assertEqual(res.status_code, 200)
                        html = res.get_json()["html"]
                        self.assertIn(engine_global, html)
                        self.assertIn(stage_cfg["layout"], html)
                        self.assertIn("data:image/png;base64,", html)


if __name__ == "__main__":
    unittest.main()
