"""V15 P3-A regression tests: whole-standee performance, pose fallback and dual-character dialogue."""
import json
import subprocess
import unittest

from src.config import BASE_DIR
from src.engine.atlas_review import review_timeline
from src.engine.stage_builder import build_master_stage_html
from src.engine.timeline import build_preview_timeline

CLAUDE_SCHOOL = "character_packs/jp_daily/claude_school_think.png"
CLAUDE_SWEAT = "character_packs/jp_daily/claude_casual_sweat.png"
GPT_SCHOOL = "character_packs/jp_daily/gpt_school_smile.png"
GPT_SHOCK = "character_packs/jp_daily/gpt_casual_shock.png"


def _compile(atlas, duration=10.0):
    project = dict(
        title="P3-A 试镜",
        audio_mode="dialogue",
        scenes=[dict(scene_id="hybrid", duration_sec=duration, composition=dict(atlas_stage=atlas))],
    )
    return build_preview_timeline(project)


def _run_js(atlas, checks):
    subprocess.run(
        [
            "node",
            "-e",
            """
            global.window = global;
            require('./web/stage/core.js');
            require('./web/stage/spatial_atlas.js');
            const assert = require('node:assert/strict');
            const {
              standeeState, objectAt, cameraAt, makeProjector, probe, holdKey, moving
            } = CineSpatialAtlas;
            const atlas = JSON.parse(process.argv[1]);
            const byId = Object.fromEntries(atlas.nodes.map(n => [n.id, n]));
            """
            + checks,
            json.dumps(atlas),
        ],
        check=True,
        cwd=BASE_DIR,
    )


