"""Phase 4 contracts against the actual browser, JS math and OpenGL driver."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

import cineloom
from src.config import BASE_DIR
from src.engine.timeline import build_preview_timeline
from src.renderer import atlas_gpu as gpu
from src.renderer.scene_cache import compute_scene_cache_entries
from tools import render_range


def project():
    return json.loads((BASE_DIR/"presets/reloj_46.json").read_text("utf-8-sig"))


class BackendTests(unittest.TestCase):
    def setUp(self):
        self.p = project()
        self.duration, self.scenes, self.subs = build_preview_timeline(self.p)
        self.atlas = self.scenes[0].composition["atlas_stage"]

    def test_cli_defaults(self):
        for parser, argv in ((cineloom.build_parser(), []),
                             (render_range.build_parser(), ["script.json", "0", "1", "out.mp4"])):
            self.assertEqual(parser.parse_args(argv).backend, "chromium")
            self.assertEqual(parser.parse_args(argv+["--backend", "gpu"]).backend, "gpu")

    def test_default_cache_payload_unchanged(self):
        args = (self.p, self.scenes, self.subs, 2775, 60, 1080, 1920, "9:16")
        dumps = json.dumps
        with patch("src.renderer.scene_cache.json.dumps", wraps=dumps) as capture:
            original = compute_scene_cache_entries(*args)[0]
            signature = capture.call_args.args[0]["global"]
            self.assertNotIn("backend", signature)
            self.assertNotIn("gpu_engine", signature)
            self.assertEqual(original, compute_scene_cache_entries(*args, backend="chromium")[0])
            other = compute_scene_cache_entries(*args, backend="gpu")[0]
            self.assertNotEqual(original.cache_key, other.cache_key)
            self.assertEqual(capture.call_args.args[0]["global"]["backend"], "gpu")

    def test_reject_mixed_stages_and_unknown_nodes(self):
        for kind in ("morph_chart", "voxel_stack", "gpu_prop", "memory_module", "layer_tower"):
            scenes = deepcopy(self.scenes)
            scenes[0].composition["atlas_stage"]["nodes"][0]["kind"] = kind
            ok, reason = gpu.gpu_backend_support(self.p, scenes)
            self.assertFalse(ok)
            self.assertIn(kind, reason)
        for comp in ({"spatial_board": {}}, {"atlas_stage": self.atlas, "chat_stage": {}}):
            self.scenes[0].composition = comp
            self.assertFalse(gpu.gpu_backend_support(self.p, self.scenes)[0])

    def test_reject_unverified_effects(self):
        for attr in ("edges", "timeline_spines", "panels", "take", "dialogue", "flight", "caption"):
            with patch.dict(self.atlas, {attr: [1]}):
                self.assertIn(attr, gpu.gpu_backend_support(self.p, self.scenes)[1])
        for kind in ("through", "match", "wipe", "rack"):
            with patch.dict(self.atlas["track"][1], bridge={"kind": kind}):
                self.assertIn(kind, gpu.gpu_backend_support(self.p, self.scenes)[1])
        self.atlas["nodes"][0]["folio"] = "unknown"
        self.assertIn("folio", gpu.gpu_backend_support(self.p, self.scenes)[1])

    def test_missing_moderngl_renders_range_with_chromium(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(sys.modules, moderngl=None):
            dest = Path(tmp)/"fallback.mp4"
            argv = ["render_range.py", str(BASE_DIR/"presets/reloj_46.json"), "0", ".05",
                    str(dest), "--backend", "gpu"]
            with patch.object(sys, "argv", argv), patch.object(render_range, "render_stage_to_mp4") as render:
                render.side_effect = lambda **kw: kw["out_mp4"].write_bytes(b"chromium")
                with self.assertLogs(level="WARNING") as logs:
                    render_range.main()
                self.assertIn("回退", str(logs.output))
                render.assert_called_once()
            self.assertEqual(dest.read_bytes(), b"chromium")
            manifest = json.loads(dest.with_suffix(".manifest.json").read_text("utf8"))
            self.assertEqual(manifest["render_backend"], "chromium_fallback")
            self.assertIn("moderngl", manifest["gpu_fallback_reason"].lower())

    def test_runtime_fallback_and_subtitles(self):
        with patch.object(gpu, "gpu_backend_support", return_value=(True, "")), \
                patch.object(gpu, "render_atlas_gpu_to_mp4", side_effect=RuntimeError("context lost")) as render:
            for subs, needle in (([], "context lost"), ([object()], "字幕")):
                report = {}
                with self.assertLogs(level="WARNING"):
                    self.assertFalse(gpu.try_gpu(self.p, self.scenes, subs, report))
                self.assertIn(needle, report["gpu_fallback_reason"])
            render.assert_called_once()

    def test_js_projection_and_motion(self):
        alt = deepcopy(self.atlas)
        alt["track"] = [dict(start=0, end=0, focus_node=["question", "reader"])]
        for i, move in enumerate(("glide", "sweep", "dive", "rebound", "orbit")):
            key = dict(move=move, start=i, end=i+1, cam_x=i*220, cam_y=1000-i*22,
                       yaw_deg=i*13, tilt_x_deg=35, zoom=.6+i*.12, lens=1.3+i*.1)
            if move == "orbit":
                key["pivot"] = [33, 99]
            alt["track"].append(key)
        jobs = [[self.atlas, 1080, 1920, [0, .53, .99, 1.5, 2.22, 3.05, 7.1, 12, 20.08, 24.25, 32, 38, 43, 45.8]],
                [alt, 1920, 1080, [i/17 for i in range(86)]]]
        code = """
        const fs=require('fs');global.window={};global.document={getElementById:()=>null};
        require('./web/stage/core.js');require('./web/stage/spatial_atlas.js');
        const A=window.CineSpatialAtlas, jobs=JSON.parse(fs.readFileSync(0,'utf8'));
        console.log(JSON.stringify(jobs.map(([a,w,h,ts])=>ts.map(t=>{
          const cam=A.cameraAt(a,t,w,h), proj=A.makeProjector(cam,w,h);
          return [cam,proj(315,-80,73),proj(-120,8400,0),A.moving(a,t)];
        }))));
        """
        rows = json.loads(subprocess.check_output(["node", "-e", code], cwd=BASE_DIR,
                                                 input=json.dumps(jobs).encode()))
        for (a, w, h, times), actual in zip(jobs, rows):
            for t, (cam, p, q, moving) in zip(times, actual):
                pose = gpu.camera_at(a, t, w, h)
                for name, value in cam.items():
                    self.assertAlmostEqual(pose[name], value, delta=1e-4)
                project_point = gpu.make_projector(pose, w, h)
                np.testing.assert_allclose(project_point(315, -80, 73), p, rtol=0, atol=1e-4)
                np.testing.assert_allclose(project_point(-120, 8400), q, rtol=0, atol=1e-4)
                self.assertEqual(gpu.moving(a, t), moving)

    def test_shutter_times_and_holds(self):
        plan, offsets = gpu._schedule(self.p, self.scenes, [0, 1.5, 3.05], 1080, 1920, 60)
        self.assertEqual(offsets, [0, 1, 5, 9])
        self.assertAlmostEqual(plan[1][1], 1.5-1/240)
        self.assertAlmostEqual(plan[4][1], 1.5+1/240)

    def test_local_ssim(self):
        image = Image.new("RGB", (64, 64), "white")
        self.assertAlmostEqual(gpu.pixel_metrics(image, image)["ssim"], 1)
        other = image.copy()
        other.paste("black", (0, 0, 32, 32))
        metrics = gpu.pixel_metrics(image, other)
        self.assertLess(metrics["ssim"], .8)
        self.assertAlmostEqual(metrics["mae"], 63.75)


class LiveGpuTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            gpu._context().release()
        except Exception as exc:
            raise unittest.SkipTest(f"OpenGL 不可用 {exc}") from exc
        cls.p = project()
        cls.d, cls.scenes, cls.subs = build_preview_timeline(cls.p)

    def test_random_seek(self):
        self.assertTrue(gpu.gpu_backend_support(self.p, self.scenes)[0])
        frames = gpu.render_gpu_frames_at(self.p, self.scenes, self.subs, self.d,
                                          [32.1, 1.5, 3.05, 1.5, 3.05, 32.1], 1080, 1920, 60)
        for i, j in ((0, 5), (1, 3), (2, 4)):
            self.assertEqual(frames[i], frames[j])
            self.assertNotEqual(frames[i], frames[(i+1)%3])

    def test_reloj_parity(self):
        report = gpu.evaluate_gpu_parity(self.p, self.scenes, self.subs, self.d, [0, 3.05, 18.6, 25.1, 36])
        self.assertTrue(report["passed"], report)

    def test_standard_steps_grain_and_hold(self):
        card = dict(id="c", kind="card", items=["First", "Next"], title="Rain", w=740, h=530,
                    steps=[dict(t=.7, index=0), dict(t=1.5, index=1, text="After")])
        p = dict(audio_mode="beat_sync", post_fx=False, shutter_angle=180, shutter_samples=4,
                 scenes=[dict(duration_sec=3, transition="none", composition=dict(atlas_stage=dict(nodes=[card])))])
        d, scenes, subs = build_preview_timeline(p)
        stats = {}
        with gpu._renderer(p, scenes, subs, d, [2.2, 2.3], 540, 960, 60, stats) as frames:
            a, b = frames
        self.assertEqual(a, b)
        self.assertEqual(stats["readbacks"], 1)
        p["post_fx"] = {"grain": .02}
        report = gpu.evaluate_gpu_parity(p, scenes, subs, d, [.25, .93, 2.2], 540, 960, 60)
        self.assertTrue(report["passed"], report)
