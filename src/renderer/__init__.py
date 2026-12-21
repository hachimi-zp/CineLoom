"""CineLoom 渲染内核：跨平台浏览器、极速关键帧自检快拍与并行 CDP 压制管道。"""

from .browser import find_browser_executable, open_path_in_file_manager, render_html_to_png
from .snapshot import render_project_snapshots
from .video import render_stage_to_mp4, resolve_worker_count

__all__ = [
    "find_browser_executable",
    "open_path_in_file_manager",
    "render_html_to_png",
    "render_project_snapshots",
    "render_stage_to_mp4",
    "resolve_worker_count",
]
