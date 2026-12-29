"""跨平台 Chromium / Chrome / Edge 探测与高保真静态截屏工具。"""

from __future__ import annotations

import os
import platform
from functools import lru_cache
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

    return _working_browser()


@lru_cache(maxsize=1)
def _working_browser() -> str:
    candidates = [p for p in _candidate_browser_paths() if os.path.isfile(p)]
    for cmd in ("microsoft-edge", "msedge", "google-chrome", "google-chrome-stable", "chrome", "chromium", "chromium-browser"):
        found = shutil.which(cmd)
        if found:
            candidates.append(found)

    failures = []
    for path in dict.fromkeys(candidates):
        try:
            with tempfile.TemporaryDirectory(prefix="cineloom_probe_") as folder:
                png = Path(folder) / "probe.png"
                render_html_to_png("<body style='background:#173245'></body>", png, 320, 240,
                                   browser_exe=path, timeout=8)
                with Image.open(png) as im:
                    im.verify()
            return path
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
            failures.append(f"{path}: {str(exc)[:200]}")
    if failures:
        raise RuntimeError("没有通过截图自检的浏览器\n" + "\n".join(failures))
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
    *, timeout: float = 60,
) -> Path:
    """用无头 Chromium 渲染单张高清 PNG（支持 3:4 竖版电影封面与 16:9 静帧）。"""
    if browser_exe is None:
        exe = find_browser_executable()
        try:
            return render_html_to_png(html_content, out_png, width, height, browser_exe=exe, timeout=timeout)
        except (RuntimeError, OSError, subprocess.TimeoutExpired):
            if os.getenv("CINELOOM_BROWSER", "").strip():
                raise
            for candidate in _candidate_browser_paths():
                if candidate == exe or not os.path.isfile(candidate):
                    continue
                try:
                    return render_html_to_png(html_content, out_png, width, height, browser_exe=candidate, timeout=timeout)
                except (RuntimeError, OSError, subprocess.TimeoutExpired):
                    continue
            raise
    exe = browser_exe
    out_png.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".html", dir=out_png.parent,
                                     encoding="utf-8", delete=False) as page:
        tmp_html = Path(page.name)
        page.write(html_content)
    shot = tmp_html.with_suffix(".png")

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
        f"--screenshot={str(shot.resolve())}",
        tmp_html.resolve().as_uri(),
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, errors='replace', timeout=timeout)
        if not shot.exists() or not shot.stat().st_size:
            raise RuntimeError(f"浏览器截图渲染失败: {result.stderr or result.stdout}")
        with Image.open(shot) as original:
            original.load()
            if original.size != (width, height):
                img = original.convert("RGB")
                img = img.crop((0, 0, min(width, img.width), min(height, img.height)))
                img = img.resize((width, height), Image.Resampling.LANCZOS)
                img.save(shot, "PNG", optimize=True)
        shot.replace(out_png)
    finally:
        shutil.rmtree(tmp_profile, ignore_errors=True)
        tmp_html.unlink(missing_ok=True)
        shot.unlink(missing_ok=True)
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
