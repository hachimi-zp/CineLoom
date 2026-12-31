"""V15 regression fixtures for cuts, seekable diagrams and single-variable experiments."""
import json
import subprocess
import unittest

import numpy as np

from src.audio.micro_sfx import _filter_transitions_only, collect_events
from src.config import BASE_DIR, PRESETS_DIR
from src.engine.atlas_review import frame_risks, review_timeline
from src.engine.growth import manifest, select_cut
from src.engine.timeline import build_preview_timeline


def scene(seconds, **atlas):
    return dict(scene_id="hybrid", duration_sec=seconds, composition=dict(atlas_stage=atlas))


def compile_atlas(*scenes):
    return build_preview_timeline(dict(title="试镜", audio_mode="dialogue", scenes=list(scenes)))


def stage(sc):
    return sc.composition["atlas_stage"]


def sample():
    return json.loads((PRESETS_DIR / "v15_gaokao_20s.json").read_text(encoding="utf-8"))


class OpeningReview(unittest.TestCase):
    def test_hook_through_actual_boundary(self):
        for seconds in [3.5, 4, 4.23, 5.102, 7.6]:
            with self.subTest(seconds=seconds):
                _, scenes, subs = compile_atlas(
                    scene(seconds, world="a", nodes=[dict(id="cover", kind="prompt_showcase", style="hook_slam")]),
                    scene(2, world="b", nodes=[dict(id="paper"), dict(id="late", t=.7),
                                               dict(id="fade", present=False)]))
                hook = stage(scenes[0])["nodes"][0]
                self.assertEqual(hook["hook_end"], scenes[1].start_sec)
                self.assertEqual(hook["total_dur"], min(seconds, 4))
                first, late, fade = stage(scenes[1])["nodes"]
                self.assertTrue(first["present"])
                self.assertFalse(late.get("present") or fade["present"])
                self.assertFalse(review_timeline(scenes, [])["empty_intervals"])

    def test_timeline_reports_and_explicit_empty(self):
        _, scenes, _ = compile_atlas(scene(23, nodes=[dict(kind="chart_card", id="late", t=13, payoff=True)]))
        check = manifest({}, scenes, [], 23)["atlas_review"]
        self.assertTrue(check["late_payoff"])
        self.assertEqual(check["check_chart_sources"], ["late"])
        self.assertEqual(check["empty_intervals"], [[0, 13]])
        stage(scenes[0])["allow_empty"] = True
        stage(scenes[0])["nodes"][0]["illustrative"] = True
        check = review_timeline(scenes, [dict(start=15, end=17), dict(start=18, end=19)])
        self.assertFalse(check["empty_intervals"] or check["check_chart_sources"])
        self.assertEqual(check["review_holds"][-1]["lines"], 2)

    def test_decoded_frame_checks(self):
        frames = np.zeros((67, 90, 160), np.uint8)
        frames[3:, :, 80:] = 245
        checks = frame_risks(frames)
        self.assertEqual(checks["near_empty"], [[0, .3]])
        self.assertEqual(checks["low_motion"], [[.3, 6.6]])

    def test_persona_cuts(self):
        project = json.loads((PRESETS_DIR/"v11_stop_persona_myth.json").read_text(encoding="utf-8"))
        for cut in ("full", "short"):
            p = select_cut(project, cut)
            duration, scenes, subs = build_preview_timeline(p)
            info = manifest(p, scenes, subs, duration)["atlas_review"]
            self.assertFalse(info["late_payoff"] or info["check_chart_sources"])
            self.assertFalse(info["empty_intervals"])

    def test_transition_decisions(self):
        audit = []
        events = [(0, "card_pop", .6), (1, "whoosh_soft", .2), (2, "whoosh_fast", .8),
                  (3, "whoosh_fast", .5), (4.3, "whoosh_soft", .33)]
        self.assertEqual(_filter_transitions_only(events, audit=audit),
                         [(2, "whoosh_fast", .36), (4.3, "whoosh_soft", .33)])
        self.assertEqual([x["reason"] for x in audit],
                         ["not_transition", "replaced_by_louder", "kept", "within_gap", "kept"])


