"""Regression tests for time markers, illustration assets and Studio previews."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import app
from src.engine.cover_builder import build_vertical_cover_html
from src.engine.stage_builder import build_master_stage_html
from src.engine.timeline import build_preview_timeline, build_voice_and_timeline, scene_durations
from src.engine.validator import validate_project
from src.renderer.scene_cache import compute_scene_cache_entries


class TestPrintStage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.project = {
            "audio_mode": "beat_sync", "bpm": 120, "beat_times": [0.07, 0.52, 1.02, 1.48, 2.1],
            "scenes": [{"scene_id": "hybrid", "beats": 2, "composition": {"sky": {}}} for _ in range(2)]
        }

    def test_preview_export_and_validation_use_same_markers(self):
        report = validate_project(self.project)
        self.assertTrue(report.ok, report.errors)
        total, scenes, _ = build_preview_timeline(self.project)
        full = build_voice_and_timeline(self.project, self.root)
        self.assertAlmostEqual(total, 2.1)
        self.assertEqual(total, report.est_duration_sec)
        self.assertEqual(total, full.total_dur)
        self.assertAlmostEqual(scenes[1].start_sec, 1.02)
        self.assertEqual(scenes[1].start_sec, full.timed_scenes[0].end_sec)

    def test_mixed_durations_and_grid_tail(self):
        times = scene_durations([{"duration_sec": .75}, {"beats": .5}, {"beats": 2}],
                                120, [0, .5, 1., 1.55])
        for actual, expected in zip(times, [.75, .25, 1.05]):
            self.assertAlmostEqual(actual, expected)
        self.assertEqual(scene_durations([{"beats": 2}], 120), [1.0])

    def test_invalid_marker_order_and_missing_layers(self):
        for invalid in ([.2, .1], [0, 0], [-1, 0], [0, float("nan")], "0,1"):
            self.assertFalse(validate_project(dict(self.project, beat_times=invalid)).ok)
        self.project["scenes"][0]["composition"]["print_stage"] = {"layout": "split"}
        self.assertFalse(validate_project(self.project).ok)

    def test_poster_reuses_illustration_and_escapes_title(self):
        cover = {"theme": "print_stage", "title": "</script>中文标题"}
        self.project["cover"] = cover
        self.assertFalse(validate_project(self.project).ok)
        cover["hero_asset"] = "editorial/quill_pen.png"
        self.assertTrue(validate_project(self.project).ok)
        html = build_vertical_cover_html(self.project)
        self.assertIn("data:image/png;base64,", html)
        self.assertIn("CineCore.setViewport(1080,1440", html)
        self.assertNotIn("</script>中文标题", html)

    def test_vertical_stage_inlines_illustration_and_focus(self):
        comp = self.project["scenes"][0]["composition"]
        comp.update(background_image={"src": "editorial/riemann_window.jpg", "vertical": {"focus_x": .65}})
        total, scenes, subs = build_preview_timeline(self.project)
        html = build_master_stage_html(self.project, scenes, subs, total, aspect="9:16")
        self.assertIn("data:image/jpeg;base64,", html)
        self.assertIn('"focus_x": 0.65', html)
        self.assertIn('"height": 1920', html)
        self.assertIn('"beats": [0.07, 0.52, 1.02, 1.48, 2.1]', html)
        self.assertIn("global.CinePrint =", html)

    def test_content_cache_tracks_editorial_and_pack_replacements(self):
        path = self.root / "hero.svg"
        actor = {"character": "demo", "pose": "hero", "pack_dir": str(self.root)}
        def key():
            _, scenes, _ = build_preview_timeline(self.project)
            return compute_scene_cache_entries(self.project, scenes, [], 63, 30, 1920, 1080,
                                               "16:9", cache_root=self.root)[0].cache_key
        for comp in ({"actors": [actor]}, {"diagonal_split": {"left": {"actor": actor}}},
                     {"portrait_parade": {"items": [{"src": str(path)}]}},
                     {"background_image": {"src": str(path)}},
                     {"quill_manuscript": {"quill_src": str(path)}}):
            self.project["scenes"][0]["composition"] = comp
            path.write_text('<svg fill="red"/>')
            before = key()
            stamp = path.stat().st_mtime_ns
            path.write_text('<svg fill="tan"/>')
            os.utime(path, ns=(stamp, stamp))
            self.assertNotEqual(before, key())
        self.project["scenes"][0]["composition"] = {"actors": [actor]}
        before = key()
        (self.root / "pack.json").write_text(json.dumps({"rim_color": "#ffaaaa"}))
        self.assertNotEqual(before, key())

    def test_studio_only_accepts_local_tracks(self):
        client = app.test_client()
        with patch("app.OUTPUT_DIR", self.root), patch("app.BGM_DIR", self.root), patch("app.detect_audio_beats") as detector:
            detector.return_value = {"bpm": 120, "beat_times": [0, .5]}
            (self.root / "sample.wav").touch()
            for name in ("../sample.wav", "none", "missing.wav"):
                self.assertEqual(client.post("/api/detect_beats", json={"bgm_id": name}).status_code, 400)
            detector.assert_not_called()
            r = client.post("/api/detect_beats", json={"bgm_id": "sample.wav"})
            self.assertEqual(r.get_json()["beat_times"], [0, .5])
            preview = client.post("/api/preview-audio", json={"project": self.project, "bgm_id": "sample.wav"})
            self.assertEqual(preview.get_json()["audio_url"], "/api/bgm/sample.wav")
