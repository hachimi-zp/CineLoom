"""Regression coverage for export profiles, CLI and Studio entry points."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import app
import cineloom
from src.config import APP_VERSION, BASE_DIR, PRESETS_DIR, video_settings
from src.engine import pipeline
from src.engine.validator import validate_project


class ExportProfiles(unittest.TestCase):
    def test_version(self):
        self.assertIn(f'version = "{APP_VERSION[1:]}"', (BASE_DIR/'pyproject.toml').read_text())
        self.assertEqual(app.app.test_client().get('/api/meta').get_json()['version'], APP_VERSION)

    def test_comic_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"comic.json"
            cineloom.main(["--comic", str(BASE_DIR/"stories/tea.json"), str(out)])
            self.assertTrue(validate_project(json.loads(out.read_text(encoding='utf8'))).ok)

    def test_studio_options(self):
        self.assertEqual(app._motion_options(dict(profile="draft",fps=60))["fps"],24)
        self.assertEqual(app._motion_options(dict(profile="preview",fps=24))["fps"],30)
        self.assertEqual(video_settings("master",60),(1080,60))
        for bad in ["invalid", None, []]:
            with self.assertRaises(ValueError):
                app._motion_options(dict(profile=bad))

    def test_studio_audit(self):
        client=app.app.test_client()
        with client.get('/') as page:
            html=page.get_data(as_text=True)
        self.assertIn('id="renderProfile"',html)
        self.assertIn("fetch('/api/audit-svgs')",html)
        self.assertGreater(client.get('/api/audit-svgs').get_json()["total_svgs"],0)

    def test_render_sizes(self):
        doc=json.loads((PRESETS_DIR/'v12_card_graphics.json').read_text(encoding="utf8"))
        with tempfile.TemporaryDirectory() as tmp, patch.object(pipeline,'OUTPUT_DIR',Path(tmp)), \
                patch.object(pipeline,'render_stage_to_mp4') as render:
            for profile, short, fps in [('master',1080,60),('draft',540,24),('preview',720,30)]:
                result=pipeline.run_cineloom_pipeline(project=doc,output_name='same',fps=60,
                    profile=profile,aspect='both',custom_bgm='none',render_cover=False,
                    micro_sfx=False,use_cache=False,export_pack=False)
                self.assertEqual(result['run_id'],'same' if profile=='master' else 'same_'+profile)
                self.assertEqual(result['fps'],fps)
                long=short*16//9
                self.assertEqual([(c.kwargs['width'],c.kwargs['height'],c.kwargs['fps'])
                                  for c in render.call_args_list],[(long,short,fps),(short,long,fps)])
                render.reset_mock()
