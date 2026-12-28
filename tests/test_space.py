import asyncio
import copy
import json
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np
from PIL import Image

from src.audio.motion_fx import events, motion_track
from src.config import PRESETS_DIR
from src.engine.space import validate_space
from src.engine.stage_builder import build_master_stage_html
from src.engine.timeline import build_preview_timeline, build_voice_and_timeline
from src.engine.validator import validate_project
from src.renderer.browser import find_browser_executable
from src.renderer.scene_cache import compute_scene_cache_entries
from src.renderer.snapshot import _capture_shots_async


class SpaceTests(unittest.TestCase):
    def setUp(self):
        self.project = json.loads((PRESETS_DIR/'space_gpu.json').read_text(encoding='utf8'))
        self.space = self.project['space']
        self.duration, self.scenes, self.subs = build_preview_timeline(self.project)

    def test_sample(self):
        report = validate_project(self.project)
        self.assertFalse(report.errors + report.warnings)
        self.assertEqual(20.5, self.duration)
        self.assertEqual(5, len(self.subs))
        self.assertEqual('适合并行，才是关键。', self.subs[-1].raw_text)
        html = build_master_stage_html(self.project, self.scenes, self.subs, self.duration)
        self.assertIn("data:application/octet-stream;base64,Z2xURg", html)
        self.assertIn("CineSpace.render", html)
        self.assertNotIn('<script src=', html)

    def test_invalid_inputs(self):
        for patch in (dict(keys=[]), dict(links=[["bad","split",1]]),
                      dict(sound={"gain":-1}), dict(model="../foo.glb"), dict(model="https://x/y.glb")):
            self.assertTrue(validate_space({**self.space, **patch}))
        for key, value in [('via',[0]), ('zoom',0), ('t',0), ('yaw',float('nan'))]:
            cfg=copy.deepcopy(self.space)
            cfg['keys'][1][key]=value
            self.assertTrue(validate_space(cfg))
        self.space['nodes'][2]['values']=[0,2,1]
        self.assertTrue(validate_space(self.space))

    def test_shared_camera_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            def keys():
                return [x.cache_key for x in compute_scene_cache_entries(
                    self.project,self.scenes,self.subs,615,30,1080,1920,'9:16',cache_root=Path(tmp))]
            start=keys()
            self.space['sound']['gain']=0
            self.assertEqual(start,keys())
            self.space['keys'][1]['yaw']+=1
            self.assertTrue(all(x!=y for x,y in zip(start,keys())))

    def test_motion_audio(self):
        pts=events(self.space,self.scenes)
        self.assertEqual(len(pts),len(set(pts)))
        self.assertEqual({'key','sweep','tap','impact'}, {k for t,k in pts})
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp)
            bundle=build_voice_and_timeline(self.project,tmp)
            path=motion_track(self.space,bundle,tmp)
            first=path.read_bytes()
            self.assertEqual(first,motion_track(self.space,bundle,tmp).read_bytes())
            with wave.open(str(path),'rb') as f:
                self.assertEqual(f.getnframes(),round(self.duration*48000))
                samples=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2')
                self.assertTrue(1000<max(abs(samples))<32767)
            self.space['sound']['enabled']=False
            self.assertIsNone(motion_track(self.space,bundle,tmp))

    def test_seek(self):
        try:
            find_browser_executable()
        except FileNotFoundError:
            self.skipTest('Chromium unavailable')
        html=build_master_stage_html(self.project,self.scenes,self.subs,self.duration,aspect='9:16')
        with tempfile.TemporaryDirectory() as tmp:
            paths=[Path(tmp)/f'{i}.jpg' for i in range(4)]
            shots=list(zip([15,2,17.2,15], paths))
            asyncio.run(_capture_shots_async(html,1080,1920,shots,max_edge=640))
            self.assertEqual(paths[0].read_bytes(),paths[-1].read_bytes())
            def center(path):
                with Image.open(path) as im:
                    return np.asarray(im.crop((45,210,315,430))).astype(float)
            self.assertGreater(np.mean(abs(center(paths[0])-center(paths[2]))),10)
            self.assertGreater(np.std(center(paths[0])),30)

    def test_portrait_stands(self):
        project = json.loads((PRESETS_DIR/'space_presenters.json').read_text(encoding='utf8'))
        self.assertFalse(validate_project(project).errors)
        node = project["space"]["nodes"][0]
        dur, scenes, subs = build_preview_timeline(project)
        html = build_master_stage_html(project, scenes, subs, dur)
        self.assertIn('data:image/png;base64,', html)
        node["images"][0] = '../outside.png'
        self.assertTrue(validate_space(project["space"]))
        node["images"] = []
        self.assertTrue(validate_space(project["space"]))
