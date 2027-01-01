"""V15 P4 regression tests: revisit camera, foreground parallax/occlusion and expressive motion audio."""
import json
import subprocess
import unittest

from src.audio.micro_sfx import (
    _ease_centroid_u,
    _filter_transitions_only,
    collect_events,
    synthesize,
)
from src.config import BASE_DIR, PRESETS_DIR
from src.engine.timeline import build_preview_timeline
from src.engine.validator import validate_project


def _compile(atlas, *, duration=12.0, **proj_extra):
    project = dict(
        title="P4 试镜",
        audio_mode="dialogue",
        micro_sfx_mode="transitions_only",
        sfx_dynamics=True,
        scenes=[dict(scene_id="hybrid", duration_sec=duration, composition=dict(atlas_stage=atlas))],
        **proj_extra,
    )
    return project, build_preview_timeline(project)


class V15P4SpatialSoundTest(unittest.TestCase):
    def test_revisit_stop_and_node_return_exact_opening_pose(self):
        atlas = dict(
            world="p4_revisit",
            nodes=[
                dict(id="sheet", kind="card", wx=180, wy=-46, w=960, h=580, t=0, present=True, title="考卷"),
                dict(
                    id="claude",
                    kind="character_standee",
                    wx=-615,
                    wy=198,
                    t=0,
                    present=True,
                    src="character_packs/jp_daily/claude_school_think.png",
                ),
            ],
            camera_stops=[
                dict(t=0, duration=0, cam_x=-34, cam_y=0, zoom=1.19, tilt_x_deg=20, yaw_deg=-4, lens=1.4),
                dict(t=2.5, duration=0.8, revisit_node="sheet", revisit_offset=[20, 30], zoom=1.54, tilt_x_deg=4, yaw_deg=0, lens=1.4, sfx="soft"),
                dict(t=7.5, duration=1.1, revisit_stop=0, arc=46, sfx="strong"),
            ],
        )
        _, (_, scenes, _) = _compile(atlas, duration=10.0)
        compiled = scenes[0].composition["atlas_stage"]
        track = compiled["track"]
        self.assertEqual((track[1]["cam_x"], track[1]["cam_y"]), (200.0, -16.0))
        for key in ("cam_x", "cam_y", "zoom", "tilt_x_deg", "yaw_deg", "lens"):
            self.assertEqual(track[2][key], track[0][key])

        # Verify exact JS pose continuity & return to opening table without cut jump
        subprocess.run(
            [
                "node",
                "-e",
                """
                global.window = global;
                require('./web/stage/core.js');
                require('./web/stage/spatial_atlas.js');
                const assert = require('node:assert/strict');
                const {cameraAt} = CineSpatialAtlas;
                const atlas = JSON.parse(process.argv[1]);
                const p0 = cameraAt(atlas, 0.2, 1920, 1080);
                const pEnd = cameraAt(atlas, 9.2, 1920, 1080);
                for (const k of ['x','y','z','tilt','yaw','lens']) {
                  assert(Math.abs(p0[k] - pEnd[k]) < 1e-8, `Mismatch on ${k}`);
                }
                // Check seam continuity around transitions (no jump cuts)
                for (const seam of [2.5, 3.3, 7.5, 8.6]) {
                  const a = cameraAt(atlas, seam - 0.0001, 1920, 1080);
                  const b = cameraAt(atlas, seam + 0.0001, 1920, 1080);
                  assert(Math.hypot(a.x - b.x, a.y - b.y) < 0.5, `Jump at ${seam}`);
                }
                """,
                json.dumps(compiled),
            ],
            check=True,
            cwd=BASE_DIR,
        )

        # Invalid revisit_stop / revisit_node rejected
        for bad_stop in (dict(t=2, duration=0.5, revisit_stop=5), dict(t=2, duration=0.5, revisit_node="missing")):
            bad_atlas = {**atlas, "camera_stops": [atlas["camera_stops"][0], bad_stop]}
            with self.assertRaises(ValueError):
                _compile(bad_atlas, duration=5.0)

    def test_foreground_parallax_passing_only_during_move_and_continuity(self):
        atlas = dict(
            world="p4_fg",
            nodes=[dict(id="sheet", kind="card", wx=0, wy=0, t=0, present=True, title="考卷")],
            prop_cues=[
                dict(
                    id="fg_ruler",
                    kind="ruler",
                    layer="foreground",
                    parallax=1.25,
                    pass_during_move=True,
                    t=2.0,
                    duration=1.0,
                    x=-200,
                    y=360,
                    z=110,
                    angle=-10,
                ),
                dict(
                    id="fg_ruler",
                    pass_during_move=True,
                    t=6.0,
                    duration=1.0,
                    x=220,
                    y=360,
                    z=110,
                    angle=-12,
                ),
            ],
        )
        _, (_, scenes, _) = _compile(atlas, duration=9.0)
        compiled = scenes[0].composition["atlas_stage"]
        tr = compiled["prop_tracks"][0]
        self.assertEqual(tr["layer"], "foreground")
        self.assertAlmostEqual(tr["parallax"], 1.25)

        subprocess.run(
            [
                "node",
                "-e",
                """
                global.window = global;
                require('./web/stage/core.js');
                require('./web/stage/atlas_direction.js');
                const assert = require('node:assert/strict');
                const track = JSON.parse(process.argv[1]);
                // Hidden before move, visible smoothly mid-move, completely gone on hold
                assert.equal(CineDirection.pose(track, 1.5)[4], 0);
                assert(CineDirection.pose(track, 2.5)[4] > 0.9);
                assert.equal(CineDirection.pose(track, 4.5)[4], 0);
                assert(CineDirection.pose(track, 6.5)[4] > 0.9);
                assert.equal(CineDirection.pose(track, 8.0)[4], 0);
                """,
                json.dumps(tr),
            ],
            check=True,
            cwd=BASE_DIR,
        )

        # Retired prop cannot suddenly reappear without re-creation (continuity guard)
        bad_continuity = {
            **atlas,
            "prop_cues": [
                dict(id="p1", kind="pencil", t=0.5, duration=0.5, x=0, y=0),
                dict(id="p1", t=1.5, duration=0.5, x=100, y=0, retire=True),
                dict(id="p1", t=3.0, duration=0.5, x=200, y=0),
            ],
        }
        with self.assertRaises(ValueError):
            _compile(bad_continuity, duration=5.0)

    def test_expressive_whoosh_dynamics_silence_window_and_optional_foley(self):
        atlas = dict(
            world="p4_audio",
            sfx_dynamics=True,
            sfx_silence_windows=[dict(t=4.0, duration=2.2, reason="reading_pause")],
            nodes=[dict(id="sheet", kind="card", wx=0, wy=0, t=0, present=True, title="考卷")],
            camera_stops=[
                dict(t=0.0, duration=0.0, cam_x=0, cam_y=0, zoom=1.0, tilt_x_deg=18, yaw_deg=-4),
                # Gentle small push (soft whoosh)
                dict(t=1.0, duration=0.8, cam_x=35, cam_y=0, zoom=1.08, tilt_x_deg=16, yaw_deg=-3, ease="62/78"),
                # Move inside silence window (suppressed!)
                dict(t=4.5, duration=0.8, cam_x=180, cam_y=0, zoom=1.35, tilt_x_deg=10, yaw_deg=0, ease="62/78"),
                # Strong wide turn + arc (louder whoosh, capped <= 0.36)
                dict(t=8.0, duration=1.0, cam_x=-260, cam_y=40, zoom=1.0, tilt_x_deg=22, yaw_deg=-8, arc=65, ease="62/78"),
            ],
        )
        proj, (_, scenes, subs) = _compile(
            atlas,
            duration=11.0,
            sfx_events=[dict(t=7.0, type="stamp_hit", gain=0.45)],
        )

        # Default transitions_only: explicit paper/stamp foley OFF, silence window respected, strong > soft
        audit = []
        ev = collect_events(scenes, subs, proj, audit=audit)
        self.assertEqual(len(ev), 2)
        self.assertEqual([k for _, k, _ in ev], ["whoosh_soft", "whoosh_soft"])
        self.assertLess(ev[0][2], ev[1][2])
        self.assertLessEqual(ev[1][2], 0.36)
        # Peak aligns to curve centroid (not arbitrary start/end)
        cu = _ease_centroid_u("62/78")
        self.assertAlmostEqual(ev[0][0], 1.0 + 0.8 * cu, places=3)
        # Silence window & filtered stamp both audited transparently
        reasons = {r["reason"] for r in audit}
        self.assertIn("silence_window", reasons)
        self.assertIn("not_transition", reasons)

        # Voice-removed & BGM-swapped projects preserve exact same camera whooshes!
        proj_novoice = {**proj, "bgm_id": "custom_bgm.mp3"}
        ev_novoice = collect_events(scenes, (), proj_novoice)
        self.assertEqual(ev, ev_novoice)

        # Opting into explicit_foley lets explicit stamp_hit/paper_slide through (capped <= 0.36)
        audit_foley = []
        ev_foley = collect_events(scenes, subs, {**proj, "explicit_foley": True}, audit=audit_foley)
        self.assertEqual([k for _, k, _ in ev_foley], ["whoosh_soft", "stamp_hit", "whoosh_soft"])
        self.assertTrue(any(r["reason"] == "kept_explicit_foley" for r in audit_foley))
        # Synthesizers for paper_slide and stamp_hit produce finite non-silent stereo audio
        for fkind in ("paper_slide", "stamp_hit"):
            clip = synthesize(fkind)
            self.assertEqual(clip.shape[1], 2)
            self.assertGreater(float(abs(clip).max()), 0.2)

    def test_gaokao_performance_20s_preset_valid_and_complete(self):
        preset = json.loads((PRESETS_DIR / "v15_gaokao_performance_20s.json").read_text(encoding="utf-8"))
        report = validate_project(preset)
        self.assertTrue(report.ok, f"校验失败: {report.errors}")
        self.assertEqual(report.errors, [])

        duration, scenes, subs = build_preview_timeline(preset)
        self.assertEqual(duration, 20.0)
        compiled = scenes[0].composition["atlas_stage"]

        # Opening & closing camera poses match identically via revisit_stop: 0
        tr = compiled["track"]
        for k in ("cam_x", "cam_y", "zoom", "tilt_x_deg", "yaw_deg", "lens"):
            self.assertEqual(tr[-1][k], tr[0][k])

        # Claude reacts ONLY after "怎么一分都没有" (~2.26s), never hints D early, and reacts at ending
        perfs = [m for m in compiled["motion"] if m["type"] == "perform"]
        self.assertEqual(len(perfs), 2)
        self.assertGreaterEqual(perfs[0]["start"], 2.2)
        self.assertLessEqual(perfs[0]["end"], 3.2)
        self.assertGreaterEqual(perfs[1]["start"], 16.9)
        self.assertLessEqual(perfs[1]["end"], 19.8)

        # On the complete pack, both actions must use their dedicated art.
        poses = ["school_grieved", "school_puzzled"]
        self.assertFalse(compiled.get("missing_poses"))
        for perf, pose in zip(perfs, poses):
            self.assertFalse(perf["pose_fallback"])
            self.assertEqual(perf["resolved_src"], f"character_packs/jp_daily/claude_{pose}.png")

        # Retain the previous gap report check for installations without the new poses.
        partial = json.loads((PRESETS_DIR / "v15_gaokao_performance_20s.json").read_text(encoding="utf-8"))
        actor = next(n for n in partial["scenes"][0]["composition"]["atlas_stage"]["nodes"] if n["id"] == "claude")
        for pose in poses:
            actor["poses"].pop(pose)
        _, fallback, _ = build_preview_timeline(partial)
        gaps = fallback[0].composition["atlas_stage"]["missing_poses"]
        self.assertEqual([g["pose"] for g in gaps], poses)

        # Camera whooshes: gentle push (3.18s & 6.16s), quiet during inspect/regrade (7.46-16.06s), strong pullback (16.2s)
        audit = []
        ev = collect_events(scenes, subs, preset, audit=audit)
        self.assertEqual(len(ev), 3)
        self.assertTrue(all(k == "whoosh_soft" for _, k, _ in ev))
        self.assertLess(ev[0][2], ev[2][2])
        self.assertLessEqual(max(g for _, _, g in ev), 0.36)
        self.assertTrue(all(ev[i + 1][0] - ev[i][0] >= 2.2 for i in range(len(ev) - 1)))


if __name__ == "__main__":
    unittest.main()
