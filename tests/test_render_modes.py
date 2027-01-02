import os
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from src.renderer import performance, video


class RenderModes(unittest.TestCase):
    @patch.object(performance, "gpu_pressure", return_value=90)
    def test_pressure_respects_manual_workers_except_background(self, load):
        self.assertEqual(performance.worker_budget("fast", 0, 4, {}), 1)
        self.assertEqual(performance.worker_budget("balanced", 4, 4, {}), 4)
        self.assertEqual(performance.worker_budget("background", 4, 4, {}), 1)
        load.return_value = None
        self.assertEqual(performance.worker_budget("balanced", 0, 4, {}), 2)
        self.assertEqual(performance.worker_budget("fast", 0, 4, {}), 4)
        with self.assertRaises(ValueError):
            performance.worker_budget("invalid", 1, 1, {})

    def test_windows_flags(self):
        profile = Path("test")
        with patch.object(video.os, "name", "nt"):
            cmd = video._build_browser_launch_cmd("chrome", 1, profile, 1, 1, "file:///x", True)
        self.assertIn("--use-angle=d3d11", cmd)
        self.assertNotIn("--use-angle=swiftshader", cmd)

    def test_budget_scope_and_fallback(self):
        details = {}
        def render(**opts):
            self.assertTrue(performance.background())
            self.assertEqual(opts["workers"], 1)
            if opts["encoder"] == "h264_amf":
                raise video._HardwareEncodeError("busy")
        with patch.object(video, "_render_parallel_sync", side_effect=render), self.assertLogs(level="WARNING"):
            video.render_stage_to_mp4("", 3, None, None, Path("out.mp4"), workers=4,
                                       video_encoder="h264_amf", render_mode="background", diagnostics=details)
        self.assertEqual(details["encoder"], "libx264")
        self.assertEqual(details["encoder_fallback"], "busy")
        self.assertIsNone(performance.active_job.get())

    @patch.object(performance.psutil, "Process")
    def test_affinity_stays_inside_inherited_set(self, process):
        child = process.return_value
        child.cpu_affinity.return_value = [4, 5, 6, 7]
        child.name.return_value = "chrome.exe"
        with patch.object(os, "cpu_count", return_value=16):
            performance.lower_priority(Mock(pid=123))
        child.cpu_affinity.assert_called_with([4, 5, 6, 7])
        process.assert_called_once_with(123)
