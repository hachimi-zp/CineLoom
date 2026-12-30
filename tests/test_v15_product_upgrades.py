"""Comprehensive unit & Chromium render tests for CineLoom P0–P2 product upgrades."""

from __future__ import annotations

import asyncio
import json
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

import numpy as np

import app as flask_app
from src.audio.aligner import _spoken_units, align_acts_to_audio
from src.audio.atlas_bgm import synth_atlas_documentary_bgm
from src.audio.tts import (
    _write_mono_wav,
    apply_pronunciation_map,
    patch_voice_segment,
    split_text_into_acts,
    synthesize_multi_act_voice,
)
from src.engine.cover_builder import build_cover_html, build_horizontal_cover_html
from src.engine.exporter import build_publish_copy, transcode_web_copy
from src.engine.generator import build_director_prompt
from src.engine.stage_builder import build_master_stage_html, detect_required_stage_files
from src.engine.timeline import build_preview_timeline
from src.engine.validator import validate_project
from src.renderer import video


def _make_tone_wav(path: Path, dur: float = 1.2, freq: float = 330.0, amp: float = 0.25, sr: int = 24000) -> Path:
    t = np.arange(int(round(dur * sr)), dtype=np.float32) / float(sr)
    sig = (amp * np.sin(2.0 * np.pi * freq * t)).astype(np.float32)
    return _write_mono_wav(sig, path, sr=sr)


