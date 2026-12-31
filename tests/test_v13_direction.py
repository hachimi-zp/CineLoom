"""CineLoom V13 tests: persistent props, unified scoring experiments, manga panels & selective scene cache."""

from __future__ import annotations

import copy
import json
import unittest

from src.config import PRESETS_DIR
from src.engine.atlas_direction import add_results, bind_layer
from src.engine.stage_builder import build_master_stage_html
from src.engine.timeline import build_preview_timeline
from src.engine.validator import validate_project
from src.renderer.scene_cache import compute_scene_cache_entries
from src.renderer.visibility import outside_card


def _two_scene_world(scene1_extra=None, scene2_extra=None):
    s1 = {
        "world": "v13_test",
        "theme": "atlas_light",
        "finish": "studio",
        "nodes": [{"id": "c1", "kind": "card", "wx": 0, "wy": 0, "w": 460, "h": 260, "title": "S1"}],
        "camera_stops": [{"cam_x": 0, "cam_y": 0, "zoom": 1.0, "tilt_x_deg": 28, "yaw_deg": 0}],
        **(scene1_extra or {}),
    }
    s2 = {
        "world": "v13_test",
        "theme": "atlas_light",
        "nodes": [{"id": "c2", "kind": "card", "wx": 900, "wy": 0, "w": 460, "h": 260, "title": "S2"}],
        "camera_stops": [{"cam_x": 900, "cam_y": 0, "zoom": 1.0, "tilt_x_deg": 28, "yaw_deg": 0}],
        **(scene2_extra or {}),
    }
    return {
        "title": "V13 Unit Fixture",
        "format": "long_form",
        "audio_mode": "dialogue",
        "default_transition": "none",
        "scenes": [
            {"scene_id": "hybrid", "chapter": "M1", "duration_sec": 4.0, "composition": {"atlas_stage": s1}},
            {"scene_id": "hybrid", "chapter": "M2", "duration_sec": 4.0, "composition": {"atlas_stage": s2}},
        ],
    }


