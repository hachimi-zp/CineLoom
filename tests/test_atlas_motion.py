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

    def test_studio_controls_and_defaults(self):
        project = fixture()
        a = project["scenes"][0]["composition"]["atlas_stage"]
        a.update(finish="studio", camera_stops=[{}, {
            "t": 1, "lens": 1.1, "orbit_node": "first", "dolly": .91, "arc": -115,
        }])
        a["nodes"].append({"kind": "memory_module", "id": "dimm", "wy": 615})
        _, scenes, _ = build_preview_timeline(project)
        world = scenes[1].composition["atlas_stage"]
        self.assertEqual(world["finish"], "studio")
        self.assertEqual(world["track"][1]["pivot"], [0, 0])
        self.assertEqual(world["track"][1]["arc"], -115)
        ram = next(n for n in world["nodes"] if n["id"] == "dimm")
        self.assertEqual((ram["w"], ram["h"]), (480, 180))
        self.assertNotIn("lens", world["track"][0])

    def test_invalid_studio_options(self):
        for change in [{"lens": 0}, {"lens": float("nan")}, {"arc": float("inf")},
                       {"dolly": -1}, {"finish": "bad"}, {"orbit_node": "missing"}]:
            with self.subTest(change=change):
                project = fixture()
                project["scenes"][0]["composition"]["atlas_stage"].update(change)
                with self.assertRaisesRegex(ValueError, "atlas_stage"):
                    build_preview_timeline(project)

    def test_orbit_target_screen_position_and_camera_seams(self):
        subprocess.run(["node", "-e", """
          global.window = global;
          require('./web/stage/core.js');
          require('./web/stage/spatial_atlas.js');
          const assert = require('node:assert/strict');
          const {cameraAt,makeProjector,readingProjector} = CineSpatialAtlas;
          const track = [
            {cam_x:-70,cam_y:15,zoom:.9,yaw_deg:-35,tilt_x_deg:40,lens:1.1},
            {start:1,end:3,cam_x:120,cam_y:85,zoom:1.3,yaw_deg:27,tilt_x_deg:55,
             pivot:[75,95],lens:1.7,dolly:.74,ease:'60/60'}
          ];
          const world = {nodes:[],track,portrait_zoom:.52};
          for(const [w,h] of [[1920,1080],[1080,1920]]) {
            const pose=t=>cameraAt(world,t,w,h);
            const point=t=>makeProjector(pose(t),w,h)(75,95);
            const a=point(1),b=point(3);
            for(const t of [1.00001,2.37,2,2.99999,1.1]) {
              const u=CineCore.applyEase((t-1)/2,'60/60');
              for(const j of [0,1]) assert(Math.abs(point(t)[j]-(a[j]+(b[j]-a[j])*u))<1e-6);
            }
            const middle=pose(2);
            assert(Math.abs(middle.lens-1.4)<1e-6);
            assert(Math.abs(middle.z-1.1*.74*(h>w?.52:1))<1e-6);
            const card={wx:75,wy:95,w:440,h:260};
            const r=readingProjector(middle,card,0,w,h,0)(295,225);
            const p=makeProjector(middle,w,h)(295,225);
            assert(Math.hypot(r[0]-p[0],r[1]-p[1])<1e-6);
            track[1].arc=175;
            const bent=pose(2);
            assert(Math.abs(Math.hypot(bent.x-middle.x,bent.y-middle.y)-175)<1e-6);
            for (const t of [1,3]) {
              const q=pose(t),near=pose(t===1?t+.00001:t-.00001);
              assert(Math.hypot(q.x-near.x,q.y-near.y)<.001);
            }
            delete track[1].arc;
          }
        """], check=True, cwd=BASE_DIR)

    def test_prompt_journey_preset_and_props(self):
        from src.engine.stage_builder import build_master_stage_html

        preset = json.loads((PRESETS_DIR / "v11_prompt_journey.json").read_text(encoding="utf-8"))
        report = validate_project(preset)
        self.assertTrue(report.ok, f"v11_prompt_journey 校验失败: {report.errors}")
        self.assertEqual(report.errors, [])
        self.assertEqual(report.warnings, ["首幕纯开场超过 5 秒，建议使用 hook_slam 或 fast_hook 并压缩口播至 4 秒内"])
        self.assertEqual(report.missing_assets, [])
        total, scenes, subs = build_preview_timeline(preset)
        self.assertEqual(len(scenes), 11)
        self.assertGreater(total, 110.0)
        html = build_master_stage_html(preset, scenes, subs, total, fps=60, aspect="16:9")
        self.assertIn("window.CineJourney", html)

        for bad in ({"prop": "unknown", "beats": []}, {"prop": "earth", "beats": [3.0, 1.0]}):
            with self.subTest(bad=bad):
                project = fixture()
                project["scenes"][0]["composition"]["atlas_stage"]["nodes"].append(
                    {"id": "jp_bad", "kind": "journey_prop", "wx": 0, "wy": 0, "w": 400, "h": 300, **bad}
                )
                with self.assertRaisesRegex(ValueError, "atlas_stage"):
                    build_preview_timeline(project)

    def test_caption_multiline_wrap_without_compression(self):
        subprocess.run(["node", "-e", """
          global.window = global;
          require('./web/stage/core.js');
          require('./web/stage/spatial_atlas.js');
          const assert = require('node:assert/strict');
          const {wrapCaptionLines} = CineSpatialAtlas;
          const measure = (s) => {
            let w = 0;
            for (const ch of s) w += /[A-Za-z0-9 .,_-]/.test(ch) ? 26 : 46;
            return {width: w};
          };
          const ctx = {measureText: measure};
          // Short line stays single-line
          assert.deepEqual(wrapCaptionLines(ctx, '披件白大褂不涨智商。', 950), ['披件白大褂不涨智商。']);
          // Long line breaks cleanly after punctuation without orphan punctuation or horizontal squishing
          const longZh = '沃顿商学院拉六个前沿模型测博士难题：封它当“顶级专家”，准确率并没稳定提升。';
          const wrapped = wrapCaptionLines(ctx, longZh, 950);
          assert.equal(wrapped.length, 2);
          assert.equal(wrapped[0], '沃顿商学院拉六个前沿模型测博士难题：');
          assert.equal(wrapped[1], '封它当“顶级专家”，准确率并没稳定提升。');
          for (const ln of wrapped) {
            assert(measure(ln).width <= 950);
            assert(!/^[，。、：；？！）】”’]/.test(ln));
          }
          // English tokens stay intact
          const mixed = 'EMNLP 2024 测了 162 种人设和 2410 道事实题，结论如出一辙。';
          const wrappedMixed = wrapCaptionLines(ctx, mixed, 950);
          assert(wrappedMixed.join('').includes('EMNLP'));
          assert(wrappedMixed.every((ln) => !ln.endsWith('EM') && !ln.startsWith('NLP')));
        """], check=True, cwd=BASE_DIR)
