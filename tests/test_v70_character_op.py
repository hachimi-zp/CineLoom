"""CineLoom V7.0 单元测试：无眼扁平角色矢量转骨 + OP 电影特效 + 分屏资产装配。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from src.config import PRESETS_DIR
from src.engine.character_svg import build_character_stylize_prompt, convert_image_to_character_svg
from src.engine.stage_builder import build_master_stage_html
from src.engine.svg_audit import audit_svg_file
from src.engine.svg_rig import extract_svg_rig_spec
from src.engine.timeline import build_preview_timeline
from src.engine.validator import validate_project


def _make_synthetic_flat_character(path: Path) -> None:
    """绘制一张标准无眼三色扁平测试角色图（白底 + 橘红长发 + 米白脸领 + 深墨丝带）。"""
    img = Image.new("RGB", (320, 420), (255, 255, 255))
    dr = ImageDraw.Draw(img)
    # 主发色外轮廓（大面积，落入 hair_flow）
    dr.ellipse((55, 35, 265, 345), fill=(214, 108, 56))
    # 独立右侧发饰（高光米白小圆，落入 accessory）
    dr.ellipse((215, 62, 248, 95), fill=(242, 228, 204))
    # 右侧狭长深墨飘带（落入 ribbon）
    dr.rectangle((226, 100, 248, 205), fill=(36, 26, 22))
    # 脸部与颈部米白剪影（核心主体 base）
    dr.ellipse((110, 105, 196, 205), fill=(242, 228, 204))
    dr.polygon([(95, 235), (225, 235), (245, 385), (75, 385)], fill=(242, 228, 204))
    # 深墨领口暗影（核心主体 base）
    dr.polygon([(118, 245), (202, 245), (188, 370), (132, 370)], fill=(36, 26, 22))
    img.save(path)


class TestV70CharacterAndOpFx(unittest.TestCase):
    def test_convert_flat_character_to_layered_rig_svg(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            src_png = Path(tmpdir) / "sample_char.png"
            out_svg = Path(tmpdir) / "sample_char.svg"
            _make_synthetic_flat_character(src_png)

            res = convert_image_to_character_svg(src_png, out_path=out_svg, num_colors=3, character_name="sample_char")
            self.assertTrue(res["ok"])
            self.assertTrue(out_svg.exists())
            self.assertGreaterEqual(res["path_count"], 4)
            self.assertIn("hair_flow", res["rig_layers"])

            # SVG 体检：flat_character 必须 0 错误且不因彩色调色板报误告警
            audit = audit_svg_file(out_svg)
            self.assertTrue(audit.ok, f"SVG audit failed: {audit.errors}")
            self.assertEqual(audit.warnings, [])

            # 骨骼拆解：hair_flow 必须是 back 层级
            rig_spec = extract_svg_rig_spec(out_svg)
            self.assertIsNotNone(rig_spec)
            roles = {p["role"]: p for p in rig_spec["parts"]}
            self.assertIn("hair_flow", roles)
            self.assertEqual(roles["hair_flow"]["z"], "back")

    def test_stylize_prompt_builder(self):
        p = build_character_stylize_prompt("DeepSeek 娘", primary_color="#2F6BFF", extra_traits="鲸鱼发饰")
        self.assertIn("DeepSeek 娘", p)
        self.assertIn("#2F6BFF", p)
        self.assertIn("鲸鱼发饰", p)

    def test_v70_flagship_preset_validation_and_stage_html(self):
        preset_path = PRESETS_DIR / "ai_girls_riemann_op.json"
        self.assertTrue(preset_path.exists())
        project = json.loads(preset_path.read_text(encoding="utf-8"))

        rep = validate_project(project)
        self.assertTrue(rep.ok, f"Errors: {rep.errors}")
        self.assertEqual(rep.warnings, [], f"Unexpected warnings: {rep.warnings}")

        total_dur, timed_scenes, subtitles = build_preview_timeline(project)
        self.assertEqual(len(timed_scenes), 9)
        self.assertGreater(total_dur, 35.0)

        # 生成舞台 HTML：应内联纯矢量多姿态演员引擎 + 四大叙事原语 + OP 特效
        html_str = build_master_stage_html(project, timed_scenes, subtitles, total_dur, fps=30, aspect="16:9")
        self.assertIn("CineActorEngine", html_str)
        self.assertIn("CineStoryPrimitives", html_str)
        self.assertIn("CineCinemaFx", html_str)
        self.assertIn("stand_lantern", html_str)
        self.assertIn("climb_pick", html_str)
        self.assertIn("portrait_parade", html_str)
        self.assertIn("quill_manuscript", html_str)


if __name__ == "__main__":
    unittest.main()
