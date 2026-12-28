"""Unit tests for CineLoom V10 P2 Harness validator, --debug-motion snapshots, and Studio V10 controls."""

from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image

import app as studio_app
from src.audio.micro_sfx import DURATIONS, RATE
from src.config import BASE_DIR, PRESETS_DIR
from src.engine.stage_builder import build_master_stage_html
from src.engine.timeline import build_preview_timeline
from src.engine.validator import valid_ease, validate_project
from src.renderer.snapshot import render_project_snapshots


def _minimal_board_project(**extra) -> dict:
    project = {
        "title": "P2 空间白板测试",
        "audio_mode": "bgm_only",
        "scenes": [
            {
                "scene_id": "hybrid",
                "chapter": "第一幕",
                "duration_sec": 3.0,
                "composition": {
                    "spatial_board": {
                        "theme": "paper_studio",
                        "nodes": [
                            {"id": "n1", "kind": "card", "wx": 0, "wy": 0, "w": 420, "h": 260, "title": "卡片一"}
                        ],
                        "focus_node": "n1",
                        "ease": "80/80",
                    }
                },
            }
        ],
    }
    project.update(extra)
    return project


class TestV10P2HarnessAndStudio(unittest.TestCase):
    def test_valid_ease_grammar(self):
        for good in (
            "linear",
            "ease_in_out",
            "ae_snap",
            "ae_cue_out",
            "ae_drop_in",
            "100/100",
            "0/100",
            "85.5/33",
            " 33 / 100 ",
            "cubic-bezier(0.8, 0, 0.2, 1)",
            "cubic-bezier(1, -0.2, 0, 1.3)",
        ):
            self.assertTrue(valid_ease(good), f"Expected valid ease: {good}")

        for bad in (
            None,
            100,
            "",
            "bouncy_magic",
            "101/50",
            "-10/100",
            "cubic-bezier(1.2, 0, 0.2, 1)",
            "cubic-bezier(0.2, 0, -0.1, 1)",
            "cubic-bezier(0.2, 0, 0.2)",
        ):
            self.assertFalse(valid_ease(bad), f"Expected invalid ease: {bad!r}")

    def test_validator_motion_checks_and_contrast(self):
        # Omitted shutter_angle warns for spatial_board, passes cleanly at 180°
        rep_warn = validate_project(_minimal_board_project())
        self.assertTrue(rep_warn.ok)
        self.assertTrue(any("spatial_board" in w and "180°" in w for w in rep_warn.warnings))

        rep_clean = validate_project(_minimal_board_project(shutter_angle=180))
        self.assertTrue(rep_clean.ok)
        self.assertEqual(rep_clean.warnings, [])

        # Momentum cuts auto-enable 180° when shutter_angle is omitted, and warn only when forced to 0°
        momentum_proj = {
            "title": "动量切镜校验",
            "audio_mode": "bgm_only",
            "scenes": [
                {"scene_id": "hybrid", "chapter": "01", "duration_sec": 2.0, "composition": {"sky": {"preset": "moonlit_night"}}},
                {
                    "scene_id": "hybrid",
                    "chapter": "02",
                    "duration_sec": 2.0,
                    "transition": "whip_pan_left",
                    "composition": {"sky": {"preset": "golden_dawn"}},
                },
                {
                    "scene_id": "hybrid",
                    "chapter": "03",
                    "duration_sec": 2.0,
                    "transition": "zoom_match",
                    "composition": {"sky": {"preset": "moonlit_night"}},
                },
            ],
        }
        rep_auto = validate_project(momentum_proj)
        self.assertTrue(rep_auto.ok)
        self.assertFalse(any("whip_pan" in w or "zoom_match" in w for w in rep_auto.warnings))

        rep_zero = validate_project({**momentum_proj, "shutter_angle": 0})
        self.assertTrue(rep_zero.ok)
        self.assertTrue(any("whip_pan" in w and "zoom_match" in w and "180°" in w for w in rep_zero.warnings))

        # Invalid shutter bounds & non-int samples fail validation with errors
        bad_params = validate_project(_minimal_board_project(shutter_angle=400, shutter_samples=9))
        self.assertFalse(bad_params.ok)
        self.assertTrue(any("shutter_angle" in e for e in bad_params.errors))
        self.assertTrue(any("shutter_samples" in e for e in bad_params.errors))

        bool_params = validate_project(_minimal_board_project(shutter_angle=True, shutter_samples=True))
        self.assertFalse(bool_params.ok)

        # Invalid ease & low-contrast 70/20/10 colors emit warnings; unknown focus_node emits error
        low_contrast = _minimal_board_project(shutter_angle=180)
        board = low_contrast["scenes"][0]["composition"]["spatial_board"]
        board["ease"] = "not_a_curve"
        board["colors"] = {"paper": "#F6F5F1", "ink": "#D8D7D0", "accent": "#E6E4DC"}
        rep_lc = validate_project(low_contrast)
        self.assertTrue(rep_lc.ok)
        self.assertTrue(any("缓动无效" in w for w in rep_lc.warnings))
        self.assertTrue(any("70/20/10" in w and "ink" in w for w in rep_lc.warnings))
        self.assertTrue(any("70/20/10" in w and "accent" in w for w in rep_lc.warnings))

        bad_focus = _minimal_board_project(shutter_angle=180)
        bad_focus["scenes"][0]["composition"]["spatial_board"]["focus_node"] = "ghost_node"
        rep_bf = validate_project(bad_focus)
        self.assertFalse(rep_bf.ok)
        self.assertTrue(any("spatial_board" in e for e in rep_bf.errors))

    def test_cli_validate_shutter_override_and_debug_motion_flag(self):
        # --debug-motion requires --snapshot
        bad_cli = subprocess.run(
            [sys.executable, str(BASE_DIR / "cineloom.py"), "--debug-motion"],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(bad_cli.returncode, 0)
        self.assertIn("--debug-motion", bad_cli.stderr)

        # --validate honors --shutter-angle 180 on motion_v10.json
        ok_cli = subprocess.run(
            [
                sys.executable,
                str(BASE_DIR / "cineloom.py"),
                "--script",
                str(PRESETS_DIR / "motion_v10.json"),
                "--validate",
                "--shutter-angle",
                "180",
                "--json",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        payload = json.loads(ok_cli.stdout)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["warnings"], [])

    def test_debug_motion_stage_flag_and_chromium_snapshot_hud(self):
        proj = _minimal_board_project(shutter_angle=180)
        total_dur, scenes, subs = build_preview_timeline(proj)
        html_off = build_master_stage_html(proj, scenes, subs, total_dur, fps=60, aspect="16:9")
        html_on = build_master_stage_html(proj, scenes, subs, total_dur, fps=60, aspect="16:9", debug_motion=True)
        self.assertIn('"debug_motion": false', html_off)
        self.assertIn('"debug_motion": true', html_on)

        # Render one frame with and without --debug-motion and verify top-right dark HUD appears
        with tempfile.TemporaryDirectory() as td:
            out_plain = Path(td) / "plain"
            out_debug = Path(td) / "debug"
            render_project_snapshots(proj, aspect="16:9", out_dir=out_plain, scene="1", fps=60, shutter_angle=180, debug_motion=False)
            render_project_snapshots(proj, aspect="16:9", out_dir=out_debug, scene="1", fps=60, shutter_angle=180, debug_motion=True)

            plain_img = np.asarray(Image.open(out_plain / "scene_01_16x9.jpg").convert("RGB"), dtype=np.float32)
            debug_img = np.asarray(Image.open(out_debug / "scene_01_16x9.jpg").convert("RGB"), dtype=np.float32)
            # Top-right probe card occupies x in [WIDTH-432, WIDTH-22], y in [20, 182] (scaled proportionally)
            h, w, _ = plain_img.shape
            y0, y1 = int(h * 0.03), int(h * 0.15)
            x0, x1 = int(w * 0.79), int(w * 0.98)
            plain_corner = plain_img[y0:y1, x0:x1].mean()
            debug_corner = debug_img[y0:y1, x0:x1].mean()
            self.assertGreater(plain_corner - debug_corner, 120.0, "Expected dark debug-motion HUD in top-right corner")

    def test_studio_micro_sfx_endpoint_and_motion_options(self):
        with studio_app.app.test_client() as client:
            # 1. Audition all 8 micro-SFX PCM WAV streams + 404 on unknown
            for kind in DURATIONS:
                res = client.get(f"/api/micro-sfx/{kind}")
                self.assertEqual(res.status_code, 200, f"micro-sfx failed for {kind}")
                self.assertEqual(res.mimetype, "audio/wav")
                with wave.open(io.BytesIO(res.data), "rb") as wav:
                    self.assertEqual(wav.getnchannels(), 2)
                    self.assertEqual(wav.getsampwidth(), 2)
                    self.assertEqual(wav.getframerate(), RATE)
                    self.assertGreater(wav.getnframes(), 0)
            self.assertEqual(client.get("/api/micro-sfx/does_not_exist").status_code, 404)

            # 2. Preview stage forwards fps + shutter_angle and rejects bad motion params
            proj = _minimal_board_project()
            ok_prev = client.post("/api/preview-stage", json={"project": proj, "fps": 60, "shutter_angle": 180, "aspect": "16:9"})
            self.assertEqual(ok_prev.status_code, 200)
            html = ok_prev.get_json()["html"]
            self.assertIn('"fps": 60', html)
            self.assertIn('"shutter_angle": 180', html)

            for bad_body in (
                {"project": proj, "fps": 45},
                {"project": proj, "shutter_angle": 420},
                {"project": proj, "shutter_angle": True},
                {"project": proj, "micro_sfx": "yes"},
            ):
                bad_res = client.post("/api/preview-stage", json=bad_body)
                self.assertEqual(bad_res.status_code, 400, f"Expected 400 for {bad_body}")

            # 3. Preview audio synthesizes micro_sfx.wav for no-voice board when micro_sfx=True
            aud_ok = client.post("/api/preview-audio", json={"project": proj, "fps": 60, "shutter_angle": 180, "micro_sfx": True})
            self.assertEqual(aud_ok.status_code, 200)
            aud_data = aud_ok.get_json()
            self.assertTrue(aud_data["audio_url"].endswith("/micro_sfx.wav"))
            self.assertIn('"fps": 60', aud_data["html"])

            aud_off = client.post("/api/preview-audio", json={"project": proj, "fps": 60, "micro_sfx": False})
            self.assertEqual(aud_off.status_code, 400)

            # 4. /api/render and /api/batch-render validate & forward V10 motion params
            captured = {}

            def fake_pipeline(*args, **kwargs):
                captured.update(kwargs)
                return {"duration_sec": 3.0}

            class _ImmediateThread:
                def __init__(self, target, daemon=True):
                    self._target = target

                def start(self):
                    self._target()

            with patch.object(studio_app, "run_cineloom_pipeline", side_effect=fake_pipeline), \
                 patch.object(studio_app.threading, "Thread", _ImmediateThread):
                res_render = client.post(
                    "/api/render",
                    json={"project": _minimal_board_project(fps=60, shutter_angle=180, micro_sfx=False)},
                )
                self.assertEqual(res_render.status_code, 200)
                self.assertEqual(captured["fps"], 60)
                self.assertEqual(captured["shutter_angle"], 180)
                self.assertIs(captured["micro_sfx"], False)

            self.assertEqual(
                client.post("/api/render", json={"project": proj, "fps": 99}).status_code,
                400,
            )

            # 5. Studio HTML exposes all V10 P2-2 controls
            with client.get("/") as page:
                self.assertEqual(page.status_code, 200)
                index_html = page.get_data(as_text=True)
            for marker in (
                'id="motionPanel"',
                'id="motionTarget"',
                'id="motionEase"',
                'id="motionGraph"',
                'id="motionBlur"',
                'id="fpsSelect"',
                'value="60"',
                'id="microSfx"',
                'id="microKind"',
                'id="microPlay"',
                'id="nodeNav"',
                'id="nodeJump"',
                'value="spatial_poster"',
                '/web/stage/core.js',
                "auditionMicro",
                "jumpBoard",
            ):
                self.assertIn(marker, index_html)


if __name__ == "__main__":
    unittest.main()
