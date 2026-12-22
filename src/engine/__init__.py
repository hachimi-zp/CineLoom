"""CineLoom 核心舞台组装、剧本校验、发布包导出、SVG 体检/骨骼、一键剪影化与批量队列引擎。"""

from .batch import apply_series_kit, load_batch_script_paths, run_batch_queue
from .cover_builder import build_vertical_cover_html
from .exporter import build_publish_copy, export_publish_pack, export_srt_subtitles
from .generator import (
    build_director_prompt,
    extract_json_object,
    generate_project_with_llm,
    sanitize_and_save_generated_svgs,
    sanitize_svg,
)
from .image_cutout import convert_image_to_asset
from .pipeline import run_cineloom_pipeline, run_v4_living_pipeline
from .stage_builder import build_master_stage_html, list_available_silhouettes
from .svg_audit import SvgAuditResult, audit_silhouettes_dir, audit_svg_file, audit_svg_text, normalize_svg_text
from .svg_rig import detect_svg_rig_parts, extract_svg_rig_spec
from .timeline import ResolvedCue, TimedScene, TimedSubtitle, build_preview_timeline, build_voice_and_timeline
from .validator import ValidationReport, validate_project

__all__ = [
    "ResolvedCue",
    "SvgAuditResult",
    "TimedScene",
    "TimedSubtitle",
    "ValidationReport",
    "apply_series_kit",
    "audit_silhouettes_dir",
    "audit_svg_file",
    "audit_svg_text",
    "build_director_prompt",
    "build_master_stage_html",
    "build_preview_timeline",
    "build_publish_copy",
    "build_vertical_cover_html",
    "build_voice_and_timeline",
    "convert_image_to_asset",
    "detect_svg_rig_parts",
    "export_publish_pack",
    "export_srt_subtitles",
    "extract_json_object",
    "extract_svg_rig_spec",
    "generate_project_with_llm",
    "list_available_silhouettes",
    "load_batch_script_paths",
    "normalize_svg_text",
    "run_batch_queue",
    "run_cineloom_pipeline",
    "run_v4_living_pipeline",
    "sanitize_and_save_generated_svgs",
    "sanitize_svg",
    "validate_project",
]
