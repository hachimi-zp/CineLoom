"""CineLoom V5.0 新特性单元测试：关键词踩点、9:16 竖屏舞台、SVG 净化、金句混响、并行度与 AI 导演接口。"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from app import app as flask_app
from src.config import PRESETS_DIR, SILHOUETTES_DIR
from src.engine.generator import build_director_prompt, sanitize_and_save_generated_svgs, sanitize_svg
from src.engine.stage_builder import build_master_stage_html
from src.engine.timeline import _assemble_scenes_and_subtitles, _collect_flat_lines, build_preview_timeline
from src.audio.aligner import align_lines_proportional
from src.renderer.video import _build_voice_filter_chain, resolve_worker_count


class TestV5Features(unittest.TestCase):
    def test_keyword_cues_and_quote_ranges_resolve_accurately(self):
        preset = json.loads((PRESETS_DIR / "sushi_dingfengbo_hybrid.json").read_text(encoding="utf-8"))
        flat, meta = _collect_flat_lines(preset["scenes"])
        spans = align_lines_proportional(flat, audio_dur=44.0)
        scenes, subs, quote_ranges = _assemble_scenes_and_subtitles(preset["scenes"], spans, meta, total_dur=45.2)

        # 第 2 幕 milestone on_keyword="黄州" 应精确落入第 2 幕内部且晚于起点
        s2 = scenes[1]
        ms = s2.params["milestones"]
        self.assertEqual(len(ms), 2)
        self.assertGreater(ms[1]["t"], s2.start_sec + 1.0)
        self.assertLess(ms[1]["t"], s2.end_sec)

        # 第 4 幕沙湖骤雨解析出 3 个关键词 cue（lightning_flash / rain_surge / camera_shake）
        s4 = scenes[3]
        actions = {c.action for c in s4.resolved_cues}
        self.assertEqual(actions, {"lightning_flash", "rain_surge", "camera_shake"})
        for c in s4.resolved_cues:
            self.assertGreaterEqual(c.t, s4.start_sec)
            self.assertLessEqual(c.t, s4.end_sec)

        # 第 5 幕 is_quote_climax=True 应产生合并后的金句混响区间
        self.assertEqual(len(quote_ranges), 1)
        q_start, q_end = quote_ranges[0]
        self.assertGreaterEqual(q_start, scenes[4].start_sec - 0.1)
        self.assertLessEqual(q_end, scenes[4].end_sec + 0.1)

    def test_vertical_9x16_stage_and_drag_api(self):
        preset = json.loads((PRESETS_DIR / "sushi_dingfengbo_hybrid.json").read_text(encoding="utf-8"))
        dur, scenes, subs = build_preview_timeline(preset)
        html_9x16 = build_master_stage_html(preset, scenes, subs, dur, fps=30, aspect="9:16")
        self.assertIn('class="aspect-9x16"', html_9x16)
        self.assertIn('width="1080" height="1920"', html_9x16)
        self.assertIn("__getSceneAssetBoxes", html_9x16)
        self.assertIn("__updateAssetTransform", html_9x16)
        self.assertIn("lightning_flash", html_9x16)

    def test_quote_reverb_ffmpeg_filter_and_workers(self):
        dry = _build_voice_filter_chain([])
        self.assertNotIn("aecho", dry)

        wet = _build_voice_filter_chain([(12.5, 18.2)])
        self.assertIn("aecho=", wet)
        self.assertIn("between(t\\,12.500\\,18.200)", wet)

        self.assertEqual(resolve_worker_count(4, 300), 4)
        self.assertEqual(resolve_worker_count(1, 300), 1)
        self.assertEqual(resolve_worker_count(4, 20), 1)

    def test_svg_sanitizer_blocks_xss_and_path_traversal(self):
        dirty = '<svg onload="alert(1)"><script>evil()</script><path d="M0 0 L10 10" fill="#000"/></svg>'
        clean = sanitize_svg(dirty)
        self.assertNotIn("<script", clean)
        self.assertNotIn("onload", clean)
        self.assertIn("viewBox=", clean)
        self.assertIn("xmlns=", clean)

        fake_proj = {
            "generated_svgs": {
                "../../etc/evil_test_unit.svg": '<svg viewBox="0 0 100 100"><circle cx="50" cy="50" r="30" fill="#000"/></svg>'
            }
        }
        saved = sanitize_and_save_generated_svgs(fake_proj)
        try:
            self.assertEqual(saved, ["silhouettes/evil_test_unit.svg"])
            dest = SILHOUETTES_DIR / "evil_test_unit.svg"
            self.assertTrue(dest.exists())
        finally:
            (SILHOUETTES_DIR / "evil_test_unit.svg").unlink(missing_ok=True)

    def test_director_prompt_and_v5_web_routes(self):
        sys_p, usr_p = build_director_prompt("爱因斯坦 1905 奇迹年", "偏向史诗感")
        self.assertIn("generated_svgs", sys_p)
        self.assertIn("silhouettes/lighthouse.svg", sys_p)
        self.assertIn("爱因斯坦 1905 奇迹年", usr_p)

        client = flask_app.test_client()
        r_prompt = client.post("/api/director-prompt", json={"topic": "梵高星空"})
        self.assertEqual(r_prompt.status_code, 200)
        self.assertIn("梵高星空", r_prompt.get_json()["prompt"])

        preset = json.loads((PRESETS_DIR / "sushi_dingfengbo_hybrid.json").read_text(encoding="utf-8"))
        r_9x16 = client.post("/api/preview-stage", json={"project": preset, "aspect": "9:16"})
        self.assertEqual(r_9x16.status_code, 200)
        self.assertEqual(r_9x16.get_json()["aspect"], "9:16")


if __name__ == "__main__":
    unittest.main()
