"""向下兼容层：转发至重构后的模块化引擎 src.engine / src.audio。"""

from .audio.soundscape import synth_cinematic_soundscape as synth_v4_cinematic_soundscape
from .engine.cover_builder import build_vertical_cover_html as build_v4_vertical_cover_html
from .engine.pipeline import run_cineloom_pipeline, run_v4_living_pipeline
from .engine.stage_builder import build_master_stage_html as build_v4_master_stage_html
from .engine.timeline import TimedScene, TimedSubtitle, build_voice_and_timeline

__all__ = [
    "TimedScene",
    "TimedSubtitle",
    "build_v4_master_stage_html",
    "build_v4_vertical_cover_html",
    "build_voice_and_timeline",
    "run_cineloom_pipeline",
    "run_v4_living_pipeline",
    "synth_v4_cinematic_soundscape",
]
