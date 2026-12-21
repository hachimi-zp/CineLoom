"""跨平台 Chromium / Chrome / Edge 探测与高保真静态截屏工具。"""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import List

from PIL import Image


def _candidate_browser_paths() -> List[str]:
    system = platform.system()
    if system == "Darwin":
        return [
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
            str(Path.home() / "Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
            str(Path.home() / "Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
        ]
    if system == "Windows":
        local_app = os.getenv("LOCALAPPDATA", "")
        paths = [
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        ]
        if local_app:
            paths.extend(
                [
                    str(Path(local_app) / r"Microsoft\Edge\Application\msedge.exe"),
                    str(Path(local_app) / r"Google\Chrome\Application\chrome.exe"),
                ]
            )
        return paths
    # Linux / BSD
    return [
        "/usr/bin/google-chrome",
        "/usr/bin/google-chrome-stable",
        "/usr/bin/microsoft-edge",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
        "/snap/bin/chromium",
    ]


def find_browser_executable() -> str:
    """跨平台自动定位本机 Chrome / Edge / Chromium 可执行文件。"""
    env_override = os.getenv("CINELOOM_BROWSER", "").strip()
    if env_override:
        if os.path.exists(env_override):
            return env_override
        found_env = shutil.which(env_override)
        if found_env:
            return found_env
        raise FileNotFoundError(f"环境变量 CINELOOM_BROWSER 指定的浏览器不存在: {env_override}")

    for path in _candidate_browser_paths():
        if os.path.exists(path):
            return path

    for cmd in ("microsoft-edge", "msedge", "google-chrome", "google-chrome-stable", "chrome", "chromium", "chromium-browser"):
        found = shutil.which(cmd)
        if found:
            return found

    raise FileNotFoundError(
        "未找到本机 Chrome / Microsoft Edge / Chromium 浏览器。"
        "请安装任一 Chromium 内核浏览器，或在 .env 中设置 CINELOOM_BROWSER=/path/to/chrome。"
    )


def render_html_to_png(
    html_content: str,
    out_png: Path,
    width: int,
    height: int,
    browser_exe: str | None = None,
) -> Path:
    """用无头 Chromium 渲染单张高清 PNG（支持 3:4 竖版电影封面与 16:9 静帧）。"""
    exe = browser_exe or find_browser_executable()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    tmp_html = out_png.with_suffix(".html")
    tmp_html.write_text(html_content, encoding="utf-8")

    tmp_profile = Path(tempfile.mkdtemp(prefix="cineloom_shot_"))
    cmd = [
        exe,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--no-sandbox",
        "--disable-dev-shm-usage",
        "--force-device-scale-factor=1",
        f"--user-data-dir={tmp_profile}",
        f"--window-size={width},{height}",
        f"--screenshot={str(out_png.resolve())}",
        tmp_html.resolve().as_uri(),
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    finally:
        shutil.rmtree(tmp_profile, ignore_errors=True)
    if not out_png.exists() or out_png.stat().st_size == 0:
        raise RuntimeError(f"浏览器截图渲染失败: {result.stderr or result.stdout}")

    with Image.open(out_png) as img:
        img = img.convert("RGB")
        if img.size != (width, height):
            img = img.crop((0, 0, min(width, img.width), min(height, img.height)))
            if img.size != (width, height):
                img = img.resize((width, height), Image.Resampling.LANCZOS)
            img.save(out_png, "PNG", optimize=True)

    try:
        tmp_html.unlink()
    except OSError:
        pass
    return out_png


def open_path_in_file_manager(target: Path) -> bool:
    """跨平台打开本地目录（Windows Explorer / macOS Finder / Linux xdg-open）。"""
    if not target.exists():
        return False
    system = platform.system()
    try:
        if system == "Windows":
            subprocess.Popen(["explorer", str(target)])
        elif system == "Darwin":
            subprocess.Popen(["open", str(target)])
        else:
            subprocess.Popen(["xdg-open", str(target)])
        return True
    except OSError:
        return False
