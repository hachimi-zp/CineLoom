"""CineLoom 音频内核：连贯配音、三层强制对齐与情绪音景合成。"""

from .aligner import WordBound, align_lines_to_audio, clean_for_count, strip_markers
from .soundscape import extract_audio_from_video, list_available_bgms, synth_cinematic_soundscape
from .tts import get_audio_duration, synthesize_continuous_voice

__all__ = [
    "WordBound",
    "align_lines_to_audio",
    "clean_for_count",
    "extract_audio_from_video",
    "get_audio_duration",
    "list_available_bgms",
    "strip_markers",
    "synth_cinematic_soundscape",
    "synthesize_continuous_voice",
]
