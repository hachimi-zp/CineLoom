import json
import subprocess
import unittest
from pathlib import Path

from src.config import PRESETS_DIR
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