class TestV13Direction(unittest.TestCase):
    def test_experiments_and_bind_layer_unified_grading(self):
        results = {}
        add_results(
            results,
            {
                "experiments": [
                    {"id": "ok_c", "rule": "last_choice", "reply": "我选 C。", "answer": "C", "points": 5},
                    {"id": "bad_d", "rule": "last_choice", "reply": "我选 C，排除 D。", "answer": "C", "points": 5},
                    {"id": "fixed_c", "rule": "last_choice", "reply": "排除 D，我选 C。", "answer": "C", "points": 5},
                    {"id": "ratio", "rule": "measurement", "value": 1781, "max": 2811},
                ]
            },
        )
        self.assertEqual(results["ok_c"]["letter"], "C")
        self.assertEqual(results["ok_c"]["score"], 5)
        self.assertEqual(results["bad_d"]["letter"], "D")
        self.assertEqual(results["bad_d"]["score"], 0)
        self.assertEqual(results["fixed_c"]["letter"], "C")
        self.assertEqual(results["fixed_c"]["score"], 5)

        ans = bind_layer({"type": "answer", "bind": "bad_d"}, results)
        self.assertEqual(ans["text"], "我选 C，排除 D。")
        self.assertEqual(ans["index"], results["bad_d"]["index"])
        stamp = bind_layer({"type": "stamp", "bind": "bad_d"}, results)
        self.assertEqual(stamp["text"], "0 分")
        bar = bind_layer({"type": "bar", "bind": "ratio"}, results)
        self.assertAlmostEqual(bar["ratio"], 1781 / 2811, places=6)

        with self.assertRaises(ValueError):
            add_results({}, {"experiments": [{"id": "x", "rule": "last_choice", "reply": "无字母", "answer": "C"}]})
        with self.assertRaises(ValueError):
            add_results({}, {"experiments": [{"id": "x", "rule": "measurement", "value": 10, "max": 5}]})

    def test_persistent_prop_handoff_and_retire_guards(self):
        proj = _two_scene_world(
            scene1_extra={
                "prop_cues": [
                    {"id": "paper_plane", "kind": "plane", "t": 0.2, "duration": 1.2, "x": 120, "y": -40, "z": 65, "angle": -10}
                ]
            },
            scene2_extra={
                "flight": {"prop_id": "paper_plane", "x2": 900, "y2": 20, "duration": 1.4, "arc": 160},
                "prop_cues": [
                    {"id": "paper_plane", "t": 2.0, "duration": 0.6, "x": 940, "y": 25, "retire": True}
                ],
            },
        )
        total, scenes, _ = build_preview_timeline(proj)
        self.assertAlmostEqual(total, 8.0, places=2)
        a2 = scenes[1].composition["atlas_stage"]
        self.assertEqual(a2["flight"]["x1"], 120)
        self.assertEqual(a2["flight"]["y1"], -40)
        track = a2["prop_tracks"][0]
        self.assertEqual(track["id"], "paper_plane")
        self.assertEqual(track["initial"][:2], [120, -40])
        self.assertEqual(track["keys"][-1]["dest"][4], 0)

        # Missing prop_id in previous scene must fail
        bad = _two_scene_world(scene2_extra={"flight": {"prop_id": "missing", "x2": 900, "y2": 0, "duration": 1.0, "arc": 80}})
        with self.assertRaises(ValueError):
            build_preview_timeline(bad)

    def test_manga_panels_validation(self):
        ok_proj = _two_scene_world(
            scene1_extra={
                "panels": [
                    {"t": 0.4, "duration": 1.5, "slot": "left", "src": "character_packs/jp_daily/gpt_casual_knit.png", "line": "出题人找到了…", "action": "nod"},
                    {"t": 0.5, "duration": 1.5, "slot": "right", "src": "character_packs/jp_daily/claude_school_think.png", "line": "那五分去哪了？", "action": "lean"},
                ]
            }
        )
        build_preview_timeline(ok_proj)

        overlap = _two_scene_world(
            scene1_extra={
                "panels": [
                    {"t": 0.4, "duration": 1.5, "slot": "left", "src": "character_packs/jp_daily/gpt_casual_knit.png", "line": "A", "action": "nod"},
                    {"t": 0.8, "duration": 1.5, "slot": "center", "src": "character_packs/jp_daily/claude_school_think.png", "line": "B", "action": "shock"},
                ]
            }
        )
        with self.assertRaises(ValueError):
            build_preview_timeline(overlap)

    def test_outside_card_and_selective_scene_cache(self):
        keys = [{"start": 0.0, "end": 0.0, "cam_x": 0, "cam_y": 0, "zoom": 1.0, "tilt_x_deg": 30, "yaw_deg": 0}]
        near_card = {"kind": "card", "wx": 100, "wy": 40, "w": 400, "h": 240, "enter": 0.0}
        far_card = {"kind": "card", "wx": 6000, "wy": 4000, "w": 400, "h": 240, "enter": 0.0}
        self.assertFalse(outside_card(near_card, keys, 2.0, 1920, 1080))
        self.assertTrue(outside_card(far_card, keys, 2.0, 1920, 1080))

        # Moving Scene 3's decorative pencil card (`lead2`) should only invalidate Scene 3 & 4 (not all 9 downstream scenes!)
        base = json.loads((PRESETS_DIR / "v13_gaokao.json").read_text(encoding="utf-8"))
        edited = copy.deepcopy(base)
        for n in edited["scenes"][2]["composition"]["atlas_stage"]["nodes"]:
            if n.get("id") == "lead2":
                n["wx"] = float(n["wx"]) + 15.0
                break
        t1, s1, sub1 = build_preview_timeline(base)
        t2, s2, sub2 = build_preview_timeline(edited)
        e1 = compute_scene_cache_entries(base, s1, sub1, 1920, 1080, 60, round(t1 * 60), 88)
        e2 = compute_scene_cache_entries(edited, s2, sub2, 1920, 1080, 60, round(t2 * 60), 88)
        changed = [i for i, (a, b) in enumerate(zip(e1, e2)) if a.cache_key != b.cache_key]
        self.assertEqual(changed, [2, 3], f"Expected only Scenes 3 & 4 invalidated, got: {changed}")

    def test_v13_gaokao_and_prompt_journey_presets_end_to_end(self):
        for fname in ("v13_gaokao.json", "v11_prompt_journey.json"):
            with self.subTest(preset=fname):
                proj = json.loads((PRESETS_DIR / fname).read_text(encoding="utf-8"))
                rep = validate_project(proj)
                self.assertTrue(rep.ok, f"{fname} failed validation: {rep.errors}")
                self.assertEqual(rep.errors, [])
                expected = ["首幕纯开场超过 5 秒，建议使用 hook_slam 或 fast_hook 并压缩口播至 4 秒内"] if fname == "v11_prompt_journey.json" else []
                self.assertEqual(rep.warnings, expected)
                self.assertEqual(rep.missing_assets, [])
                total, scenes, subs = build_preview_timeline(proj)
                self.assertEqual(len(scenes), 11)
                html = build_master_stage_html(proj, scenes, subs, total, fps=60, aspect="16:9")
                self.assertIn("window.CineDirection", html)


if __name__ == "__main__":
    unittest.main()