class Explainer(unittest.TestCase):
    def test_regrade_and_camera_mix(self):
        p = sample()
        duration, scenes, subs = build_preview_timeline(p)
        self.assertEqual(duration, 20)
        a = stage(scenes[0])
        sheet = a["nodes"][0]
        first, second = sheet["pair"]
        trial = sheet["steps"][1]["trial"]
        self.assertEqual([(d["letter"], d["score"]) for d in (first, second, trial)],
                         [("C", 5), ("D", 0), ("C", 5)])
        for d in (second, trial):
            self.assertEqual(d["reply"][d["index"]], d["letter"])
        self.assertEqual(manifest(p, scenes, subs, duration)["atlas_review"]["payoff"][0]["at"], 0)
        self.assertEqual([(round(t, 3), name) for t, name, _ in collect_events(scenes, subs, p)],
                         [(3.615, "whoosh_soft"), (6.65, "whoosh_soft"), (16.78, "whoosh_soft")])
        self.js(a, """
            assert.equal(state(nodes[0],16).pair[1].score,5);
            assert.equal(state(nodes[0],9).pair[1].score,0);
            assert.equal(state(nodes[0],18).previous.letter,'D');
            assert.equal(state(nodes[0],12).active.mode,'replace');
            assert.equal(nodes[0].pair[1].score,0);
        """)

    @staticmethod
    def js(atlas, checks):
        subprocess.run(["node", "-e", """
            global.window = global;
            require('./web/stage/core.js');
            require('./web/stage/spatial_atlas.js');
            const assert = require('node:assert/strict');
            const {stepState:state, moving, holdKey} = CineSpatialAtlas;
            const atlas = JSON.parse(process.argv[1]), nodes = atlas.nodes;
        """ + checks, json.dumps(atlas)], check=True, cwd=BASE_DIR)

    def test_seekable_rows_and_curves(self):
        _, scenes, _ = compile_atlas(scene(5, experiments=[dict(id="m", rule="measurement", value=6, max=8)],
            timed_captions=[dict(start=1, end=3, text="读数")],
            nodes=[dict(id="row", items=["待测"], present=True,
                        steps=[dict(on_keyword="读数", index=0, bind="m", prefix="实测 ")]),
                   dict(id="line", kind="chart_card", values=[0, 2], labels=["a", "b"],
                        steps=[dict(index=1, on_line=0, duration=1, bind="m")]),
                   dict(id="radar", kind="radar_card", axes=["a", "b", "c"], series=[dict(values=[1, 2, 3])],
                        steps=[dict(index=2, value=5, t=1, duration=1), dict(index=1, t=3)])]))
        self.js(stage(scenes[0]), """
            assert.equal(state(nodes[0],4).items[0],'实测 6');
            assert.equal(state(nodes[0],0).items[0],'待测');
            assert.equal(state(nodes[1],1.5).series[0].values[1],4);
            assert.equal(state(nodes[1],4).series[0].values[1],6);
            assert.equal(state(nodes[1],.5).series[0].values[1],2);
            assert.equal(state(nodes[2],4).series[0].values[2],5);
            assert.equal(state(nodes[2],4).active.index,1);
            const paper = {...atlas, nodes:[nodes[0]]};
            assert(moving(paper,1.2));
            assert.equal(holdKey(paper,1.2,1920,1080),null);
            assert.notEqual(holdKey(paper,0,1920,1080),holdKey(paper,2,1920,1080));
        """)

    def test_reject_bad_steps_and_rule_drift(self):
        for change in [dict(answer="A"), dict(points=2), dict(variant_of="missing")]:
            p = sample()
            p["scenes"][0]["composition"]["atlas_stage"]["experiments"][1].update(change)
            with self.assertRaises(ValueError):
                build_preview_timeline(p)
        for steps in [[dict(index=-1)], [dict(index=1)], [dict(index=0, duration=0)],
                      [dict(index=0, t=1.9)], [dict(index=0, t=1), dict(index=0, t=1.2)]]:
            with self.assertRaises(ValueError):
                compile_atlas(scene(2, nodes=[dict(id="r", items=["a"], steps=steps)]))

    def test_measurement_pair_and_incompatible_scale(self):
        a = dict(experiments=[dict(id="a", rule="measurement", value=1, max=4),
                              dict(id="b", variant_of="a", value=3)],
                 nodes=[dict(id="pair", comparison=dict(control="a", test="b"))])
        _, scenes, _ = compile_atlas(scene(3, **a))
        self.assertEqual(stage(scenes[0])["nodes"][0]["pair"][1]["ratio"], .75)
        a["experiments"][1] = dict(id="b", rule="measurement", value=3, max=7)
        with self.assertRaisesRegex(ValueError, "量表"):
            compile_atlas(scene(3, **a))
