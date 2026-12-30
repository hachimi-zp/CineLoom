"""Shot contracts and actual Chromium render paths for V14."""
import asyncio
import copy
import json
import unittest
from unittest.mock import patch

import numpy as np

from src.audio.lip_sync import attach_lips
from src.config import PRESETS_DIR
from src.engine.stage_builder import build_master_stage_html, iter_scene_assets
from src.engine.takes import ACTIONS, BUBBLES, FX, LAYOUTS, SHOTS, compile_take
from src.engine.timeline import build_preview_timeline
from src.engine.validator import validate_project
from src.renderer import video


class Takes(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads((PRESETS_DIR / "v14_gaokao_open.json").read_text(encoding="utf8"))
        self.take = self.doc["scenes"][0]["composition"]["atlas_stage"]["take"]

    def test_voice_timing_scores_and_assets(self):
        original = copy.deepcopy(self.doc)
        self.assertTrue(validate_project(self.doc).ok)
        duration, scenes, subs = build_preview_timeline(self.doc)
        self.assertEqual((duration, len(scenes), len(subs)), (20, 8, 8))
        self.assertAlmostEqual(subs[4].start_sec, 8.067)
        self.assertNotIn("|", subs[0].raw_text)
        papers = scenes[5].composition["atlas_stage"]["take"]["papers"]
        self.assertEqual([p["score"] for p in papers], [5, 0])
        self.assertEqual(len(list(iter_scene_assets(scenes[6]))), 3)
        self.assertEqual(original, self.doc)

    def test_axis_and_auto_coverage(self):
        axis = {}
        for i, shot in enumerate(["reverse", "reverse", "pullback"]):
            take = dict(self.take, shot="auto")
            compile_take({"take": take}, 3, axis)
            self.assertEqual(take["shot"], shot)
        self.take["cast"][0]["side"] = "right"
        with self.assertRaisesRegex(ValueError, "越轴"):
            compile_take({"take": self.take}, 3, axis)
        self.take["reset_axis"] = True
        compile_take({"take": self.take}, 3, axis)

    def test_invalid_input(self):
        for key, value in [("shot", "unknown"), ("pace", "short"), ("layout", "random"),
                           ("title", ["one"]), ("lines", [dict(text="hi", start=0,end=2,speaker=1)]),
                           ("lines", [dict(text="a",start=0,end=1), dict(text="b",start=.9,end=2)])]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                compile_take({"take":dict(self.take, **{key:value})}, 3, {})
        self.take["cast"][0]["beats"] = [{"action":"tap", "t":2, "duration":1.4}]
        self.assertFalse(validate_project(self.doc).ok)

    @patch('src.audio.lip_sync.decode_mono_pcm')
    def test_lips_use_local_clock(self, decode):
        decode.return_value = np.r_[np.ones(24000)*.5, np.zeros(19*24000)]
        _, scenes, _ = build_preview_timeline(self.doc)
        attach_lips(scenes, None)
        self.assertGreater(max(scenes[0].composition["atlas_stage"]["levels"]), 80)
        self.assertEqual(max(scenes[1].composition["atlas_stage"]["levels"]), 0)

    def test_chromium_actions_and_pages(self):
        duration, scenes, subs = build_preview_timeline(self.doc)
        html = build_master_stage_html(self.doc, scenes, subs, duration, fps=60, aspect="16:9")
        async def check(cdp):
            expr = """(() => {
              const sc=__CINELOOM_CONFIG.scenes[6], k=sc.composition.atlas_stage.take;
              const all=k.cast, actions=Object.keys(CineTakes.actions);
              const data=INPUT;
              const rows=[];
              for(let i=0;i<actions.length;i++){
                const [layout,n]=Object.entries(data.layouts)[i%7];
                k.layout=layout;
                k.cast=all.slice(0,n);
                k.shot=data.shots[i%8];
                if(k.shot==='shoulder'){k.cast=all.slice(0,2);k.layout='solo';}
                k.cast[0].action=actions[i];
                k.cast[0].fx=data.fx[i%6];
                k.lines=[{start:0,end:2,text:'问题|在哪里？',speaker:0,style:data.bubbles[i%5]}];
                k.breakout=true;k.bridge=true;
                window.__renderAt(sc.start+.67, Math.round((sc.start+.67)*60));
                const p=CineTakes.pose(k.cast[0],.67,2,.5);
                rows.push(Object.values(p).every(v=>typeof v!=='number'||Number.isFinite(v))
                  && ['open','lift','head','hand','other','hair','fringe','pendant','hem','dx','lean']
                    .every(key=>p[key]===0));
              }
              return {actions,rows};
            })()""".replace("INPUT",json.dumps(dict(layouts=LAYOUTS,fx=FX,bubbles=BUBBLES,shots=SHOTS)))
            result=await cdp("Runtime.evaluate", {"expression":expr,"returnByValue":True})
            value=result["result"]["value"]
            self.assertEqual(value["actions"],ACTIONS)
            self.assertEqual(value["rows"],[True]*24)
        asyncio.run(video._browser_session(0,html,960,540,video.find_browser_executable(),False,check))
