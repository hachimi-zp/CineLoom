"""Regression tests for the V11 word-timed spatial atlas."""
import json
import subprocess
import unittest
from unittest.mock import patch

import numpy as np

from src.audio.lip_sync import attach_lips
from src.audio.micro_sfx import collect_events
from src.config import BASE_DIR, PRESETS_DIR
from src.engine.timeline import build_preview_timeline
from src.engine.validator import validate_project


def scene(**atlas):
    return {"scene_id": "hybrid", "duration_sec": 4,
            "composition": {"atlas_stage": atlas}}


def fixture():
    return {"title": "试镜", "audio_mode": "dialogue", "shutter_angle": 180, "scenes": [
        scene(nodes=[{"id": "first", "kind": "model_card"}, {"id": "second"}]),
        scene(word_marks=[{"text": "值", "t": 1.5}, {"text": "值", "t": .3}],
              timed_captions=[{"text": "数值", "start": .25, "end": 1.25}],
              nodes=[{"id": "stack", "kind": "voxel_stack", "on_keyword": "值"}],
              actions=[{"type": "read", "target": "first", "on_word": "值",
                        "occurrence": 2, "offset": -.2, "duration": 2, "ramp": .5}]),
    ]}


class AtlasMotion(unittest.TestCase):
    def test_word_clock_subtitle_fallback_and_sound(self):
        project = fixture()
        _, scenes, subs = build_preview_timeline(project)
        a, b = [s.composition["atlas_stage"] for s in scenes]
        self.assertIs(a["motion"], b["motion"])
        self.assertEqual(a["nodes"][-1]["enter"], 4.75)
        self.assertAlmostEqual(b["motion"][0]["start"], 5.3)
        effects = [(round(t, 3), name) for t, name, _ in collect_events(scenes, subs, project)]
        self.assertEqual(effects.count((5.55, "whoosh_soft")), 1)
        self.assertIn((5.8, "ui_tick"), effects)
        self.assertIn((7.05, "whoosh_soft"), effects)
        self.assertNotIn("motion", project["scenes"][0]["composition"]["atlas_stage"])

    def test_bad_actions_are_rejected_before_render(self):
        for change in [{"occurrence": 3}, {"on_word": "不存在"}, {"ramp": 1.5},
                       {"duration": -1}, {"offset": 9}, {"target": "stack"},
                       {"type": "explode"}, {"type": "resize", "target": "stack", "scale": 0}]:
            with self.subTest(change=change):
                project = fixture()
                project["scenes"][1]["composition"]["atlas_stage"]["actions"][0].update(change)
                with self.assertRaisesRegex(ValueError, "atlas_stage"):
                    build_preview_timeline(project)
        project = fixture()
        project["scenes"][1]["composition"]["atlas_stage"]["actions"].append(
            {"type": "read", "target": "second", "t": 1.6, "duration": 1})
        with self.assertRaisesRegex(ValueError, "重叠"):
            build_preview_timeline(project)

    def test_world_and_flow_bounds(self):
        project = fixture()
        atlas = project["scenes"][1]["composition"]["atlas_stage"]
        atlas["world"] = "separate"
        with self.assertRaisesRegex(ValueError, "目标"):
            build_preview_timeline(project)
        atlas.pop("world")
        atlas["edges"] = [{"from": "first", "to": "second", "t": 3.9, "flow": .5}]
        with self.assertRaisesRegex(ValueError, "flow"):
            build_preview_timeline(project)

    def test_preset_and_lip_tracks(self):
        project = json.loads((PRESETS_DIR / "v11_memory_budget.json").read_text(encoding="utf-8"))
        report = validate_project(project)
        self.assertTrue(report.ok, report.errors)
        self.assertFalse(report.warnings or report.missing_assets)
        duration, scenes, subs = build_preview_timeline(project)
        self.assertEqual(round(duration * 60), 2916)
        self.assertEqual(len(subs), 15)
        stages = [s.composition["atlas_stage"] for s in scenes]
        self.assertEqual({m["type"] for m in stages[-1]["motion"]}, {"explode", "read", "resize", "gesture"})
        with patch("src.audio.lip_sync.decode_mono_pcm", return_value=np.ones(round(duration * 24000))):
            attach_lips(scenes, None)
        self.assertGreater(max(stages[0]["levels"]), 90)
        self.assertNotIn("levels", stages[1])
        self.assertAlmostEqual(len(stages[-1]["levels"]), 30 * (duration-scenes[-1].start_sec))

    def test_projection_round_trip_and_seek(self):
        subprocess.run(["node", "-e", """
          global.window = global;
          require('./web/stage/core.js');
          require('./web/stage/spatial_atlas.js');
          const assert = require('node:assert/strict');
          const {actionAt,objectAt,moving,makeProjector,readingProjector} = CineSpatialAtlas;
          const n = {id:'x', wx:237, wy:-48, w:512, h:310, label:'16 GB'};
          const cam = {x:40, y:23, z:1.18, yaw:.26, tilt:.9};
          const read = {type:'read', target:'x', start:1,end:4,ramp:.5};
          const world = {motion:[read,{type:'resize',target:'x', start:5,end:6,scale:.25,label:'4 GB'}]};
          for (const [w,h] of [[1920,1080],[1080,1920]]) {
            const p = makeProjector(cam,w,h);
            for (const t of [4,1,2.5,1]) {
              const q = readingProjector(cam,n,actionAt(read,t),w,h,9);
              for (const x of [-19,493]) for (const y of [-203,107]) {
                const [a,b] = q(x,y);
                if(t===2.5) {
                  assert(a>w*.08 && a<w*.92 && b>h*.155 && b<h*.78);
                  assert.equal(q(x,107)[0],a);
                  assert.equal(q(493,y)[1],b);
                } else {
                  const [u,v] = p(x,y,9);
                  assert(Math.hypot(a-u,b-v)<1e-8);
                }
              }
            }
          }
          assert(moving(world,1.3) && !moving(world,2.2) && moving(world,3.8));
          assert(moving(world,5.3) && !moving(world,6.1));
          assert.equal(objectAt(world,n,7).scale,.25);
          assert.equal(objectAt(world,n,3).scale,1);
          assert.equal(objectAt(world,n,6.1).label,'4 GB');
          assert.equal(objectAt(world,n,3).label,'16 GB');
        """], check=True, cwd=BASE_DIR)
