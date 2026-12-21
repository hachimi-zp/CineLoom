"""测试三层强制对齐引擎：DP 原文对齐 + 纯 NumPy VAD 静音气口吸附。"""

from __future__ import annotations

import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np

from src.audio.aligner import (
    WordBound,
    align_lines_to_audio,
    align_lines_with_numpy_vad,
    align_script_lines_with_word_timestamps,
    detect_speech_pauses,
)


def _make_speech_wave_with_pauses(segments: list[tuple[float, float]], total_dur: float, sr: int = 16000) -> np.ndarray:
    """合成带指定发声区间的模拟语音波形（含轻微底噪），用于精准测试 VAD 气口检测。"""
    n = int(total_dur * sr)
    rng = np.random.default_rng(42)
    sig = rng.normal(0.0, 0.002, n).astype(np.float32)
    t = np.arange(n, dtype=np.float32) / sr
    for s, e in segments:
        i0, i1 = int(s * sr), min(n, int(e * sr))
        env = np.maximum(0.0, np.sin(np.pi * np.linspace(0, 1, max(1, i1 - i0), dtype=np.float32))) ** 0.3
        tone = 0.25 * np.sin(2 * np.pi * 240 * t[i0:i1]) + 0.12 * np.sin(2 * np.pi * 620 * t[i0:i1])
        sig[i0:i1] += (tone * env).astype(np.float32)
    return sig


def _write_mono_wav(path: Path, samples: np.ndarray, sr: int = 16000) -> None:
    pcm = (np.clip(samples, -1.0, 1.0) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


class TestForcedAligner(unittest.TestCase):
    def test_dp_word_alignment_handles_homophones_and_keeps_markers(self):
        flat_lines = [
            (0, "一〇八二年春，他在沙湖道中撞上【倾盆骤雨】。"),
            (1, "唯有苏轼拄着竹杖【慢慢走着】，唱起定风波。"),
            (2, "回首向来萧瑟处，归去，【也无风雨也无晴】。"),
        ]
        # 故意混入 ASR 常见同音错字（沙湖->沙胡，骤雨->走雨，萧瑟->消色）验证鲁棒性
        asr_words = [
            WordBound(0.20, 1.20, "一零八二年春"),
            WordBound(1.25, 2.40, "他在沙胡道中"),
            WordBound(2.42, 3.60, "撞上倾盆走雨"),
            WordBound(4.10, 5.20, "唯有苏轼拄着"),
            WordBound(5.25, 6.40, "竹杖慢慢走着"),
            WordBound(6.50, 7.60, "唱起定风波"),
            WordBound(8.20, 9.60, "回首向来消色处"),
            WordBound(9.70, 10.40, "归去"),
            WordBound(10.50, 12.10, "也无风雨也无晴"),
        ]
        spans = align_script_lines_with_word_timestamps(flat_lines, asr_words, audio_dur=12.4)
        self.assertIsNotNone(spans)
        assert spans is not None
        self.assertEqual(len(spans), 3)
        # 100% 保留原始【关键词】与标点
        self.assertEqual(spans[0].raw_text, flat_lines[0][1])
        self.assertEqual(spans[2].raw_text, flat_lines[2][1])
        # 时间严格贴合 ASR 真实语音边界（第一句约 0.2~3.6s，第二句约 4.1~7.6s，第三句约 8.2~12.4s）
        self.assertLess(abs(spans[0].start_sec - 0.20), 0.25)
        self.assertLess(abs(spans[1].start_sec - 4.10), 0.35)
        self.assertLess(abs(spans[2].start_sec - 8.20), 0.35)
        self.assertGreaterEqual(spans[2].end_sec, 12.35)

    def test_numpy_vad_detects_pauses_and_snaps_boundaries(self):
        # 构造带 0.6s 前导静音 + 3 段真实发声（停顿中心在 3.55s 和 7.55s）
        sr = 16000
        samples = _make_speech_wave_with_pauses(
            segments=[(0.6, 3.2), (3.9, 7.2), (7.9, 11.2)],
            total_dur=12.0,
            sr=sr,
        )
        sp_start, sp_end, pauses = detect_speech_pauses(samples, sample_rate=sr)
        self.assertLess(abs(sp_start - 0.6), 0.15)
        self.assertLess(abs(sp_end - 11.2), 0.15)
        self.assertEqual(len(pauses), 2)

        flat_lines = [
            (0, "第一幕台词长度适中。"),
            (1, "第二幕台词长度同样适中。"),
            (2, "第三幕台词收束全文。"),
        ]
        spans, snapped = align_lines_with_numpy_vad(flat_lines, samples, audio_dur=12.0, sample_rate=sr)
        self.assertEqual(len(spans), 3)
        self.assertEqual(snapped, 2)
        # 边界应精准吸附在两个静音停顿中心（3.55s 与 7.55s 附近）
        self.assertLess(abs(spans[0].end_sec - 3.55), 0.15)
        self.assertLess(abs(spans[1].end_sec - 7.55), 0.15)

    def test_align_lines_to_audio_vad_end_to_end(self):
        sr = 16000
        samples = _make_speech_wave_with_pauses([(0.4, 2.6), (3.2, 5.8)], total_dur=6.2, sr=sr)
        with tempfile.TemporaryDirectory() as td:
            wav = Path(td) / "sample.wav"
            _write_mono_wav(wav, samples, sr=sr)
            flat = [(0, "第一句开钩。"), (1, "第二句落点。")]
            out = align_lines_to_audio(flat, wav, audio_dur=6.2, align_mode="vad")
            self.assertEqual(out.method_used, "numpy_vad")
            self.assertEqual(len(out.spans), 2)
            self.assertLess(abs(out.spans[0].end_sec - 2.9), 0.2)


if __name__ == "__main__":
    unittest.main()
