"""CineLoom V7.1 分层 VTracer 骨骼自动绑定 + Multi-Pose 角色包 单元测试。"""

from __future__ import annotations

import base64
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image, ImageDraw

from src.engine.stage_builder import build_master_stage_html
from src.engine.svg_audit import audit_svg_file
from src.engine.svg_rig import extract_svg_rig_spec
from src.engine.timeline import TimedScene
from src.engine.vtracer_rig import (
    has_vtracer,
    import_character_pack_pose,
    list_character_packs,
    resolve_character_pack_pose,
    rig_image_with_vtracer,
    rig_layers_folder_with_vtracer,
    rig_turnaround_sheet_to_pack,
    split_turnaround_sheet,
)


def _make_synthetic_flat_character(path: Path) -> Path:
    """生成一张干净的三色平涂测试角色 PNG（橙发 + 米白脸/领 + 深黑衣），用于无版权依赖的单测。"""
    img = Image.new("RGBA", (320, 420), (255, 255, 255, 255))
    d = ImageDraw.Draw(img)
    # 橙色飘逸长发（大块饱和色）
    d.ellipse((55, 30, 265, 260), fill=(224, 108, 48, 255))
    d.polygon([(70, 180), (35, 360), (130, 355), (145, 210)], fill=(224, 108, 48, 255))
    d.polygon([(250, 180), (285, 365), (195, 355), (185, 210)], fill=(224, 108, 48, 255))
    # 米白脸颊与脖颈
    d.ellipse((112, 84, 208, 188), fill=(246, 232, 208, 255))
    d.rectangle((146, 178, 174, 224), fill=(246, 232, 208, 255))
    # 深黑斗篷/衣领
    d.polygon([(95, 220), (225, 220), (255, 385), (65, 385)], fill=(28, 22, 20, 255))
    d.polygon([(130, 220), (190, 220), (160, 290)], fill=(246, 232, 208, 255))
    img.save(path)
    return path


def _make_synthetic_cel_character(path: Path) -> Path:
    """生成带外发束、猫耳与两侧悬浮四角星的全彩赛璐璐测试角色 PNG。"""
    img = Image.new("RGBA", (360, 460), (255, 255, 255, 255))
    d = ImageDraw.Draw(img)
    # 外侧蓝紫长发簇
    d.polygon([(125, 95), (30, 260), (60, 370), (135, 300)], fill=(142, 128, 236, 255))
    d.polygon([(235, 95), (330, 260), (300, 370), (225, 300)], fill=(166, 124, 240, 255))
    # 头部发冠
    d.ellipse((115, 52, 245, 178), fill=(138, 134, 232, 255))
    # 脸与躯干
    d.ellipse((142, 86, 218, 166), fill=(252, 222, 206, 255))
    d.rectangle((166, 162, 194, 196), fill=(252, 222, 206, 255))
    d.polygon([(130, 196), (230, 196), (250, 390), (110, 390)], fill=(42, 36, 86, 255))
    d.rectangle((146, 390, 170, 440), fill=(252, 222, 206, 255))
    d.rectangle((190, 390, 214, 440), fill=(252, 222, 206, 255))
    # 两侧悬浮四角星（独立连通域 -> 应被自动分到 accessory）
    d.polygon([(52, 85), (62, 108), (85, 118), (62, 128), (52, 151), (42, 128), (19, 118), (42, 108)], fill=(154, 206, 255, 255))
    d.polygon([(308, 85), (318, 108), (341, 118), (318, 128), (308, 151), (298, 128), (275, 118), (298, 108)], fill=(208, 174, 255, 255))
    img.save(path)
    return path


