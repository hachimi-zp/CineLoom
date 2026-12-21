"""CineLoom 核心舞台组装、AI 导演生成与多画幅生产流水线。"""

from .cover_builder import build_vertical_cover_html
from .generator import (
    build_director_prompt,
    extract_json_object,
    generate_project_with_llm,
    sanitize_and_save_generated_svgs,
    sanitize_svg,
)
from .pipeline import run_cineloom_pipeline, run_v4_living_pipeline
from .stage_builder import build_master_stage_html, list_available_silhouettes
from .timeline import ResolvedCue, TimedScene, TimedSubtitle, build_preview_timeline, build_voice_and_timeline

__all__ = [
    "ResolvedCue",
    "TimedScene",
    "TimedSubtitle",
    "build_director_prompt",
    "build_master_stage_html",
    "build_preview_timeline",
    "build_vertical_cover_html",
    "build_voice_and_timeline",
    "extract_json_object",
    "generate_project_with_llm",
    "list_available_silhouettes",
    "run_cineloom_pipeline",
    "run_v4_living_pipeline",
    "sanitize_and_save_generated_svgs",
    "sanitize_svg",
]
