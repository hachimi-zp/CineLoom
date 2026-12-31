"""Unit tests for CineLoom V11 Spatial Atlas 3D perspective stage, voxel stacks, GPU prop, brackets and long_form validation."""

from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from src.audio.micro_sfx import collect_events
from src.config import BASE_DIR, PRESETS_DIR
from src.engine.stage_builder import build_master_stage_html
from src.engine.timeline import build_preview_timeline
from src.engine.validator import validate_project
from src.renderer.snapshot import render_project_snapshots


class SpatialAtlasV11Test(unittest.TestCase):
    def setUp(self):
        self.project = json.loads((PRESETS_DIR / "v11_ai_models_atlas.json").read_text(encoding="utf-8"))

    def test_flagship_atlas_validates_inlines_and_emits_micro_sfx(self):
        report = validate_project(self.project)
        self.assertTrue(report.ok, report.errors)
        self.assertEqual(report.warnings, ["首幕纯开场超过 5 秒，建议使用 hook_slam 或 fast_hook 并压缩口播至 4 秒内"])
        self.assertEqual(report.missing_assets, [])
        self.assertEqual(report.scene_count, 6)

        dur, scenes, subs = build_preview_timeline(self.project)
        self.assertGreater(dur, 30.0)
        html = build_master_stage_html(self.project, scenes, subs, dur, fps=60, aspect="16:9", shutter_angle=180)
        self.assertIn("CineSpatialAtlas", html)
        self.assertIn("voxel_stack", html)
        self.assertIn("gpu_prop", html)
        self.assertIn("bracket_node", html)
        self.assertIn("data:image/png;base64,", html)

        events = collect_events(scenes, subs, self.project)
        types = {kind for _, kind, _ in events}
        self.assertTrue({"card_pop", "sub_drop", "shutter_snap", "whoosh_fast"} <= types, f"Missing expected SFX: {types}")

    def test_validator_rejects_bad_atlas_refs_and_supports_long_form(self):
        bad = {
            "title": "坏图谱",
            "audio_mode": "bgm_only",
            "shutter_angle": 180,
            "scenes": [
                {
                    "scene_id": "hybrid",
                    "chapter": "01",
                    "duration_sec": 3.0,
                    "composition": {
                        "atlas_stage": {
                            "focus_node": ["ghost"],
                            "nodes": [{"id": "n1", "kind": "model_card", "title": "X"}],
                        }
                    },
                }
            ],
        }
        rep = validate_project(bad)
        self.assertFalse(rep.ok)
        self.assertTrue(any("atlas_stage" in e for e in rep.errors))

        # Long-form format suppresses the 60s short-video ceiling warning
        long_doc = {
            "title": "20分钟长科普",
            "format": "long_form",
            "shutter_angle": 180,
            "scenes": [
                {
                    "scene_id": "hybrid",
                    "chapter": f"第{i}章",
                    "lines": ["这是一段用于测试长视频模式不报六十秒超时告警的正常中文科普旁白内容。" * 4],
                    "composition": {
                        "atlas_stage": {
                            "focus_node": [f"c{i}"],
                            "nodes": [{"id": f"c{i}", "kind": "card", "title": f"卡片 {i}"}],
                        }
                    },
                }
                for i in range(1, 5)
            ],
        }
        rep_long = validate_project(long_doc)
        self.assertTrue(rep_long.ok, rep_long.errors)
        self.assertFalse(any("超过 60s" in w for w in rep_long.warnings))

    def test_true_perspective_foreshortening_in_node_and_chromium_snapshot(self):
        subprocess.run(
            [
                "node",
                "-e",
                """
                global.window = global;
                require('./web/stage/core.js');
                require('./web/stage/spatial_atlas.js');
                const assert = require('node:assert/strict');
                const { cameraAt, moving } = CineSpatialAtlas;
                const atlas = {
                    nodes: [
                        { id: 'a', wx: -500, wy: 0, w: 400, h: 240, enter: 0 },
                        { id: 'b', wx: 500, wy: 0, w: 400, h: 240, enter: 1.5 },
                    ],
                    track: [
                        { focus_node: ['a'], tilt_x_deg: 42, yaw_deg: -15, start: 0, end: 0 },
                        { focus_node: ['b'], tilt_x_deg: 38, yaw_deg: 10, start: 2.0, end: 3.0, ease: '100/100' },
                    ],
                };
                assert(moving(atlas, 2.5));
                assert(!moving(atlas, 4.0));
                const c0 = cameraAt(atlas, 0.5, 1920, 1080);
                const cMid = cameraAt(atlas, 2.5, 1920, 1080);
                const cEnd = cameraAt(atlas, 3.5, 1920, 1080);
                assert(cMid.x > c0.x && cMid.x < cEnd.x);
                """,
            ],
            cwd=BASE_DIR,
            check=True,
        )

        # Render 1 real Chromium snapshot of the 42° tilted voxel+timeline scene to verify zero JS errors
        with tempfile.TemporaryDirectory() as td:
            render_project_snapshots(
                self.project, aspect="16:9", out_dir=Path(td), scene="3", fps=60, shutter_angle=180
            )
            shot = Path(td) / "scene_03_16x9.jpg"
            self.assertTrue(shot.exists() and shot.stat().st_size > 15_000)


if __name__ == "__main__":
    unittest.main()
