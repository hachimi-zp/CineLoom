"""CineLoom V8.0 节拍卡点引擎（Beat-Sync）+ 书卷电影排版与定制版画插画舞台 单元测试。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from src.audio.beat_sync import detect_audio_beats, resolve_beat_scene_durations, synth_pv_electronic_bgm
from src.engine.stage_builder import build_master_stage_html
from src.engine.timeline import build_voice_and_timeline


class TestV80BeatSyncAndEditorialStage(unittest.TestCase):
    def test_synth_pv_bgm_and_beat_detector(self):
        with tempfile.TemporaryDirectory() as td:
            wav_p = Path(td) / "pv_124.wav"
            info = synth_pv_electronic_bgm(wav_p, bpm=124.0, total_dur=12.0, drop_beat=16)
            self.assertTrue(wav_p.exists())
            self.assertGreater(wav_p.stat().st_size, 100_000)
            self.assertAlmostEqual(info["bpm"], 124.0, places=1)
            self.assertGreaterEqual(len(info["beat_times"]), 20)

            det = detect_audio_beats(wav_p)
            # 124 BPM（容许半频/倍频或 ±6 BPM 误差内准确识别）
            self.assertTrue(
                abs(det["bpm"] - 124.0) <= 6.0 or abs(det["bpm"] - 62.0) <= 4.0,
                f"Unexpected detected BPM: {det['bpm']}",
            )
            self.assertGreater(len(det["beat_times"]), 10)

            durs = resolve_beat_scene_durations([{"beats": 4}, {"beats": 2}, {"duration_sec": 3.0}], info["beat_period"])
            self.assertAlmostEqual(durs[0], 4 * info["beat_period"], places=3)
            self.assertAlmostEqual(durs[1], 2 * info["beat_period"], places=3)
            self.assertAlmostEqual(durs[2], 3.0, places=3)

    def test_beat_sync_timeline_and_editorial_asset_inlining(self):
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            bg_png = td_p / "bg.png"
            quill_png = td_p / "quill.png"
            scholar_png = td_p / "euclid.png"
            for p, col in ((bg_png, (20, 28, 48, 255)), (quill_png, (240, 224, 190, 255)), (scholar_png, (190, 100, 60, 255))):
                Image.new("RGBA", (64, 64), col).save(p)

            project = {
                "title": "V8.0 Beat Sync Test",
                "audio_mode": "beat_sync",
                "bpm": 120.0,
                "hud": {"minimal": True},
                "scenes": [
                    {
                        "scene_id": "hybrid",
                        "chapter": "01",
                        "beats": 4,
                        "composition": {
                            "background_image": {"src": str(bg_png)},
                            "quill_manuscript": {"quill_src": str(quill_png), "lines": ["ζ(s) = Σ 1/nˢ"]},
                            "editorial_quote": {"epigraph": "»test«", "lines": ["【黎曼猜想】"], "attribution": "— 1859"},
                        },
                    },
                    {
                        "scene_id": "hybrid",
                        "chapter": "02",
                        "beats": 2,
                        "composition": {
                            "flash_card": {"hero": "1900", "sub": "第 8 问题"},
                        },
                    },
                    {
                        "scene_id": "hybrid",
                        "chapter": "03",
                        "beats": 4,
                        "composition": {
                            "portrait_parade": {
                                "bottom_bar": "flush",
                                "items": [
                                    {"variant": "euclid", "year": "BC 300", "name": "欧几里得", "src": str(scholar_png)}
                                ],
                            }
                        },
                    },
                ],
            }

            bundle = build_voice_and_timeline(project, td_p / "work")
            self.assertEqual(bundle.provider_used, "beat_sync")
            # 10 beats @ 120 BPM = 5.0 seconds exact
            self.assertAlmostEqual(bundle.total_dur, 5.0, places=3)
            self.assertAlmostEqual(bundle.timed_scenes[0].end_sec, 2.0, places=3)
            self.assertAlmostEqual(bundle.timed_scenes[1].end_sec, 3.0, places=3)

            html = build_master_stage_html(project, bundle.timed_scenes, [], bundle.total_dur)
            for p in (bg_png, quill_png, scholar_png):
                self.assertIn(json.dumps(str(p)), html)
            self.assertIn("renderEditorialQuote", html)
            self.assertIn("renderFlashTitleCard", html)
            self.assertIn("data:image/png;base64,", html)


if __name__ == "__main__":
    unittest.main()