def _sample_v11_showcase() -> dict:
    return {
        "title": "AI 科普 3D 升级测试",
        "format": "long_form",
        "bgm_id": "atlas_tech",
        "hud": {"minimal": True},
        "pronunciation": {"Qwen": "千问"},
        "cover": {
            "theme": "spatial_poster",
            "badge": "3D SPATIAL ATLAS · 深度图解",
            "title": "开源为什么追上了闭源？",
            "subtitle": "从成本曲线到分层架构一次看懂",
            "cast": [
                {"title": "CLAUDE", "src": "character_packs/jp_daily/claude_school_think.png"},
                {"title": "DEEPSEEK", "src": "character_packs/jp_daily/deepseek_school_blazer.png"},
            ],
        },
        "scenes": [
            {
                "scene_id": "hybrid",
                "chapter": "双阵营开场",
                "act": 1,
                "lines": [
                    "过去三年，闭源与开源模型展开了正面交锋。",
                    "成本曲线与架构效率正在改写胜负。",
                ],
                "composition": {
                    "atlas_stage": {
                        "world": "intro_clash",
                        "theme": "atlas_light",
                        "finish": "studio",
                        "caption_style": "outline",
                        "nodes": [
                            {
                                "id": "open_clash",
                                "kind": "prompt_showcase",
                                "full_bleed": True,
                                "style": "versus_clash",
                                "hero_title": "开源 vs 闭源",
                                "hero_subtitle": "三年成本与能力大对决",
                                "total_dur": 6.0,
                            }
                        ],
                    }
                },
            },
            {
                "scene_id": "hybrid",
                "chapter": "曲线、雷达与架构塔",
                "act": 2,
                "lines": [
                    "先看推理成本，一年内暴跌超过九成。",
                    "再看多维能力雷达，开源在代码和性价比上全面逼近。",
                    "最后我们把四层智能体架构塔直接拆解开来看。",
                ],
                "composition": {
                    "atlas_stage": {
                        "world": "desk_main",
                        "theme": "atlas_light",
                        "finish": "studio",
                        "show_grid": True,
                        "caption_style": "outline",
                        "nodes": [
                            {
                                "id": "cost_chart",
                                "kind": "chart_card",
                                "wx": -460,
                                "wy": 0,
                                "tag": "COST DROP",
                                "title": "百万 Token 推理成本",
                                "highlight_badge": "-92%",
                                "unit": "$",
                                "labels": ["2023", "2024Q1", "2024Q3", "2025", "2026"],
                                "series": [
                                    {"name": "闭源旗舰", "color": "#0E9F6E", "values": [30, 15, 7.5, 4.0, 2.5]},
                                    {"name": "开源 MoE", "color": "#2563EB", "values": [12, 4.5, 1.4, 0.5, 0.25]},
                                ],
                                "enter_line": 0,
                            },
                            {
                                "id": "cap_radar",
                                "kind": "radar_card",
                                "wx": 120,
                                "wy": -40,
                                "tag": "BENCHMARK",
                                "title": "五维能力雷达对比",
                                "axes": ["推理", "代码", "长文", "多模态", "性价比"],
                                "series": [
                                    {"name": "Claude", "color": "#D94E3B", "values": [93, 96, 90, 84, 72]},
                                    {"name": "DeepSeek", "color": "#2563EB", "values": [91, 90, 86, 76, 98]},
                                ],
                                "enter_on": "雷达",
                            },
                            {
                                "id": "arch_tower",
                                "kind": "layer_tower",
                                "wx": 620,
                                "wy": 30,
                                "title": "AI 四层架构栈",
                                "layers": [
                                    {"label": "算力底座", "sub": "GPU / 高速互联", "color": "#334155"},
                                    {"label": "推理引擎", "sub": "KV Cache / 调度", "color": "#2563EB"},
                                    {"label": "基座模型", "sub": "稀疏 MoE", "color": "#0E9F6E"},
                                    {"label": "智能体层", "sub": "工具与规划", "color": "#D97706"},
                                ],
                                "enter_line": 2,
                            },
                            {
                                "id": "bracket_old",
                                "kind": "bracket_node",
                                "wx": -460,
                                "wy": 320,
                                "title": "旧稠密架构",
                                "eliminated_on": "拆解",
                            },
                            {
                                "id": "claude_standee",
                                "kind": "character_standee",
                                "wx": -800,
                                "wy": 80,
                                "title": "CLAUDE",
                                "src": "character_packs/jp_daily/claude_school_think.png",
                            },
                        ],
                        "edges": [
                            {"from": "cost_chart", "to": "cap_radar", "style": "orthogonal", "flow_on": "雷达", "flow": 1.0}
                        ],
                        "actions": [
                            {"type": "read", "target": "cost_chart", "on_line": 0, "offset_sec": 0.2, "duration": 1.6},
                            {"type": "explode", "target": "arch_tower", "on_keyword": "拆解", "duration": 1.4},
                        ],
                        "camera_stops": [
                            {"focus_node": ["cost_chart", "claude_standee"], "tilt_x_deg": 28, "zoom": 1.0},
                            {"focus_node": "cap_radar", "arrive_on": "雷达", "duration": 0.9, "tilt_x_deg": 32},
                            {"focus_node": "arch_tower", "arrive_on": 2, "duration": 0.9, "tilt_x_deg": 38, "orbit_node": "arch_tower"},
                        ],
                    }
                },
            },
        ],
    }