class TestV71VTracerRig(unittest.TestCase):
    def test_vtracer_installed_and_flat_mode_rig(self):
        self.assertTrue(has_vtracer(), "vtracer 应已在测试环境安装")
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            src = _make_synthetic_flat_character(td_p / "flat_char.png")
            out_svg = td_p / "flat_char.svg"
            res = rig_image_with_vtracer(src, out_svg, mode="flat", max_colors=3)
            self.assertTrue(res["ok"])
            self.assertEqual(res["engine"], "vtracer")
            self.assertTrue(out_svg.exists())
            self.assertIn("hair_back", res["rig_layers"])
            self.assertLess(res["path_count"], 120)

            # 确认显式 width/height 存在（防止 Chromium 默认 300x150 光栅化发糊）
            root = ET.fromstring(out_svg.read_text(encoding="utf-8"))
            self.assertIn("width", root.attrib)
            self.assertIn("height", root.attrib)
            self.assertEqual(root.attrib.get("data-rig-engine"), "vtracer")

            # svg_rig 解析应抽离 hair_back 且为所有输出 SVG 设置高分辨率 width/height (>=1024)
            spec = extract_svg_rig_spec(out_svg)
            self.assertIsNotNone(spec)
            assert spec is not None
            roles = [p["role"] for p in spec["parts"]]
            self.assertIn("hair_back", roles)
            base_xml = base64.b64decode(spec["base"].split(",", 1)[1]).decode("utf-8")
            base_root = ET.fromstring(base_xml)
            bw = int(base_root.attrib["width"])
            bh = int(base_root.attrib["height"])
            self.assertGreaterEqual(max(bw, bh), 1024)

            # 质量审计必须通过
            audit = audit_svg_file(out_svg)
            self.assertTrue(audit.ok, f"Audit errors: {audit.errors}")

    def test_cel_mode_separates_floating_accessory_and_split_head(self):
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            src = _make_synthetic_cel_character(td_p / "cel_char.png")
            out_svg = td_p / "cel_char.svg"
            res = rig_image_with_vtracer(src, out_svg, mode="cel", max_colors=12, split_head=True)
            self.assertTrue(res["ok"])
            self.assertIn("accessory", res["rig_layers"])
            self.assertIn("head", res["rig_layers"])
            self.assertIn("hair_back", res["rig_layers"])
            spec = extract_svg_rig_spec(out_svg)
            self.assertIsNotNone(spec)
            assert spec is not None
            z_map = {p["role"]: p["z"] for p in spec["parts"]}
            self.assertEqual(z_map.get("hair_back"), "back")
            self.assertEqual(z_map.get("accessory"), "front")

    def test_layers_folder_pipeline(self):
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            layers_dir = td_p / "sam2_layers"
            layers_dir.mkdir()
            size = (260, 340)

            def _save_layer(name: str, draw_fn):
                im = Image.new("RGBA", size, (0, 0, 0, 0))
                draw_fn(ImageDraw.Draw(im))
                im.save(layers_dir / f"{name}.png")

            _save_layer("hair_back", lambda d: d.ellipse((35, 30, 225, 290), fill=(110, 120, 230, 255)))
            _save_layer("body", lambda d: d.rectangle((85, 160, 175, 315), fill=(40, 46, 88, 255)))
            _save_layer("head", lambda d: d.ellipse((85, 55, 175, 155), fill=(250, 224, 206, 255)))
            _save_layer("arm_left", lambda d: d.rectangle((50, 170, 88, 265), fill=(244, 240, 248, 255)))
            _save_layer("accessory", lambda d: d.ellipse((188, 52, 224, 88), fill=(250, 206, 88, 255)))

            out_svg = td_p / "sam2_rig.svg"
            res = rig_layers_folder_with_vtracer(layers_dir, out_svg, mode="cel", max_colors=8)
            self.assertTrue(res["ok"])
            self.assertEqual(res["engine"], "vtracer_layers")
            for role in ("hair_back", "head", "arm_left", "accessory"):
                self.assertIn(role, res["rig_layers"])
            spec = extract_svg_rig_spec(out_svg)
            self.assertIsNotNone(spec)
            assert spec is not None
            self.assertGreaterEqual(len(spec["parts"]), 4)

    def test_character_pack_protocol_and_stage_inlining(self):
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            packs_root = td_p / "packs"
            src = _make_synthetic_flat_character(td_p / "hero.png")

            imported = import_character_pack_pose(
                "claude", "hero", src,
                packs_root=packs_root, mode="flat", max_colors=3,
            )
            self.assertTrue(imported["ok"])
            self.assertEqual(imported["pack_id"], "claude")
            self.assertEqual(imported["pose"], "hero")

            packs = list_character_packs(packs_root=packs_root)
            self.assertEqual(len(packs), 1)
            self.assertEqual(packs[0]["character"], "claude")
            self.assertIn("hero", packs[0]["poses"])

            resolved = resolve_character_pack_pose("claude", "hero", pack_dir=str(packs_root / "claude"))
            self.assertIsNotNone(resolved)
            assert resolved is not None
            asset_key, svg_path, meta = resolved
            self.assertTrue(svg_path.exists())
            self.assertEqual(meta.get("character"), "claude")

            # stage_builder 应自动把 pack_dir 角色包解析并内联进 inline_assets & inline_rigs
            sc = TimedScene(
                index=0,
                scene_id="pack_test",
                chapter="角色包测试",
                start_sec=0.0,
                end_sec=3.0,
                year="",
                year_sub="",
                transition="crossfade",
                subtitle_style="cinema",
                composition={
                    "actors": [
                        {
                            "character": "claude",
                            "pose": "hero",
                            "pack_dir": str(packs_root / "claude"),
                            "x": 960,
                            "y": 980,
                        }
                    ]
                },
                params={},
                resolved_cues=[],
            )
            html = build_master_stage_html({"title": "Pack Test"}, [sc], [], 3.0)
            self.assertIn(asset_key, html)
            self.assertIn("data:image/svg+xml;base64,", html)
            self.assertIn("_pack_asset", html)

    def test_turnaround_sheet_splitter_and_pack_builder(self):
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            # 生成一张模拟社区三视图（带浅灰卡片边框、顶部标题与底部标注文字）
            sheet = Image.new("RGBA", (960, 480), (255, 255, 255, 255))
            d = ImageDraw.Draw(sheet)
            for idx in range(3):
                ox = idx * 320
                # 浅灰圆角框线
                d.rectangle((ox + 10, 12, ox + 310, 468), outline=(222, 224, 232, 255), width=2)
                # 顶部模拟标题墨块 & 底部模拟尺寸标注墨块
                d.rectangle((ox + 135, 24, ox + 185, 38), fill=(48, 52, 64, 255))
                d.rectangle((ox + 100, 444, ox + 220, 456), fill=(110, 114, 126, 255))
                # 中央模拟三视图角色（正 / 侧 / 背不同轮廓）
                w_body = 96 if idx != 1 else 68
                cx = ox + 160
                d.ellipse((cx - w_body // 2 - 22, 66, cx + w_body // 2 + 22, 250), fill=(140, 130, 235, 255))
                d.ellipse((cx - 32, 82, cx + 32, 146), fill=(252, 224, 206, 255))
                d.polygon([(cx - w_body // 2, 152), (cx + w_body // 2, 152), (cx + w_body // 2 + 12, 360), (cx - w_body // 2 - 12, 360)], fill=(45, 38, 92, 255))
                d.rectangle((cx - 20, 360, cx - 4, 422), fill=(252, 224, 206, 255))
                d.rectangle((cx + 4, 360, cx + 20, 422), fill=(252, 224, 206, 255))

            sheet_path = td_p / "turnaround_3view.png"
            sheet.save(sheet_path)

            views = split_turnaround_sheet(sheet_path)
            self.assertEqual([v[0] for v in views], ["front", "side", "back"])
            for _, vimg in views:
                self.assertGreater(vimg.width, 60)
                self.assertGreater(vimg.height, 250)

            packs_root = td_p / "packs"
            pack_res = rig_turnaround_sheet_to_pack(
                "demo_girl", sheet_path, packs_root=packs_root, mode="cel", max_colors=8
            )
            self.assertTrue(pack_res["ok"])
            self.assertEqual(pack_res["poses"], ["front", "side", "back"])
            for p_name in ("front", "side", "back"):
                svg_p = packs_root / "demo_girl" / f"{p_name}.svg"
                self.assertTrue(svg_p.exists())
                self.assertTrue(audit_svg_file(svg_p).ok)

    def test_hd_layered_mode_punches_hair_holes_and_preserves_white_dress(self):
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            # 构造带橘色卷发封闭白洞 + 纯白礼服（浅灰阴影外框）的测试图
            im = Image.new("RGBA", (320, 420), (255, 255, 255, 255))
            d = ImageDraw.Draw(im)
            # 橘色卷发环，中间围出一个封闭纯白空气洞
            d.ellipse((40, 40, 280, 260), fill=(226, 112, 52, 255))
            d.ellipse((58, 145, 92, 185), fill=(255, 255, 255, 255))  # 头发间白洞 -> 必须被抠成透明！
            # 脸与纯白丝绸礼服（外层柔灰浅阴影 + 内层纯白高光）
            d.ellipse((115, 76, 205, 166), fill=(252, 224, 208, 255))
            d.polygon([(105, 175), (215, 175), (242, 385), (78, 385)], fill=(236, 234, 244, 255))
            d.polygon([(128, 210), (192, 210), (205, 345), (115, 345)], fill=(255, 255, 255, 255))  # 白裙高光 -> 必须保留不透明！

            src = td_p / "hd_girl.png"
            im.save(src)
            out_svg = td_p / "hd_girl.svg"
            res = rig_image_with_vtracer(src, out_svg, mode="hd")
            self.assertTrue(res["ok"])
            self.assertEqual(res["engine"], "hd_layered")
            self.assertIn("hair_back", res["rig_layers"])
            svg_txt = out_svg.read_text(encoding="utf-8")
            self.assertIn("data-rig-engine=\"hd_layered\"", svg_txt)
            self.assertIn("data:image/webp;base64,", svg_txt)
            self.assertTrue(audit_svg_file(out_svg).ok)
            spec = extract_svg_rig_spec(out_svg)
            self.assertIsNotNone(spec)
            assert spec is not None
            self.assertTrue(any(p["role"] == "hair_back" for p in spec["parts"]))

    def test_automatic_head_proportion_distinguishes_adult_vs_teen_and_ignores_white_dress(self):
        """验证自动头身比检测能区分成女（小头高挑）与少女（大头娇小），不被白裙/龙角干扰，且三视图统一身高。"""
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)

            def _make_proportioned_girl(path: Path, head_h_px: int, face_w_px: int, white_dress: bool = False) -> Path:
                # 统一画布 420x900，人物头顶 y=70，脚底 y=870（身高 800px）
                im = Image.new("RGBA", (420, 900), (255, 255, 255, 255))
                d = ImageDraw.Draw(im)
                cx = 210
                top_y = 70
                chin_y = top_y + head_h_px
                # 顶部双龙角（应被发冠检测忽略）
                if white_dress:
                    d.polygon([(cx - 42, top_y + 18), (cx - 64, top_y - 45), (cx - 26, top_y + 8)], fill=(212, 214, 224, 255))
                    d.polygon([(cx + 42, top_y + 18), (cx + 64, top_y - 45), (cx + 26, top_y + 8)], fill=(212, 214, 224, 255))
                # 头发与头颅轮廓
                hair_col = (232, 232, 242, 255) if white_dress else (120, 118, 218, 255)
                d.ellipse((cx - face_w_px, top_y, cx + face_w_px, chin_y + 30), fill=hair_col)
                # 脸部暖肤色（R-B >= 12，带细暗下巴轮廓线分隔脖颈）
                fx0 = cx - face_w_px // 2
                fx1 = cx + face_w_px // 2
                # 颈部与躯干（white_dress=True 时穿冷白高领礼服，验证绝不被误判为脸！）
                dress_col = (244, 242, 250, 255) if white_dress else (46, 40, 88, 255)
                d.rectangle((cx - 12, chin_y - 2, cx + 12, chin_y + 24), fill=(214, 192, 186, 255))
                d.ellipse((fx0, top_y + int(head_h_px * 0.25), fx1, chin_y), fill=(252, 236, 232, 255), outline=(145, 118, 114, 255), width=2)
                d.polygon(
                    [(cx - 58, chin_y + 24), (cx + 58, chin_y + 24), (cx + 88, 760), (cx - 88, 760)],
                    fill=dress_col,
                )
                # 双腿直达脚底 y=870
                d.rectangle((cx - 30, 760, cx - 10, 870), fill=(68, 60, 82, 255))
                d.rectangle((cx + 10, 760, cx + 30, 870), fill=(68, 60, 82, 255))
                im.save(path)
                return path

            # 成女（~8头身：头高 98px，脸宽 50px，带龙角+冷白礼服）
            adult_png = _make_proportioned_girl(td_p / "adult_girl.png", head_h_px=98, face_w_px=50, white_dress=True)
            # 少女（~6.2头身：头高 128px，脸宽 68px）
            teen_png = _make_proportioned_girl(td_p / "teen_girl.png", head_h_px=128, face_w_px=68, white_dress=False)

            res_adult = rig_image_with_vtracer(adult_png, td_p / "adult.svg", mode="hd", bg_tol=12.0)
            res_teen = rig_image_with_vtracer(teen_png, td_p / "teen.svg", mode="hd", bg_tol=16.0)

            st_adult = res_adult["stature"]
            st_teen = res_teen["stature"]
            self.assertTrue(st_adult["head_detected"])
            self.assertTrue(st_teen["head_detected"])
            self.assertEqual(st_adult["body_type"], "adult")
            self.assertEqual(st_teen["body_type"], "teen")
            self.assertGreater(st_adult["proportion_scale"], st_teen["proportion_scale"] + 0.10)

            # 组装一张成女三视图，验证 front 测得的 stature_scale 统一同步到 side/back，且 stage_builder 正确传递
            sheet = Image.new("RGBA", (1260, 900), (255, 255, 255, 255))
            ad_im = Image.open(adult_png)
            # 正面有脸，背面用纯暗发覆盖脸部模拟无脸背面
            back_im = ad_im.copy()
            bd = ImageDraw.Draw(back_im)
            bd.ellipse((150, 70, 270, 210), fill=(110, 95, 140, 255))
            sheet.paste(ad_im, (0, 0))
            sheet.paste(ad_im, (420, 0))
            sheet.paste(back_im, (840, 0))
            sheet_p = td_p / "adult_3view.png"
            sheet.save(sheet_p)

            packs_root = td_p / "packs"
            pack_res = rig_turnaround_sheet_to_pack("white_dragon", sheet_p, packs_root=packs_root, mode="hd", bg_tol=12.0)
            self.assertEqual(pack_res["body_type"], "adult")
            self.assertGreater(pack_res["stature_scale"], 1.0)

            resolved_front = resolve_character_pack_pose("white_dragon", "front", pack_dir=str(packs_root / "white_dragon"))
            resolved_back = resolve_character_pack_pose("white_dragon", "back", pack_dir=str(packs_root / "white_dragon"))
            self.assertIsNotNone(resolved_front)
            self.assertIsNotNone(resolved_back)
            assert resolved_front is not None and resolved_back is not None
            self.assertEqual(resolved_front[2]["stature_scale"], resolved_back[2]["stature_scale"])
            self.assertEqual(resolved_front[2]["stature_scale"], pack_res["stature_scale"])

            sc = TimedScene(
                index=0,
                scene_id="stature_stage_test",
                chapter="体格比例舞台注入测试",
                start_sec=0.0,
                end_sec=2.0,
                year="",
                year_sub="",
                transition="crossfade",
                subtitle_style="cinema",
                composition={
                    "actors": [
                        {"character": "white_dragon", "pose": "back", "pack_dir": str(packs_root / "white_dragon"), "height": 740}
                    ]
                },
                params={},
                resolved_cues=[],
            )
            html = build_master_stage_html({"title": "Stature Test"}, [sc], [], 2.0)
            self.assertIn('"stature_scale"', html)
            self.assertIn('"body_type": "adult"', html)


if __name__ == "__main__":
    unittest.main()
