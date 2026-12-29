import asyncio
import json
import tempfile
import subprocess
import unittest
from pathlib import Path

from src.config import PRESETS_DIR
from src.engine.stage_builder import build_master_stage_html
from src.renderer.browser import find_browser_executable
from src.renderer.snapshot import _capture_shots_async
from src.engine.timeline import build_preview_timeline
from src.engine.validator import validate_project


class TemperatureTest(unittest.TestCase):
    def setUp(self):
        self.project = json.loads((PRESETS_DIR / 'temperature.json').read_text(encoding='utf8'))

    def test_timing_and_cast(self):
        report = validate_project(self.project)
        self.assertTrue(report.ok, report.errors)
        self.assertEqual(report.warnings, [])
        duration, scenes, subs = build_preview_timeline(self.project)
        self.assertAlmostEqual(duration, 57)
        self.assertEqual(len(scenes), 12)
        self.assertEqual(len(subs), 23)
        self.assertAlmostEqual(subs[0].end_sec, 2.138)
        self.assertAlmostEqual(subs[-1].end_sec, duration)
        for row in self.project['scenes']:
            duration = row['duration_sec']
            self.assertAlmostEqual(duration * 60, round(duration * 60))
            for effect in row['sfx_events']:
                self.assertTrue(0 <= effect['t'] < duration)
        self.project['scenes'][0]['composition']['temperature_stage']['cast'][0]['src'] = 'missing.png'
        self.assertFalse(validate_project(self.project).ok)

    def test_reject_bad_cues(self):
        row = self.project['scenes'][0]
        stage = row['composition']['temperature_stage']
        for key, value in [('beat', -1), ('beat', row['duration_sec']), ('captions', []),
                           ('captions', ['a', ' ']), ('layout', 'typo')]:
            with self.subTest(key=key):
                old = stage[key]
                stage[key] = value
                self.assertFalse(validate_project(self.project).ok)
                stage[key] = old

    def test_temperatures_and_shutter(self):
        subprocess.run(['node', '-e', """
            global.window = global;
            require('./web/stage/temperature.js');
            const assert = require('node:assert/strict');
            const {distribution, moving} = CineTemperature;
            const p = [.6, .3, .1];
            assert.deepEqual(distribution(p, .5).map(v=>Math.round(v*1000)),[783,196,22]);
            assert.deepEqual(distribution(p, 2).map(v=>Math.round(v*1000)),[473,334,193]);
            for(const t of [.5,1,2]){
                const q = distribution(p,t);
                assert(Math.abs(q.reduce((a,b)=>a+b)-1)<1e-10);
                assert(q[0]>q[1] && q[1]>q[2]);
            }
            const drum = {layout:'machine', beat:2.48};
            assert(moving(drum, 2.9));
            assert(!moving(drum, 4.8));
        """], cwd=Path(__file__).resolve().parents[1], check=True)

    def test_shared_camera_seams(self):
        subprocess.run(['node', '-e', """
            global.window = global;
            require('./web/stage/core.js');
            require('./web/stage/temperature.js');
            const assert = require('node:assert/strict');
            const {camera, moving} = CineTemperature;
            const rows = require('./presets/temperature.json').scenes;
            for (const i of [3,4,5,6]) {
                const a=rows[i].composition.temperature_stage;
                const b=rows[i+1].composition.temperature_stage;
                const d=rows[i].duration_sec, next=rows[i+1].duration_sec;
                assert.equal(rows[i+1].transition,'none');
                if(i<5){
                    assert(moving(a,d-.12,d));
                    assert(moving(b,.12,next));
                }
                for (const portrait of [false,true]) {
                    const before=camera(a.layout,d,d,portrait);
                    const after=camera(b.layout,0,next,portrait);
                    for(const coords of [[0,0,0],[-725,0,0],[0,-619,120]]){
                        assert.deepEqual(before.project(...coords),after.project(...coords));
                    }
                    // Both pieces must run forward through the seam, even when rendering out of order.
                    if(i<5){
                        const at=t=>t<0?camera(a.layout,d+t,d,portrait):camera(b.layout,t,next,portrait);
                        const h=1/6000;
                        const sample=t=>at(t).project(-275,164);
                        for (let axis=0;axis<2;axis++){
                            const l=sample(-h)[axis], m=sample(0)[axis], r=sample(h)[axis];
                            assert(Math.abs(l+r-2*m)<.005);
                        }
                    }
                }
            }
        """], cwd=Path(__file__).resolve().parents[1], check=True)

    def test_seek_into_reveal_and_back(self):
        try:
            find_browser_executable()
        except FileNotFoundError:
            self.skipTest("Chromium unavailable")
        duration, scenes, subs = build_preview_timeline(self.project)
        html = build_master_stage_html(self.project, scenes, subs, duration, fps=60,
                                       aspect='16:9', shutter_angle=180, shutter_samples=4)
        with tempfile.TemporaryDirectory() as folder:
            # A cold seek and a backward seek must reconstruct the same blurred background.
            frames = [(sec, Path(folder) / f'{i}.jpg')
                      for i, sec in enumerate([21.5, 17.15, 22.55, 21.5])]
            asyncio.run(_capture_shots_async(html, 1920, 1080, frames, max_edge=480, fps=60))
            images = [file.read_bytes() for _, file in frames]
            self.assertEqual(images[0], images[-1])
            self.assertEqual(len(set(images)), 3)
