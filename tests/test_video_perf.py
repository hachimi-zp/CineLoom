import asyncio
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from src.engine.timeline import _build_duration_only_scenes
from src.renderer import video
from src.renderer.scene_cache import SceneCacheEntry, compute_scene_cache_entries


class VideoPerfTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.entries = [
            SceneCacheEntry(i, "", 0, n, str(i), self.root / f"{i}.mp4")
            for i, n in enumerate([2, 9, 5, 3, 7])
        ]

    @patch.dict(os.environ, CINELOOM_CANVAS_JPEG="1")
    def test_direct_capture_preserves_frame_clock_and_quality(self):
        cdp = AsyncMock(return_value={"result": {"value": "jpeg"}})
        self.assertEqual(asyncio.run(video._capture_frame(cdp, 7, 60, 94)), "jpeg")
        cdp.assert_awaited_once()
        method, params = cdp.await_args.args
        self.assertEqual(method, "Runtime.evaluate")
        self.assertTrue(params["returnByValue"])
        self.assertIn("__atlasJPEG(7/60,7,94)", params["expression"])

    def test_capture_dom_and_disabled_path_use_one_screenshot(self):
        for switch in ("0", "1"):
            with patch.dict(os.environ, CINELOOM_CANVAS_JPEG=switch):
                cdp = AsyncMock(side_effect=[{"result": {"value": None}}, {"data": "shot"}])
                self.assertEqual(asyncio.run(video._capture_frame(cdp, 8, 30, 90)), "shot")
                render, shot = cdp.await_args_list
                self.assertEqual("__atlasJPEG" in render.args[1]["expression"], switch == "1")
                self.assertEqual(shot.args[0], "Page.captureScreenshot")
                self.assertEqual(shot.args[1]["quality"], 90)

    def test_empty_capture_fails(self):
        with self.assertRaisesRegex(RuntimeError, "Empty CDP"):
            asyncio.run(video._capture_frame(AsyncMock(return_value={}), 0, 24, 80))

    def test_partition(self):
        batches = video.partition_scene_entries(self.entries, 2)
        self.assertEqual([[e.frame_count for e in b] for b in batches], [[9, 3, 2], [7, 5]])
        self.assertEqual(len(video.partition_scene_entries(self.entries, 9)), 5)
        self.assertEqual(video.partition_scene_entries([], 2), [])

    @patch.object(video, "find_browser_executable", return_value="chrome")
    @patch.object(video, "_concat_and_mix_chunks")
    @patch.object(video, "_render_scene_batch_in_browser")
    def test_cached_workers(self, batch, concat, browser):
        video._render_scene_cached_sync(
            "", self.entries, set(), 1, 26, 2, None, None, self.root / "video.mp4",
            26, 0, 0, 1080, 1920, 90, (), True, True, None, {},
        )
        self.assertEqual(batch.call_count, 2)
        self.assertCountEqual([e for c in batch.call_args_list for e in c.args[2]], self.entries)
        self.assertEqual(concat.call_args.kwargs["chunk_paths"], [e.cache_path for e in self.entries])

    @patch.object(video.subprocess, "run")
    def test_encoder_probe_cache(self, run):
        video._probe_encoder.cache_clear()
        self.addCleanup(video._probe_encoder.cache_clear)
        with patch.dict(os.environ, CINELOOM_HWENC="0"):
            self.assertEqual(video.detect_video_encoder("ffmpeg")[0], "libx264")
            run.assert_not_called()
        run.side_effect = [
            subprocess.CompletedProcess([], 0, b" V..... h264_amf "),
            subprocess.CompletedProcess([], 1, b""),
        ]
        with patch.dict(os.environ, CINELOOM_HWENC="auto"):
            for _ in range(2):
                self.assertEqual(video.detect_video_encoder("ffmpeg")[0], "libx264")
        self.assertEqual(run.call_count, 2)

    def test_gpu_flags(self):
        for use_gpu in (False, True):
            cmd = video._build_browser_launch_cmd("chrome", 1, self.root, 1080, 1920, "file:///stage", use_gpu)
            self.assertEqual("--disable-gpu" in cmd, not use_gpu)

    def test_encoder_in_cache_key(self):
        _, scenes = _build_duration_only_scenes([{"beats": 2}], 120)

        def key(name):
            return compute_scene_cache_entries(
                {}, scenes, [], 30, 30, 1080, 1920, "9:16", cache_root=self.root, video_encoder=name,
            )[0].cache_key

        self.assertNotEqual(key("libx264"), key("h264_amf"))
        self.assertEqual(key(""), key("libx264"))
        with patch.dict(os.environ, CINELOOM_CANVAS_JPEG="0"):
            screenshot_key = key("")
        with patch.dict(os.environ, CINELOOM_CANVAS_JPEG="1"):
            self.assertNotEqual(screenshot_key, key(""))

    @patch.dict(os.environ, CINELOOM_GPU="auto")
    @patch.object(video, "_GPU_FALLBACK_DISABLED", False)
    @patch.object(video, "_browser_session", side_effect=[RuntimeError("CDP"), None])
    def test_gpu_retry(self, session):
        with self.assertLogs(level="WARNING"):
            asyncio.run(video._render_scene_batch_in_browser(
                0, "", self.entries, 30, 1080, 1920, 90, "ffmpeg", "chrome", None, "libx264",
            ))
        self.assertEqual([call.args[5] for call in session.call_args_list], [True, False])
        self.assertTrue(video._GPU_FALLBACK_DISABLED)

    @patch.dict(os.environ, CINELOOM_GPU="auto")
    @patch.object(video, "_GPU_FALLBACK_DISABLED", False)
    def test_gpu_retry_resumes_at_failed_scene(self):
        attempts, progress = [], []

        async def session(worker, html, width, height, browser, gpu, render):
            await render(gpu)

        async def encode(gpu, entry, fps, quality, ffmpeg, encoder, tick):
            attempts.append((gpu, entry.scene_index))
            tick(1)
            if gpu and entry.scene_index == 1:
                raise RuntimeError("CDP capture failed")
            tick(entry.frame_count - 1)

        with patch.object(video, "_browser_session", session), patch.object(video, "_encode_scene", encode):
            with self.assertLogs(level="WARNING"):
                asyncio.run(video._render_scene_batch_in_browser(
                    0, "", self.entries[:2], 30, 1080, 1920, 90, "ffmpeg", "chrome", progress.append, "libx264",
                ))
        self.assertEqual(attempts, [(True, 0), (True, 1), (False, 1)])
        self.assertEqual(sum(progress), 11)

    @patch.object(video, "_render_parallel_sync")
    @patch.object(video, "_render_scene_cached_sync", side_effect=video._HardwareEncodeError())
    def test_hardware_failure_rebuilds_without_cached_chunks(self, cached, parallel):
        with self.assertLogs(level="WARNING"):
            video.render_stage_to_mp4("", 1, None, None, self.root / "out.mp4", scene_cache_entries=self.entries)
        self.assertEqual(parallel.call_args.kwargs["encoder"], "libx264")
        self.assertNotIn("scene_entries", parallel.call_args.kwargs)
