import asyncio
import io
import json
import os
import tempfile
import unittest
import wave
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import numpy as np

import app
import cineloom
from src.audio.beat_sync import detect_audio_beats
from src.engine.exporter import export_publish_pack
from src.engine.timeline import build_preview_timeline
from src.engine.validator import DEDICATED_STAGES, validate_project
from src.renderer import snapshot, video
from src.renderer.scene_cache import compute_scene_cache_entries


class Studio95Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.stage = {"layout": "polygraph_hook", "headline": "模型为何编造出处？"}
        self.project = {"audio_mode": "beat_sync", "bpm": 120, "cover": {"title": "模型幻觉"},
                        "scenes": [{"beats": 14, "composition": {"hallucination_stage": self.stage}}]}

    @patch.dict(os.environ, CINELOOM_GPU="1")
    def test_no_gpu_overrides_env(self):
        self.assertEqual(video._resolve_gpu_preference(), "on")
        with patch("cineloom._handle_list_assets") as listing:
            listing.side_effect = lambda _: self.assertEqual(video._resolve_gpu_preference(), "off")
            cineloom.main(["--no-gpu", "--list-assets"])
            listing.assert_called_once()
        self.assertEqual(video._resolve_gpu_preference(), "on")

    @patch.dict(os.environ, CINELOOM_GPU="auto")
    @patch.object(video, "_GPU_FALLBACK_DISABLED", False)
    def test_windows_parallel_retry_local_and_sticky(self):
        attempts = []

        async def session(worker, html, width, height, browser, gpu, render):
            attempts.append((worker, gpu))
            if worker == 1 and gpu:
                raise RuntimeError("CDP Runtime.evaluate Execution context was destroyed")

        with patch.object(video.os, "name", "nt"), patch.object(video, "_browser_session", session):
            with self.assertLogs(level="WARNING"):
                for i in range(3):
                    asyncio.run(video._render_scene_batch_in_browser(
                        i, "", [], 30, 320, 180, 90, "", "", None, "libx264", workers=2))
            self.assertEqual(attempts, [(0, "swiftshader"), (1, "swiftshader"), (1, False), (2, False)])
            self.assertIn("--use-angle=swiftshader", video._build_browser_launch_cmd(
                "chrome", 1, self.root, 320, 180, "file:///stage", attempts[0][1]))

    def test_rms_drop_and_cli(self):
        f = self.root / "step.wav"
        sr = 22050
        t = np.arange(sr * 50) / sr
        samples = (.1 + .55 * (t >= 12)) * (.4 + .6 * (t % .5 < .075)) * np.sin(t * 440 * np.pi)
        with wave.open(str(f), "wb") as stream:
            stream.setparams((1, 2, sr, 0, "NONE", ""))
            stream.writeframes((samples * 32767).astype("<i2").tobytes())
        args = ["--detect-beats", str(f), "--target-dur", "15"]
        with redirect_stdout(io.StringIO()) as out:
            cineloom.main(args + ["--json"])
        info = json.loads(out.getvalue())
        picks = info["recommended_windows"]
        self.assertEqual(len(picks), 3)
        self.assertAlmostEqual(picks[0]["drop_time"], 12, delta=.1)
        self.assertGreater(picks[0]["drop_jump"], .1)
        for w in picks:
            self.assertIn(w["bgm_start"], info["bar_times"])
            i = info["beat_times"].index(w["bgm_start"])
            self.assertEqual(w["drop_time"], info["beat_times"][i + 8])
            self.assertEqual(w["end_time"], info["beat_times"][i + w["suggested_beats"]])
            self.assertAlmostEqual(w["end_time"] - w["bgm_start"], 15, delta=.3)
            self.assertGreater(w["avg_energy"], 0)
        with patch("cineloom.detect_audio_beats", return_value=info), redirect_stdout(io.StringIO()) as text:
            cineloom.main(args)
        self.assertIn("bgm_start=", text.getvalue())
        self.assertIn("30 拍", text.getvalue())

    def test_short_audio_and_invalid_duration(self):
        with patch("src.audio.beat_sync._decode_audio_mono", return_value=np.zeros(200)):
            self.assertEqual(detect_audio_beats(Path(__file__))["recommended_windows"], [])
        with self.assertRaises(ValueError):
            detect_audio_beats(Path(__file__), 0)

    def test_rhythm_exceptions_and_boundary(self):
        def stalls():
            return any("6.5s" in w for w in validate_project(self.project).warnings)
        self.assertTrue(stalls())
        self.project["scenes"][0]["beats"] = 13
        self.assertFalse(stalls())
        self.project["beat_times"] = [i * .55 for i in range(15)]
        self.assertTrue(stalls())
        for layout in ("quiet_question", "lab_outro", "outro"):
            self.stage["layout"] = layout
            self.assertFalse(stalls())

    def test_visible_text_paths(self):
        self.project["cover"] = dict.fromkeys(["title", "subtitle", "badge", "eyebrow"], "建议收藏")
        self.project["scenes"][0]["composition"] = {
            key: {"layout": "hook", "rows": [{"desc": "建议【收藏】", "src": "打工人.png"}]}
            for key in DEDICATED_STAGES}
        warnings = "\n".join(validate_project(self.project).warnings)
        for key in DEDICATED_STAGES:
            self.assertIn(key + ".rows[0].desc", warnings)
        for field in self.project["cover"]:
            self.assertIn("cover." + field, warnings)
        self.assertNotIn("打工人", warnings)

    def test_visual_publish_pack(self):
        self.stage.update(caption="颠覆认知：核对来源", rules=["先查原文"], best_for="论文检索",
                          quote="流畅不等于真实", lines=["保留疑问"], shields=[
                              {"title": "交叉复核", "desc": "核实页码", "src": "ignore.png"}])
        self.project["cover"]["subtitle"] = "建议收藏，识别幻觉"
        duration, scenes, subs = build_preview_timeline(self.project)
        export_publish_pack(self.project, scenes, subs, duration, self.root, "demo")
        for ext in ("md", "json"):
            data = (self.root / ("publish_copy." + ext)).read_text(encoding="utf8")
            for value in ("抖音", "微信视频号", "小红书", "B站", "核实页码", "先查原文", "论文检索",
                          "流畅不等于真实", "保留疑问", "识别幻觉", "核对来源", self.stage["headline"]):
                self.assertIn(value, data)
            for value in ("建议收藏", "颠覆认知", "ignore.png", "历史人物", "金句摘录："):
                self.assertNotIn(value, data)

    def test_split_poster_question(self):
        self.project.update(title="它真的“懂”吗？", cover={"title": "它真的", "subtitle": "【懂】吗？"})
        duration, scenes, subs = build_preview_timeline(self.project)
        pack = export_publish_pack(self.project, scenes, subs, duration, self.root, "question")
        self.assertEqual(pack["publish_copy"]["platforms"]["xiaohongshu"]["title"], self.project["title"])

    def test_png_pack_inventory(self):
        pack = self.root / "jp_daily"
        pack.mkdir()
        (pack / "smile.png").touch()
        with patch("src.engine.vtracer_rig.CHARACTER_PACKS_DIR", self.root):
            for args in ([], ["--json"]):
                with redirect_stdout(io.StringIO()) as text:
                    cineloom.main(["--list-assets", *args])
                self.assertIn("character_packs/jp_daily/smile.png", text.getvalue())

    def test_analyze_api_and_studio(self):
        client = app.app.test_client()
        with patch("app.BGM_DIR", self.root), patch("app.detect_audio_beats") as detect:
            path = self.root / "test.wav"
            path.touch()
            detect.return_value = {"bpm": 120, "recommended_windows": [{"bgm_start": 8}]}
            for body in ({"bgm_id": "../test.wav"}, {"bgm_id": path.name, "target_dur": -2}):
                self.assertEqual(client.post("/api/analyze_bgm", json=body).status_code, 400)
            detect.assert_not_called()
            for extra in ({}, {"target_dur": 18}):
                res = client.post("/api/analyze_bgm", json={"bgm_id": path.name, **extra})
                self.assertEqual(res.get_json(), detect.return_value)
                detect.assert_called_with(path, target_duration_sec=extra.get("target_dur", 35))
        with client.get("/") as page:
            html = page.get_data(as_text=True)
        for field in ("projVignette", "vignette:", "symbol_stream", "focus_card", "'tone'", "'warm'",
                      "'cool'", "'cute'", "'default'", "/api/analyze_bgm", "pick.bgm_start", "data.bpm"):
            self.assertIn(field, html)

    def test_snapshot_filter_preserves_clock_and_skips_cover(self):
        self.project["scenes"] *= 5
        with patch.object(snapshot, "_capture_shots_async") as shots, patch.object(snapshot, "render_html_to_png") as cover:
            result = snapshot.render_project_snapshots(self.project, "both", self.root, scene="3,5")
            self.assertEqual(shots.await_count, 2)
            cover.assert_not_called()
            for rows in result["frames"].values():
                self.assertEqual([r["scene_index"] for r in rows], [2, 4])
                self.assertGreater(rows[0]["time_sec"], 14)
            with self.assertRaises(ValueError):
                snapshot.render_project_snapshots(self.project, out_dir=self.root, scene="1,6")

    def test_cache_invalidation(self):
        def key():
            _, scenes, subs = build_preview_timeline(self.project)
            return compute_scene_cache_entries(self.project, scenes, subs, 210, 30, 1920, 1080,
                                               "16:9", cache_root=self.root)[0].cache_key
        keys = [key()]
        self.project["post_fx"] = {"vignette": False}
        keys.append(key())
        self.stage["style"] = "cute"
        keys.append(key())
        self.stage["layout"] = "memory_blur"
        keys.append(key())
        self.assertEqual(len(set(keys)), 4)