class TestV15ProductUpgrades(unittest.TestCase):
    def test_pronunciation_map_and_split_acts(self):
        self.assertEqual(apply_pronunciation_map("Qwen 和 Qwen3 采用 MoE 架构，对比 DeepSeek-R1 与 GPT-4o"),
                         "千问 和 千问3 采用 M o E 架构，对比 DeepSeek R 1 与 G P T 4 o")
        self.assertEqual(apply_pronunciation_map("Qwen 保持原样", {"Qwen": False}), "Qwen 保持原样")
        self.assertEqual(apply_pronunciation_map("Qwen 保持原样", False), "Qwen 保持原样")
        self.assertEqual(apply_pronunciation_map("Kimi 很强", {"Kimi": "基米"}), "基米 很强")

        long_text = "。".join([f"第{i}句介绍一个关于大模型算力架构与推理优化的关键事实" for i in range(1, 20)]) + "。"
        acts = split_text_into_acts(long_text, max_chars_per_act=150)
        self.assertGreaterEqual(len(acts), 3)
        self.assertEqual("".join(acts), long_text)

    def test_per_act_alignment_and_bilingual_weights(self):
        # 英文品牌名按口播音节计重，不再按字母数虚高 2.5 倍
        self.assertLess(_spoken_units("DeepSeek 和 Gemini 对比。"), 12.0)
        self.assertGreater(_spoken_units("DeepSeek 和 Gemini 对比。"), 5.0)

        # 构造两幕不同语速音频（第 1 幕慢 6.0s，第 2 幕快 3.0s），验证分幕锚定对齐零漂移
        sr = 16000
        tone = lambda d: (0.25 * np.sin(2.0 * np.pi * 320.0 * np.arange(int(d * sr), dtype=np.float32) / sr))
        sil = lambda d: np.zeros(int(d * sr), dtype=np.float32)
        act1 = np.concatenate([tone(2.8), sil(0.4), tone(2.8)])  # 6.0s, 停顿在 3.0s
        gap = sil(0.4)
        act2 = np.concatenate([tone(1.3), sil(0.4), tone(1.3)])  # 3.0s, 停顿在 6.4+1.5=7.9s
        full = np.concatenate([act1, gap, act2])
        with tempfile.TemporaryDirectory() as folder:
            wav_p = _write_mono_wav(full, Path(folder) / "acts.wav", sr=sr)
            out = align_acts_to_audio(
                act_line_groups=[
                    [(0, "第一幕第一句十个汉字测试。"), (0, "第一幕第二句十个汉字测试。")],
                    [(1, "第二幕第一句十个汉字测试。"), (1, "第二幕第二句十个汉字测试。")],
                ],
                act_spans=[(0.0, 6.0), (6.4, 9.4)],
                audio_path=wav_p,
                audio_dur=9.4,
            )
            self.assertEqual(out.method_used, "per_act_vad")
            self.assertEqual(len(out.spans), 4)
            # 第 1 幕切点在 ~3.0s，第 2 幕起点锁定在 6.4s，第 2 幕内部切点在 ~7.9s
            self.assertAlmostEqual(out.spans[0].end_sec, 3.0, delta=0.25)
            self.assertAlmostEqual(out.spans[2].start_sec, 6.4, delta=0.20)
            self.assertAlmostEqual(out.spans[2].end_sec, 7.9, delta=0.25)

    def test_multi_act_voice_cloning_and_patch_segment(self):
        calls = []

        def fake_seed(text, out_audio, style="susu_female", reference_audio_url=""):
            calls.append({"text": text, "style": style, "ref": reference_audio_url})
            # 刻意给不同幕不同响度，验证 RMS 自动对齐
            amp = 0.28 if len(calls) == 1 else (0.09 if len(calls) == 2 else 0.45)
            return _make_tone_wav(out_audio, dur=0.9, freq=260 + len(calls) * 40, amp=amp)

        with tempfile.TemporaryDirectory() as folder, \
                patch("src.audio.tts._synthesize_seed_audio_1_5", side_effect=fake_seed), \
                patch("src.audio.tts._has_ark_key", return_value=True):
            root = Path(folder)
            res = synthesize_multi_act_voice(
                act_texts=["第一幕介绍 Qwen 模型。", "第二幕对比 MoE 算力。", "第三幕总结全篇。"],
                work_dir=root,
                style="susu_female",
                pause_sec=0.3,
            )
            self.assertEqual(len(calls), 3)
            self.assertEqual(calls[0]["ref"], "")
            self.assertIn("千问", calls[0]["text"])
            self.assertTrue(calls[1]["ref"].startswith("data:audio/mp3;base64,"))
            self.assertEqual(calls[1]["ref"], calls[2]["ref"])
            self.assertTrue(res.audio_path.exists())
            self.assertGreater(res.duration_sec, 2.8)
            manifest = json.loads((root / "acts" / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(len(manifest["acts"]), 3)
            self.assertFalse(manifest["acts"][0]["cloned_from_act1"])
            self.assertTrue(manifest["acts"][1]["cloned_from_act1"])

            patched_out = root / "patched.wav"
            patch_res = patch_voice_segment(
                base_audio=res.audio_path,
                start_sec=0.8,
                end_sec=1.6,
                new_text="修正后的 Qwen 句子。",
                out_audio=patched_out,
                tts_provider="seed_audio",
            )
            self.assertTrue(patched_out.exists())
            self.assertEqual(patch_res["provider_used"], "seed_audio")
            self.assertIn("千问", patch_res["spoken_text"])
            self.assertTrue(calls[-1]["ref"].startswith("data:audio/mp3;base64,"))
            self.assertGreater(patch_res["total_dur"], 2.0)

    def test_declarative_spoken_sync_atlas(self):
        doc = _sample_v11_showcase()
        report = validate_project(doc)
        self.assertTrue(report.ok, f"Errors: {report.errors}")
        total_dur, scenes, subs = build_preview_timeline(doc)
        self.assertGreater(total_dur, 6.0)
        atlas = scenes[1].composition["atlas_stage"]
        by_id = {n["id"]: n for n in atlas["nodes"]}
        self.assertGreater(by_id["cap_radar"]["enter"], by_id["cost_chart"]["enter"])
        self.assertGreater(by_id["arch_tower"]["enter"], by_id["cap_radar"]["enter"])
        self.assertGreater(by_id["bracket_old"]["eliminated_abs"], scenes[1].start_sec)
        self.assertEqual(len(atlas["track"]), 3)
        self.assertEqual(len(atlas["motion"]), 2)
        self.assertEqual([m["type"] for m in atlas["motion"]], ["read", "explode"])

    def test_v11_atlas_generator_and_web_routes(self):
        sys_p, usr_p = build_director_prompt("AI 怎么看懂视频", mode="v11_atlas", opener_style="versus_clash")
        for token in ("atlas_stage", "chart_card", "radar_card", "layer_tower", "versus_clash", "claude_school_think.png"):
            self.assertIn(token, sys_p)
        self.assertIn("AI 怎么看懂视频", usr_p)

        doc = _sample_v11_showcase()
        with flask_app.app.test_client() as client:
            r_p = client.post("/api/director-prompt", json={"topic": "多模态原理", "mode": "v11_atlas"})
            self.assertEqual(r_p.status_code, 200)
            self.assertEqual(r_p.get_json()["mode"], "v11_atlas")
            self.assertIn("atlas_stage", r_p.get_json()["prompt"])

            r_c34 = client.post("/api/preview-cover", json={"project": doc, "aspect": "3:4"})
            self.assertEqual(r_c34.status_code, 200)
            self.assertEqual(r_c34.get_json()["aspect"], "3:4")

            r_c16 = client.post("/api/preview-cover", json={"project": doc, "aspect": "16:9"})
            self.assertEqual(r_c16.status_code, 200)
            self.assertEqual(r_c16.get_json()["aspect"], "16:9")
            self.assertIn("1920px", r_c16.get_json()["html"])

    def test_dual_covers_web_copy_and_4platform_pack(self):
        doc = _sample_v11_showcase()
        html_16x9 = build_cover_html(doc, aspect="16:9")
        self.assertIn("width:1920px;height:1080px", html_16x9)
        self.assertIn("开源为什么追上了闭源？", html_16x9)
        self.assertEqual(html_16x9, build_horizontal_cover_html(doc))

        total_dur, scenes, subs = build_preview_timeline(doc)
        copy_data = build_publish_copy(doc, scenes, subs, total_dur)
        for key in ("douyin", "channels", "xiaohongshu", "bilibili"):
            self.assertIn(key, copy_data["platforms"])
        self.assertIn("AI科普", copy_data["hashtags"])

        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder) / "tiny.mp4"
            dst = Path(folder) / "tiny_web.mp4"
            src.write_bytes(b"\x00" * 4096)
            info = transcode_web_copy(src, dst, max_mb=45.0, duration_sec=5.0)
            self.assertTrue(info["copied"])
            self.assertTrue(dst.exists())

    def test_atlas_four_movement_bgm(self):
        with tempfile.TemporaryDirectory() as folder:
            out_wav = Path(folder) / "atlas_bgm.wav"
            synth_atlas_documentary_bgm(out_wav, total_dur=12.0, scene_boundaries=[2.5, 6.0, 9.5], bpm=112.0)
            with wave.open(str(out_wav), "rb") as wf:
                self.assertEqual((wf.getnchannels(), wf.getframerate()), (2, 48000))
                raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype="<i2").reshape(-1, 2)
            self.assertGreater(raw.shape[0], 48000 * 11)
            self.assertLess(int(np.abs(raw).max()), 32767)
            for seg in np.array_split(raw, 4):
                self.assertGreater(float(np.abs(seg).mean()), 120.0)

    def test_on_demand_stage_bundling(self):
        doc = _sample_v11_showcase()
        total_dur, scenes, subs = build_preview_timeline(doc)
        files = detect_required_stage_files(doc, scenes)
        self.assertIn("spatial_atlas.js", files)
        self.assertIn("core.js", files)
        self.assertIn("runtime.js", files)
        for unused in ("cyber_cinema.js", "agi_ladder.js", "debate_ring.js",
                       "midnight_chat.js", "sensory_prism.js", "space3d.min.js", "takes.js"):
            self.assertNotIn(unused, files)
        html = build_master_stage_html(doc, scenes, subs, total_dur, fps=60, aspect="16:9")
        self.assertIn("CineSpatialAtlas", html)
        self.assertNotIn("global.CineCyber =", html)
        self.assertNotIn("window.CineTakes =", html)

    def test_chromium_new_3d_props_and_openers(self):
        doc = _sample_v11_showcase()
        # 追加 timeline_pulse 与 question_flip 两个开场幕进行真实 Chromium 渲染验证
        for style_name in ("timeline_pulse", "question_flip"):
            doc["scenes"].append({
                "scene_id": "hybrid",
                "chapter": style_name,
                "lines": [f"验证 {style_name} 亮白三拍开场。"],
                "composition": {
                    "atlas_stage": {
                        "world": f"w_{style_name}",
                        "theme": "atlas_light",
                        "finish": "studio",
                        "nodes": [{
                            "id": f"op_{style_name}",
                            "kind": "prompt_showcase",
                            "full_bleed": True,
                            "style": style_name,
                            "hero_title": f"测试 {style_name}",
                            "total_dur": 4.0,
                        }],
                    }
                },
            })
        total_dur, scenes, subs = build_preview_timeline(doc)
        html = build_master_stage_html(doc, scenes, subs, total_dur, fps=60, aspect="16:9")

        async def check(cdp):
            times = [1.5, scenes[1].start_sec + 1.0, scenes[1].start_sec + 3.2,
                     scenes[1].end_sec - 0.8, scenes[2].start_sec + 1.0, scenes[3].start_sec + 1.0]
            expr = f"""(() => {{
              const times = {json.dumps(times)};
              const ok = [];
              for (const t of times) {{
                window.__renderAt(t, Math.round(t * 60));
                const c = document.getElementById('bgCanvas');
                const px = c.getContext('2d').getImageData(c.width >> 1, c.height >> 1, 1, 1).data;
                ok.push(px[3] === 255);
              }}
              return ok;
            }})()"""
            res = await cdp("Runtime.evaluate", {"expression": expr, "returnByValue": True})
            self.assertEqual(res["result"]["value"], [True] * len(times))

        asyncio.run(video._browser_session(0, html, 960, 540, video.find_browser_executable(), False, check))


if __name__ == "__main__":
    unittest.main()