class V15P3APerformanceTest(unittest.TestCase):
    def test_reusable_actions_seekability_rest_and_pose_fallback(self):
        atlas = dict(
            world="p3a_reuse",
            timed_captions=[
                dict(start=0.5, end=2.0, text="怎么一分都没有？"),
                dict(start=3.0, end=5.0, text="换个顺序再看一遍"),
            ],
            action_presets=dict(
                shared_rebound=dict(action="rebound", duration=0.7, marker="question", intensity=1.0),
            ),
            nodes=[
                dict(
                    id="claude",
                    kind="character_standee",
                    wx=-560,
                    wy=180,
                    t=0,
                    present=True,
                    src=CLAUDE_SCHOOL,
                    title="CLAUDE",
                    poses=dict(sweat=CLAUDE_SWEAT),
                ),
                dict(
                    id="gpt",
                    kind="character_standee",
                    wx=560,
                    wy=180,
                    t=0,
                    present=True,
                    src=GPT_SCHOOL,
                    title="GPT",
                    poses=dict(shock=GPT_SHOCK),
                ),
                dict(id="card", kind="card", wx=0, wy=-60, t=0, present=True, title="对照"),
            ],
            actions=[
                dict(type="perform", target="claude", preset="shared_rebound", on_keyword="一分都没有", pose="school_puzzled"),
                dict(type="perform", target="claude", action="lean", t=2.2, duration=0.6, pose="sweat"),
                dict(type="perform", target="claude", action="breath", t=5.4, duration=0.9),
                dict(type="perform", target="claude", action="exit", t=7.2, duration=0.5),
                dict(type="perform", target="gpt", preset="shared_rebound", on_line=1, pose="shock"),
            ],
        )
        duration, scenes, subs = _compile(atlas, duration=9.0)
        compiled = scenes[0].composition["atlas_stage"]

        # Decoupled preset applied to both standees without touching rigged/gesture path
        self.assertFalse(compiled["nodes"][0].get("rigged"))
        self.assertFalse(compiled["nodes"][1].get("rigged"))
        self.assertTrue(compiled["nodes"][0]["perform_enabled"])
        self.assertTrue(compiled["nodes"][1]["perform_enabled"])

        # Missing pose recorded cleanly and fell back to original base whole image
        gaps = compiled.get("missing_poses", [])
        self.assertEqual(len(gaps), 1)
        self.assertEqual(gaps[0]["target"], "claude")
        self.assertEqual(gaps[0]["pose"], "school_puzzled")
        self.assertEqual(gaps[0]["fallback_src"], CLAUDE_SCHOOL)
        review = review_timeline(scenes, [])
        self.assertEqual(review["missing_poses"], gaps)

        # Existing mapped poses resolve cleanly and get base64-inlined into HTML
        gpt_act = next(m for m in compiled["motion"] if m["target"] == "gpt")
        self.assertEqual(gpt_act["resolved_src"], GPT_SHOCK)
        self.assertFalse(gpt_act["pose_fallback"])
        html = build_master_stage_html(
            dict(title="P3A", audio_mode="dialogue", scenes=[]), scenes, subs, duration, aspect="16:9"
        )
        self.assertIn(CLAUDE_SWEAT, html)
        self.assertIn(GPT_SHOCK, html)

        # JS deterministic seek, rest settlement, uniform scale, exit persistence & holdKey reuse
        _run_js(
            compiled,
            """
            const cl = byId.claude, gp = byId.gpt;
            const idle0 = standeeState(atlas, cl, 0.1);
            assert.equal(idle0.dx, 0);
            assert.equal(idle0.dy, 0);
            assert.equal(idle0.rot, 0);
            assert.equal(idle0.scale, 1);
            assert.equal(idle0.alpha, 1);
            assert.equal(idle0.active, false);

            // Out-of-order seek gives identical state
            const midA = standeeState(atlas, cl, 2.5);
            const late = standeeState(atlas, cl, 8.2);
            const midB = standeeState(atlas, cl, 2.5);
            assert.deepEqual(midA, midB);
            assert.equal(midA.src, 'character_packs/jp_daily/claude_casual_sweat.png');
            assert.notEqual(midA.rot, 0);
            assert(Math.abs(midA.rot) < 0.08);
            assert(midA.active);
            assert(moving(atlas, 2.5));
            assert.equal(holdKey(atlas, 2.5, 1920, 1080), null);

            // Clean return to rest after action settles (enabling holdKey reuse!)
            const settled = standeeState(atlas, cl, 4.4);
            assert.equal(settled.dx, 0);
            assert.equal(settled.dy, 0);
            assert.equal(settled.rot, 0);
            assert.equal(settled.scale, 1);
            assert.equal(settled.active, false);
            assert.equal(settled.src, cl.src);
            const hk1 = holdKey(atlas, 4.4, 1920, 1080);
            const hk2 = holdKey(atlas, 4.6, 1920, 1080);
            assert.ok(hk1);
            assert.equal(hk1, hk2);

            // After exit finishes, standee stays exited (alpha === 0) and holdKey changes
            assert.equal(late.alpha, 0);
            const hkAfterExit = holdKey(atlas, 8.2, 1920, 1080);
            assert.ok(hkAfterExit);
            assert.notEqual(hkAfterExit, hk1);

            // Shared preset works identically on GPT with its own resolved pose
            const gptMid = standeeState(atlas, gp, 3.35);
            assert.equal(gptMid.src, 'character_packs/jp_daily/gpt_casual_shock.png');
            assert.equal(gptMid.marker, 'question');
            assert(gptMid.dy < 0 && gptMid.scale > 1);
            """,
        )

    def test_dual_character_dialogue_axis_lock_and_non_competing_focus(self):
        atlas = dict(
            world="p3a_duo",
            timed_captions=[
                dict(start=0.2, end=2.6, text="老师，我明明选了 C，怎么零分？"),
                dict(start=2.8, end=5.4, text="看最后出现的字母，程序读到了 D。"),
                dict(start=5.6, end=7.4, text="原来是顺序写反了！"),
            ],
            nodes=[
                dict(id="claude", kind="character_standee", wx=-460, wy=160, t=0, present=True, src=CLAUDE_SCHOOL, title="CLAUDE"),
                dict(id="gpt", kind="character_standee", wx=460, wy=160, t=0, present=True, src=GPT_SCHOOL, title="GPT"),
                dict(id="desk", kind="card", wx=0, wy=-120, t=0, present=True, title="考卷"),
            ],
            dialogue=dict(
                cast=["claude", "gpt"],
                auto_camera=True,
                turns=[
                    dict(
                        speaker="claude",
                        listener="gpt",
                        on_line=0,
                        duration=2.4,
                        shot="shot",
                        action="speak",
                        listener_action="lean",
                        bubble="怎么零分？",
                        marker="question",
                        pose="school_grieved",
                    ),
                    dict(
                        speaker="gpt",
                        listener="claude",
                        on_line=1,
                        duration=2.5,
                        shot="reverse",
                        action="speak",
                        listener_action="breath",
                        bubble="程序倒着找",
                        pose="school_explain",
                    ),
                    dict(
                        speaker="claude",
                        listener="gpt",
                        on_line=2,
                        duration=1.8,
                        shot="reaction",
                        action="rebound",
                        marker="shock",
                    ),
                ],
            ),
        )
        _, scenes, _ = _compile(atlas, duration=8.0)
        compiled = scenes[0].composition["atlas_stage"]
        self.assertEqual(compiled["dialogue"]["axis_order"], ["claude", "gpt"])
        self.assertEqual(len(compiled["track"]), 3)
        self.assertEqual([g["pose"] for g in compiled["missing_poses"]], ["school_grieved", "school_explain"])

        _run_js(
            compiled,
            """
            const cl = byId.claude, gp = byId.gpt;
            // Across the entire timeline (including camera transitions), Claude stays left of GPT (180-deg axis lock)
            for (let t = 0; t <= 7.8; t += 0.2) {
              const cam = cameraAt(atlas, t, 1920, 1080);
              const proj = makeProjector(cam, 1920, 1080);
              const cX = proj(cl.wx, cl.wy, 0)[0];
              const gX = proj(gp.wx, gp.wy, 0)[0];
              assert(cX < gX, `Axis crossed at t=${t}: claude=${cX}, gpt=${gX}`);

              // Never two speakers or two bubbles competing at the same instant
              const sCl = standeeState(atlas, cl, t);
              const sGp = standeeState(atlas, gp, t);
              const speakers = [sCl, sGp].filter(s => s.role === 'speaker').length;
              const bubbles = [sCl, sGp].filter(s => Boolean(s.bubble)).length;
              assert(speakers <= 1, `Competing speakers at t=${t}`);
              assert(bubbles <= 1, `Competing bubbles at t=${t}`);
            }

            // Turn 1: Claude speaks, GPT listens with subtle dim and no bubble
            const t1Cl = standeeState(atlas, cl, 1.0);
            const t1Gp = standeeState(atlas, gp, 1.0);
            assert.equal(t1Cl.role, 'speaker');
            assert.equal(t1Cl.dim, 0);
            assert.equal(t1Cl.bubble, '怎么零分？');
            assert.equal(t1Gp.role, 'listener');
            assert(t1Gp.dim > 0);
            assert.equal(t1Gp.bubble, null);

            // Turn 2: GPT speaks, Claude dims cleanly
            const t2Cl = standeeState(atlas, cl, 3.6);
            const t2Gp = standeeState(atlas, gp, 3.6);
            assert.equal(t2Gp.role, 'speaker');
            assert.equal(t2Gp.bubble, '程序倒着找');
            assert.equal(t2Cl.role, 'listener');
            assert(t2Cl.dim > 0);
            assert.equal(t2Cl.bubble, null);

            // Turn 3: Reaction shot on Claude
            const t3Cl = standeeState(atlas, cl, 6.0);
            assert.equal(t3Cl.role, 'speaker');
            assert.equal(t3Cl.marker, 'shock');
            """,
        )

    def test_legacy_standee_unaffected_and_invalid_inputs_rejected(self):
        # Legacy standee without perform actions keeps perform.enabled = false
        _, scenes, _ = _compile(
            dict(
                world="legacy_check",
                nodes=[dict(id="cl", kind="character_standee", wx=-200, wy=100, t=0, present=True, src=CLAUDE_SCHOOL)],
            ),
            duration=4.0,
        )
        _run_js(
            scenes[0].composition["atlas_stage"],
            """
            const st = objectAt(atlas, byId.cl, 1.0).perform;
            assert.equal(st.enabled, false);
            assert.equal(st.dx, 0);
            """,
        )

        # Invalid target (non-standee), overlapping perform, out-of-bounds time, unknown action/marker
        bad_cases = [
            dict(
                nodes=[dict(id="card", kind="card", t=0)],
                actions=[dict(type="perform", target="card", action="lean", t=0.5, duration=0.5)],
            ),
            dict(
                nodes=[dict(id="cl", kind="character_standee", src=CLAUDE_SCHOOL, t=0)],
                actions=[
                    dict(type="perform", target="cl", action="lean", t=1.0, duration=1.0),
                    dict(type="perform", target="cl", action="rebound", t=1.5, duration=0.8),
                ],
            ),
            dict(
                nodes=[dict(id="cl", kind="character_standee", src=CLAUDE_SCHOOL, t=0)],
                actions=[dict(type="perform", target="cl", action="lean", t=3.8, duration=0.6)],
            ),
            dict(
                nodes=[dict(id="cl", kind="character_standee", src=CLAUDE_SCHOOL, t=0)],
                actions=[dict(type="perform", target="cl", action="backflip", t=0.5, duration=0.5)],
            ),
            dict(
                nodes=[dict(id="cl", kind="character_standee", src=CLAUDE_SCHOOL, t=0)],
                actions=[dict(type="perform", target="cl", action="lean", marker="fire", t=0.5, duration=0.5)],
            ),
            dict(
                nodes=[
                    dict(id="cl", kind="character_standee", src=CLAUDE_SCHOOL, wx=-300, t=0),
                    dict(id="gp", kind="character_standee", src=GPT_SCHOOL, wx=300, t=0),
                ],
                dialogue=dict(
                    cast=["cl", "gp"],
                    turns=[
                        dict(speaker="cl", t=0.5, duration=2.0),
                        dict(speaker="gp", t=2.0, duration=1.0),  # overlaps turn 1!
                    ],
                ),
            ),
            dict(
                nodes=[dict(id="cl", kind="character_standee", src=CLAUDE_SCHOOL, wx=-300, t=0)],
                dialogue=dict(
                    cast=["cl"],
                    turns=[dict(speaker="cl", listener="cl", t=0.5, duration=1.0)],
                ),
            ),
        ]
        for idx, bad in enumerate(bad_cases):
            with self.subTest(case=idx):
                with self.assertRaises(ValueError):
                    _compile(bad, duration=4.0)


if __name__ == "__main__":
    unittest.main()
