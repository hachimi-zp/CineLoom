"""测试跨平台 Chromium / Edge 浏览器探测逻辑。"""

from __future__ import annotations

import os
import unittest
from unittest import mock

from src.renderer.browser import find_browser_executable


class TestBrowserDiscovery(unittest.TestCase):
    def test_finds_local_browser(self):
        exe = find_browser_executable()
        self.assertTrue(os.path.exists(exe))

    def test_env_override_nonexistent_raises(self):
        with mock.patch.dict(os.environ, {"CINELOOM_BROWSER": "/nonexistent/fake_chrome_bin"}):
            with self.assertRaises(FileNotFoundError):
                find_browser_executable()


if __name__ == "__main__":
    unittest.main()
