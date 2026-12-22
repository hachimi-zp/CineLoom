"""CineLoom V6.0 (P0 + P1 + P2) 综合自动化测试套件。

覆盖：
- P0-1 轨迹关键帧 / DOF / Film Grain / 转场
- P0-2 32+ 跨题材剪影库 & 科学史/现代艺术双新预设静态校验
- P0-3 内置 Foley 采样 + FFmpeg 人声侧链闪避 & -14 LUFS 响度标准化真实执行验证
- P0-4 单幕增量内容哈希缓存（精确隔离变动幕 & 无间隙帧划分 & --only-scenes 解析）
- P1-1 一键发布包导出（.srt + 抖音/小红书/B站文案 + 章节时间码）
- P1-2 多样式字幕（karaoke 逐词时间片 / vertical_seal / kinetic_card）
- P1-3 SVG 体检器、规范化清洗、pyproject.toml 与 GitHub Actions CI
- P1-4 Web 导演台新增接口（/api/validate / /api/audit-svgs / /api/clear-cache / cues）
- P2-1 局部部件分层 SVG 骨骼解析（Layered SVG Rig）
- P2-2 照片/AI 图零依赖自动去底剪影化与保色抠图
- P2-3 批量队列 Series Kit 母版注入与 V6 CLI 参数解析
"""

from __future__ import annotations

import copy
import json
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image

import cineloom
from app import app as flask_app
from src.audio.soundscape import list_available_sfx, synth_cinematic_soundscape
from src.config import BASE_DIR, PRESETS_DIR, SILHOUETTES_DIR
from src.engine.batch import apply_series_kit
from src.engine.exporter import export_publish_pack, format_srt_timestamp
from src.engine.image_cutout import convert_image_to_asset
from src.engine.stage_builder import build_master_stage_html, list_available_silhouettes
from src.engine.svg_audit import audit_silhouettes_dir, audit_svg_text, normalize_svg_text
from src.engine.svg_rig import extract_svg_rig_spec
from src.engine.timeline import build_preview_timeline
from src.engine.validator import validate_project
from src.renderer.scene_cache import (
    compute_scene_cache_entries,
    compute_scene_frame_slices,
    parse_only_scenes,
)
from src.renderer.video import _build_audio_filter_complex


def _write_test_wav(path: Path, dur: float = 2.0, freq: float = 220.0, sr: int = 22050) -> Path:
    t = np.arange(int(dur * sr), dtype=np.float64) / sr
    sig = (np.sin(2 * np.pi * freq * t) * 0.25 * 32767).astype(np.int16)
    stereo = np.stack([sig, sig], axis=1)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(stereo.tobytes())
    return path


