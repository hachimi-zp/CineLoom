"""Unit tests for CineLoom Temperature V3 Director's Cut stage."""

from __future__ import annotations

import json
import subprocess
import unittest
from pathlib import Path

from src.config import BASE_DIR, PRESETS_DIR
from src.engine.stage_builder import build_master_stage_html
from src.engine.timeline import build_preview_timeline
from src.engine.validator import validate_project


class TemperatureV3Test(unittest.TestCase):
    def setUp(self):
        self.project = json.loads((PRESETS_DIR / "temperature_v3.json").read_text(encoding="utf-8"))

    def test_preset_validates_and_bundles_stage(self):
        report = validate_project(self.project)
        self.assertTrue(report.ok, report.errors)
        self.assertEqual(report.warnings, [])
        self.assertEqual(report.missing_assets, [])
        self.assertEqual(report.scene_count, 12)
        self.assertAlmostEqual(report.est_duration_sec, 57.0, places=2)

        dur, scenes, subs = build_preview_timeline(self.project)
        self.assertAlmostEqual(dur, 57.0, places=2)
        self.assertEqual(len(subs), 23)
        html = build_master_stage_html(self.project, scenes, subs, dur, fps=60, aspect="16:9", shutter_angle=180)
        self.assertIn("CineTemperatureV3", html)
        self.assertIn("temperature_v3_stage", html)

    def test_softmax_math_and_3d_camera_seams(self):
        subprocess.run(
            [
                "node",
                "-e",
                """
                global.window = global;
                require('./web/stage/core.js');
                require('./web/stage/temperature_v3.js');
                const assert = require('node:assert/strict');
                const { softmaxFromBase, labCamera, moving } = CineTemperatureV3;

                // Softmax accuracy at T=0.5 and T=2.0
                const cool = softmaxFromBase([0.6, 0.3, 0.1], 0.5);
                assert(Math.abs(cool[0] - 0.7826) < 0.002);
                const hot = softmaxFromBase([0.6, 0.3, 0.1], 2.0);
                assert(Math.abs(hot[2] - 0.193) < 0.002);

                // Seamless 3D handoff between odds->machine and machine->dial
                const rows = require('./presets/temperature_v3.json').scenes;
                for (const i of [3, 4]) {
                    const a = rows[i].composition.temperature_v3_stage;
                    const b = rows[i + 1].composition.temperature_v3_stage;
                    const da = rows[i].duration_sec, db = rows[i + 1].duration_sec;
                    assert.equal(rows[i + 1].transition, 'none');
                    assert(moving(a, da - 0.1, da));
                    assert(moving(b, 0.1, db));
                    for (const V of [false, true]) {
                        const c1 = labCamera(a.layout, da, da, V);
                        const c2 = labCamera(b.layout, 0, db, V);
                        for (const pt of [[0, 0, 0], [-430, 0, 0], [0, -355, 0]]) {
                            const p1 = c1.project(...pt), p2 = c2.project(...pt);
                            for (let k = 0; k < 3; k++) assert(Math.abs(p1[k] - p2[k]) < 1e-6);
                        }
                    }
                }
                """,
            ],
            cwd=BASE_DIR,
            check=True,
        )


if __name__ == "__main__":
    unittest.main()
