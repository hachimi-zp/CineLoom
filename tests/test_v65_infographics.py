"""CineLoom V6.5 高信息密度图解与无口播模式自动化测试套件。"""

from __future__ import annotations

import copy
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import imageio_ffmpeg

from src.audio.soundscape import synth_cinematic_soundscape
from src.config import PRESETS_DIR
from src.engine.stage_builder import build_master_stage_html
from src.engine.timeline import build_preview_timeline, build_voice_and_timeline
from src.engine.validator import validate_project
from src.renderer.video import _build_audio_filter_complex


class TestV65Infographics(unittest.TestCase):
    def test_bridge_thought_experiment_preset_validates_and_resolves_triggers(self):
        proj = json.loads((PRESETS_DIR / "thought_experiment_bridge.json").read_text(encoding="utf-8"))
        rep = validate_project(proj)
        self.assertTrue(rep.ok, f"标杆预设校验失败: {rep.errors}")
        self.assertEqual(rep.warnings, [], f"不应存在告警: {rep.warnings}")

        dur, scenes, subs = build_preview_timeline(proj)
        self.assertGreater(dur, 30.0)
        self.assertLess(dur, 60.0)

        # 第 2 幕 crowd_sim.stages 的 on_keyword="反对" 与 "敌人" 应被回填精确进度 at
        s2_stages = scenes[1].composition["crowd_sim"]["stages"]
        self.assertIn("t", s2_stages[1])
        self.assertGreater(s2_stages[1]["at"], 0.0)
        self.assertGreater(s2_stages[2]["at"], s2_stages[1]["at"])

        # 第 3 幕 stroke_paths[1] 的 on_keyword="高岸" 应被回填 start_at
        s3_paths = scenes[2].composition["stroke_paths"]
        self.assertIn("start_at", s3_paths[1])
        self.assertGreater(s3_paths[1]["start_at"], 0.2)

        # 第 4 幕 overlays[1] 的 on_keyword="出工" 应被回填 start_at
        s4_ovs = scenes[3].composition["overlays"]
        self.assertIn("start_at", s4_ovs[1])
        self.assertGreater(s4_ovs[1]["start_at"], 0.2)

        html_16 = build_master_stage_html(proj, scenes, subs, dur, fps=30, aspect="16:9")
        html_9 = build_master_stage_html(proj, scenes, subs, dur, fps=30, aspect="9:16")
        for h in (html_16, html_9):
            self.assertIn("CineInfographicEngine", h)
            self.assertIn("crowd_sim", h)
            self.assertIn("scroll_card", h)
            self.assertIn("stroke_paths", h)

    def test_no_voice_bgm_only_mode_and_real_ffmpeg_audio_graph(self):
        proj = json.loads((PRESETS_DIR / "thought_experiment_bridge.json").read_text(encoding="utf-8"))
        no_voice = copy.deepcopy(proj)
        no_voice["audio_mode"] = "bgm_only"
        no_voice["hud"] = {"minimal": True}
        no_voice["scenes"] = no_voice["scenes"][:2]
        no_voice["scenes"][0]["lines"] = []
        no_voice["scenes"][0]["duration_sec"] = 3.0
        no_voice["scenes"][1]["lines"] = []
        no_voice["scenes"][1]["duration_sec"] = 3.5

        rep = validate_project(no_voice)
        self.assertTrue(rep.ok, f"无口播模式校验失败: {rep.errors}")
        self.assertAlmostEqual(rep.est_duration_sec, 6.5, places=1)

        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            bundle = build_voice_and_timeline(no_voice, work_dir=td_p)
            self.assertIsNone(bundle.voice_audio)
            self.assertEqual(bundle.provider_used, "bgm_only")
            self.assertAlmostEqual(bundle.total_dur, 6.5, places=2)
            self.assertEqual(len(bundle.timed_scenes), 2)

            # 生成音景并用真实 FFmpeg 验证无口播 48kHz 立体声滤镜链
            sc_wav = synth_cinematic_soundscape(bundle.timed_scenes, total_dur=2.5, out_wav=td_p / "soundscape.wav", sr=22050)
            fc, has_bgm = _build_audio_filter_complex(
                total_dur=2.5,
                soundscape_wav=sc_wav,
                bgm_volume=0.30,
                bgm_start_sec=0.0,
                has_voice=False,
                normalize_loudness=True,
            )
            self.assertTrue(has_bgm)
            out_m4a = td_p / "bgm_only.m4a"
            ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
            cmd = [
                ffmpeg_exe, "-y",
                "-f", "lavfi", "-i", "color=c=black:s=64x64:d=2.5",
                "-i", str(sc_wav),
                "-filter_complex", fc,
                "-map", "[aout]",
                "-c:a", "aac", "-ar", "48000", "-ac", "2", "-t", "2.5",
                str(out_m4a),
            ]
            res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
            self.assertEqual(res.returncode, 0, f"无口播 FFmpeg 混音失败: {res.stderr[-500:]}")
            self.assertTrue(out_m4a.exists() and out_m4a.stat().st_size > 1000)

    def test_validator_catches_bad_infographic_keywords_and_paths(self):
        bad = {
            "title": "校验测试",
            "scenes": [
                {
                    "scene_id": "hybrid",
                    "chapter": "测试幕",
                    "lines": ["这是唯一的台词内容。"],
                    "composition": {
                        "sky": {"preset": "moonlit_night"},
                        "overlays": [{"type": "callout", "on_keyword": "不存在的词", "text": "x"}],
                        "stroke_paths": [{"points": [[100, 100]]}],
                    },
                }
            ],
        }
        rep = validate_project(bad)
        self.assertFalse(rep.ok)
        self.assertTrue(any("stroke_paths" in e for e in rep.errors))
        self.assertTrue(any("不存在的词" in w for w in rep.warnings))


if __name__ == "__main__":
    unittest.main()