class TestV6P0P1P2(unittest.TestCase):
    def test_p0_cross_genre_presets_and_32_silhouettes(self):
        sils = list_available_silhouettes()
        self.assertGreaterEqual(len(sils), 32)

        for fname in (
            "sushi_dingfengbo_hybrid.json",
            "einstein_1905_miracle.json",
            "vangogh_starry_night.json",
            "v4_tagore_living.json",
        ):
            proj = json.loads((PRESETS_DIR / fname).read_text(encoding="utf-8"))
            rep = validate_project(proj)
            self.assertTrue(rep.ok, f"{fname} 校验失败: {rep.errors}")
            self.assertEqual(rep.missing_assets, [])

    def test_p0_path_motion_post_fx_transitions_and_subtitles_in_stage(self):
        proj = json.loads((PRESETS_DIR / "einstein_1905_miracle.json").read_text(encoding="utf-8"))
        proj["subtitle_style"] = "karaoke"
        dur, scenes, subs = build_preview_timeline(proj)
        self.assertTrue(all(len(sb.word_spans) > 0 for sb in subs))

        html_16 = build_master_stage_html(proj, scenes, subs, dur, fps=30, aspect="16:9")
        self.assertIn("evaluateAssetPath", html_16)
        self.assertIn("drawFilmGrain", html_16)
        self.assertIn("light_leak", html_16)
        self.assertIn('"subtitle_style": "karaoke"', html_16)
        self.assertIn("inline_rigs", html_16)
        self.assertIn("scientist_desk.svg", html_16)

    def test_p0_builtin_foley_and_real_ffmpeg_ducking_loudnorm(self):
        sfx_ids = {x["id"] for x in list_available_sfx()}
        for required in ("rain", "wind", "thunder", "clock_click", "impact_boom"):
            self.assertIn(required, sfx_ids)

        proj = json.loads((PRESETS_DIR / "einstein_1905_miracle.json").read_text(encoding="utf-8"))
        dur, scenes, _ = build_preview_timeline(proj)

        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            voice_wav = _write_test_wav(td_p / "voice.wav", dur=2.2, freq=320.0)
            sc_wav = synth_cinematic_soundscape(scenes[:1], total_dur=2.2, out_wav=td_p / "soundscape.wav", sr=22050)
            self.assertTrue(sc_wav.exists() and sc_wav.stat().st_size > 4000)

            fc, has_bgm = _build_audio_filter_complex(
                total_dur=2.2,
                soundscape_wav=sc_wav,
                bgm_volume=0.25,
                bgm_start_sec=0.0,
                quote_ranges=[(0.5, 1.5)],
                duck_bgm=True,
                normalize_loudness=True,
            )
            self.assertTrue(has_bgm)
            self.assertIn("sidechaincompress=", fc)
            self.assertIn("loudnorm=I=-14", fc)

            # 实际调用内置 FFmpeg 验证该 filter_complex 100% 合法可执行
            out_m4a = td_p / "mixed.m4a"
            ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
            cmd = [
                ffmpeg_exe, "-y",
                "-f", "lavfi", "-i", "color=c=black:s=64x64:d=2.2",
                "-i", str(voice_wav),
                "-i", str(sc_wav),
                "-filter_complex", fc,
                "-map", "[aout]",
                "-c:a", "aac", "-t", "2.2",
                str(out_m4a),
            ]
            res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
            self.assertEqual(res.returncode, 0, f"FFmpeg 混音滤镜链失败: {res.stderr[-500:]}")
            self.assertTrue(out_m4a.exists() and out_m4a.stat().st_size > 1000)

    def test_p0_incremental_scene_cache_slices_and_invalidation(self):
        proj = json.loads((PRESETS_DIR / "einstein_1905_miracle.json").read_text(encoding="utf-8"))
        dur, scenes, subs = build_preview_timeline(proj)
        total_frames = int(round(dur * 30))

        slices = compute_scene_frame_slices(scenes, total_frames, fps=30)
        self.assertEqual(len(slices), len(scenes))
        self.assertEqual(slices[0][1], 0)
        self.assertEqual(slices[-1][2], total_frames)
        for i in range(len(slices) - 1):
            self.assertEqual(slices[i][2], slices[i + 1][1])

        self.assertEqual(parse_only_scenes("2,4-5", 5), {1, 3, 4})

        with tempfile.TemporaryDirectory() as td:
            e1 = compute_scene_cache_entries(proj, scenes, subs, total_frames, 30, 1920, 1080, "16:9", cache_root=Path(td))
            # 修改第 4 幕（index=3）一处视觉参数，前 3 幕（index=0,1,2）缓存键应完全不变！
            proj2 = copy.deepcopy(proj)
            proj2["scenes"][3]["composition"]["camera"]["zoom_to"] = 1.12
            _, scenes2, subs2 = build_preview_timeline(proj2)
            e2 = compute_scene_cache_entries(proj2, scenes2, subs2, total_frames, 30, 1920, 1080, "16:9", cache_root=Path(td))

            for idx in (0, 1, 2):
                self.assertEqual(e1[idx].cache_key, e2[idx].cache_key)
            self.assertNotEqual(e1[3].cache_key, e2[3].cache_key)

    def test_p1_publish_pack_srt_and_platform_copy(self):
        self.assertEqual(format_srt_timestamp(65.432), "00:01:05,432")
        proj = json.loads((PRESETS_DIR / "vangogh_starry_night.json").read_text(encoding="utf-8"))
        dur, scenes, subs = build_preview_timeline(proj)

        with tempfile.TemporaryDirectory() as td:
            pack = export_publish_pack(proj, scenes, subs, dur, Path(td), "vangogh_test")
            srt_text = Path(pack["srt_path"]).read_text(encoding="utf-8")
            self.assertIn("00:00:", srt_text)
            self.assertIn(" --> ", srt_text)
            self.assertNotIn("【", srt_text)

            md_text = Path(pack["publish_copy_md_path"]).read_text(encoding="utf-8")
            self.assertIn("抖音 / 微信视频号", md_text)
            self.assertIn("小红书", md_text)
            self.assertIn("B站", md_text)
            self.assertIn("00:00", md_text)

    def test_p1_svg_audit_normalizer_and_repo_infra(self):
        rep = audit_silhouettes_dir()
        self.assertTrue(rep["ok"], f"SVG 体检失败: {rep}")
        self.assertEqual(rep["failed_count"], 0)
        self.assertGreaterEqual(rep["rigged_count"], 14)

        bad = audit_svg_text('<svg><script>x()</script><rect width="10" height="10" fill="#ff0000"/></svg>', "bad.svg")
        self.assertFalse(bad.ok)
        fixed = normalize_svg_text('<svg><script>x()</script><rect width="10" height="10" fill="#ff0000"/></svg>', force_monochrome=True)
        fixed_rep = audit_svg_text(fixed, "fixed.svg")
        self.assertTrue(fixed_rep.ok)
        self.assertEqual(fixed_rep.warnings, [])

        self.assertTrue((BASE_DIR / "pyproject.toml").exists())
        self.assertTrue((BASE_DIR / ".github" / "workflows" / "ci.yml").exists())

    def test_p2_layered_svg_rig_extraction(self):
        for name, expected_role in (
            ("scientist_desk.svg", "flame"),
            ("atom_orrery.svg", "wheel"),
            ("horse_rider.svg", "cloak"),
            ("galleon_ship.svg", "sail"),
        ):
            spec = extract_svg_rig_spec(SILHOUETTES_DIR / name)
            self.assertIsNotNone(spec, f"{name} 应解析出分层骨骼")
            assert spec is not None
            self.assertTrue(spec["base"].startswith("data:image/svg+xml;base64,"))
            roles = {p["role"] for p in spec["parts"]}
            self.assertIn(expected_role, roles)

    def test_p2_image_cutout_silhouette_and_color_mode(self):
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            # 构造一张白底深色主体合成测试图
            arr = np.full((240, 240, 3), 245, dtype=np.uint8)
            arr[60:190, 80:160] = [40, 70, 120]
            src_jpg = td_p / "subject.jpg"
            Image.fromarray(arr, mode="RGB").save(src_jpg, format="JPEG", quality=95)

            sil = convert_image_to_asset(src_jpg, out_path=td_p / "out_sil.png", mode="silhouette", use_rembg=False)
            self.assertTrue(sil["ok"])
            sil_img = np.asarray(Image.open(sil["path"]).convert("RGBA"))
            # 四角应透明，中心主体应不透明且为纯黑剪影
            self.assertLess(int(sil_img[0, 0, 3]), 20)
            cy, cx = sil_img.shape[0] // 2, sil_img.shape[1] // 2
            self.assertGreater(int(sil_img[cy, cx, 3]), 200)
            self.assertEqual(tuple(int(v) for v in sil_img[cy, cx, :3]), (0, 0, 0))

            cut = convert_image_to_asset(src_jpg, out_path=td_p / "out_cut.png", mode="cutout", use_rembg=False)
            cut_img = np.asarray(Image.open(cut["path"]).convert("RGBA"))
            self.assertGreater(int(cut_img[cy, cx, 2]), 80)  # 保留蓝色原色

    def test_p2_series_kit_and_cli_and_web_api(self):
        proj = json.loads((PRESETS_DIR / "einstein_1905_miracle.json").read_text(encoding="utf-8"))
        kit = json.loads((BASE_DIR / "docs" / "series_kit.example.json").read_text(encoding="utf-8"))
        styled = apply_series_kit(proj, kit, episode_num=3)
        self.assertEqual(styled["brand_en"], "CINELOOM SERIES")
        self.assertEqual(styled["hud"]["watermark"], "@CineLoom影织")
        self.assertIn("第 03 期", styled["cover"]["eyebrow"])
        self.assertIn("NO. 03", styled["scenes"][-1]["params"]["outro"]["eye"])
        # 原对象不应被污染
        self.assertEqual(proj["brand_en"], "SCIENCE ARCHIVE")

        parser = cineloom.build_parser()
        ns = parser.parse_args(["--audit-svg", "--only-scenes", "2,4", "--no-duck", "--json"])
        self.assertTrue(ns.audit_svg)
        self.assertEqual(ns.only_scenes, "2,4")
        self.assertTrue(ns.no_duck)

        client = flask_app.test_client()
        r_meta = client.get("/api/meta")
        self.assertEqual(r_meta.status_code, 200)
        meta = r_meta.get_json()
        self.assertGreaterEqual(len(meta["transitions"]), 4)
        self.assertGreaterEqual(len(meta["subtitle_styles"]), 4)

        r_val = client.post("/api/validate", json={"project": proj})
        self.assertEqual(r_val.status_code, 200)
        self.assertTrue(r_val.get_json()["ok"])

        r_svg = client.get("/api/audit-svgs")
        self.assertEqual(r_svg.status_code, 200)
        self.assertTrue(r_svg.get_json()["ok"])


if __name__ == "__main__":
    unittest.main()
