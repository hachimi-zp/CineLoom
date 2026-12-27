"""Chinese Room assets, timing, poster serialization and browser geometry."""
import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageStat

from src.config import PRESETS_DIR
from src.engine.cover_builder import build_vertical_cover_html
from src.engine.stage_builder import build_master_stage_html, file_to_data_uri
from src.engine.timeline import build_preview_timeline
from src.engine.validator import validate_project
from src.renderer.browser import find_browser_executable, render_html_to_png
from src.renderer.scene_cache import compute_scene_cache_entries


class TestChineseRoom(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.project = json.loads((PRESETS_DIR / "chinese_room.json").read_text(encoding="utf8"))
        self.stage = self.project["scenes"][0]["composition"]["room_stage"]
        self.cover = self.project["cover"]

    def test_timing_and_validation(self):
        self.assertEqual([], validate_project(self.project).errors)
        duration, scenes, _ = build_preview_timeline(self.project)
        self.assertEqual(38, duration)
        self.assertEqual(3, duration - scenes[-1].start_sec)
        self.stage.update(layout="chinese_room_poster", cast=[{"src": "missing_cast.png"}])
        self.cover.update(bg_src="missing_cover.png", cast=[{"src": "missing_girl.png"}])
        fields = ("bg_src", "outside_src", "inside_src", "guide_src", "src")
        self.stage.update({k: f"missing_{k}.png" for k in fields})
        report = validate_project(self.project)
        for field in (*fields, "layout", "cast[0].src"):
            self.assertIn("room_stage." + field, str(report.errors))
        self.assertIn("cover.bg_src", str(report.errors))
        self.assertIn("cover.cast[0].src", str(report.errors))

    def test_assets_and_cache(self):
        self.project["scenes"] = self.project["scenes"][:1]
        images = []
        for i, field in enumerate(("bg_src", "outside_src", "inside_src", "guide_src", "src", "cast")):
            path = self.root / f"{field}.png"
            Image.new("RGB", (42, 70), (20*i, 85, 50)).save(path)
            images.append(path)
            self.stage[field] = [{"src": str(path)}] if field == "cast" else str(path)
        duration, scenes, subs = build_preview_timeline(self.project)
        html = build_master_stage_html(self.project, scenes, subs, duration)

        def key():
            return compute_scene_cache_entries(
                self.project, scenes, subs, 150, 30, 1080, 1920, "9:16")[0].cache_key

        for path in images:
            self.assertIn(file_to_data_uri(path), html)
            old = key()
            Image.new("RGB", (40, 60), "red").save(path)
            self.assertNotEqual(old, key(), path.name)

    def test_cover_escaping(self):
        bg = self.root / "door.png"
        Image.new("RGB", (100, 70), "brown").save(bg)
        self.cover.update(bg_src=str(bg), title="</script>【问】", badge="<img>")
        html = build_vertical_cover_html(self.project)
        self.assertIn("CineChineseRoom.render", html)
        self.assertIn(file_to_data_uri(bg), html)
        self.assertIn(r"\u003c/script>【问】", html)
        self.assertIn(r"\u003cimg>", html)
        self.assertNotIn("</script>【问】", html)

    def test_chromium(self):
        try:
            browser = find_browser_executable()
        except FileNotFoundError:
            self.skipTest("Chromium unavailable")
        # Exercise the narrowest card variant, long text, and optional illustration.
        bg = self.root / "walnut.png"
        Image.new("RGB", (40, 70), "#402311").save(bg)
        self.cover["bg_src"] = self.stage["bg_src"] = str(bg)
        mirror = self.project["scenes"][3]["composition"]["room_stage"]
        mirror.update(cast=self.stage["cast"], caption="一间【中文屋】" * 12)
        duration, scenes, subs = build_preview_timeline(self.project)
        video = build_master_stage_html(self.project, scenes, subs, duration, aspect="9:16")
        poster = build_vertical_cover_html(self.project)
        # Transform glyph ink bounds back to device pixels, including flip and fit scales.
        probe = """
        <script>
        let validRoom = true, glyphs = [];
        const protoRoom = CanvasRenderingContext2D.prototype;
        const originalText = protoRoom.fillText;
        protoRoom.fillText = function(text,x,y,...args) {
          glyphs.push(text);
          const m = this.measureText(text);
          if (this.canvas.height === 1920) {
            for (const a of [x-m.actualBoundingBoxLeft,x+m.actualBoundingBoxRight])
              for (const b of [y-m.actualBoundingBoxAscent,y+m.actualBoundingBoxDescent]) {
                const v = this.getTransform().transformPoint({x:a,y:b});
                if (v.x<86.4 || v.x>993.6 || v.y<297.6 || v.y>1497.6) validRoom=false;
              }
          }
          return originalText.call(this,text,x,y,...args);
        };
        </script>"""
        check = """
        <script>
        addEventListener('load', async () => {
          if (window.__CINELOOM_CONFIG) {
            await window.__assetsReady;
            for (const scene of __CINELOOM_CONFIG.scenes) {
              for (const p of [0,.25,.45,.68,.92]) {
                const t = scene.start+(scene.end-scene.start)*p;
                glyphs = [];
                __renderAt(t, Math.round(t*30));
                if (!glyphs.length || getComputedStyle(document.querySelector('#flipClock')).display !== 'none') return;
                if (scene.index===1 && !glyphs.join('').includes(p<.49?'今天开心吗':'今天阳光很好')) return;
              }
            }
            __renderAt(0,0);
          } else if (!glyphs.join('').includes('你懂我吗')) return;
          if (!validRoom || !glyphs.join('').includes('中文屋')) return;
          const marker = document.createElement('div');
          marker.style = 'position:fixed;inset:0 auto auto 0;width:8px;height:8px;background:lime;z-index:99999';
          document.body.append(marker);
        });
        </script>"""
        for height, html in ((1920, video), (1440, poster)):
            with self.subTest(height=height):
                instrumented = html.replace("<script>", probe+"<script>", 1)
                path = self.root / f"{height}.png"
                render_html_to_png(instrumented.replace("</html>", check+"</html>"),
                                   path, 1080, height, browser)
                with Image.open(path) as im:
                    self.assertEqual((1080, height), im.size)
                    self.assertEqual((0, 255, 0), im.getpixel((3, 3))[:3])
                    self.assertGreater(ImageStat.Stat(im.convert("L")).stddev[0], 20)

    def test_dynamic_layouts_symbol_stream_and_focus_card(self):
        try:
            browser = find_browser_executable()
        except FileNotFoundError:
            self.skipTest("Chromium unavailable")
        bg = self.root / "walnut.png"
        actor = self.root / "actor.png"
        Image.new("RGB", (40, 70), "#402311").save(bg)
        Image.new("RGB", (40, 70), "#4488cc").save(actor)
        extra_project = dict(
            title="中文屋动态分镜",
            audio_mode="beat_sync",
            bpm=120,
            scenes=[
                dict(scene_id="hybrid", beats=4, composition=dict(room_stage=dict(
                    layout="symbol_stream", bg_src=str(bg), guide_src=str(actor),
                    headline="在他眼里，汉字只是【一堆形状】",
                    sub="笔画拆解 → 匹配编号 → 吐出纸条",
                    caption="没有任何语义，只有【纯粹符号映射】",
                ))),
                dict(scene_id="hybrid", beats=4, composition=dict(room_stage=dict(
                    layout="focus_card", tone="warm", bg_src=str(bg), guide_src=str(actor),
                    title="约翰·塞尔 (1980)", quote="语法永远不等于语义\n查字典的人不懂中文",
                    caption="【1980 哲学断言】形式永远不是理解",
                ))),
                dict(scene_id="hybrid", beats=4, composition=dict(room_stage=dict(
                    layout="focus_card", tone="cool", bg_src=str(bg), guide_src=str(actor),
                    title="现代大模型 (2026)", quote="当规则书扩展到万亿参数\n『理解』本身是不是一种涌现？",
                    caption="【2026 反问】量变是否引发了质变？",
                ))),
            ],
        )
        self.assertEqual([], validate_project(extra_project).errors)
        duration, scenes, subs = build_preview_timeline(extra_project)
        video = build_master_stage_html(extra_project, scenes, subs, duration, aspect="9:16")
        probe = """
        <script>
        let validRoom = true, glyphs = [];
        const protoRoom = CanvasRenderingContext2D.prototype;
        const originalText = protoRoom.fillText;
        protoRoom.fillText = function(text,x,y,...args) {
          glyphs.push(text);
          const m = this.measureText(text);
          if (this.canvas.height === 1920) {
            for (const a of [x-m.actualBoundingBoxLeft,x+m.actualBoundingBoxRight])
              for (const b of [y-m.actualBoundingBoxAscent,y+m.actualBoundingBoxDescent]) {
                const v = this.getTransform().transformPoint({x:a,y:b});
                if (v.x<86.4 || v.x>993.6 || v.y<297.6 || v.y>1497.6) validRoom=false;
              }
          }
          return originalText.call(this,text,x,y,...args);
        };
        </script>"""
        check = """
        <script>
        addEventListener('load', async () => {
          await window.__assetsReady;
          for (const scene of __CINELOOM_CONFIG.scenes) {
            for (const p of [0.1, 0.5, 0.9]) {
              const t = scene.start + (scene.end - scene.start) * p;
              glyphs = [];
              __renderAt(t, Math.round(t * 30));
              if (!glyphs.length) return;
            }
          }
          if (!validRoom) return;
          const marker = document.createElement('div');
          marker.style = 'position:fixed;inset:0 auto auto 0;width:8px;height:8px;background:lime;z-index:99999';
          document.body.append(marker);
        });
        </script>"""
        path = self.root / "dynamic_room.png"
        render_html_to_png(
            video.replace("<script>", probe + "<script>", 1).replace("</html>", check + "</html>"),
            path, 1080, 1920, browser,
        )
        with Image.open(path) as im:
            self.assertEqual((0, 255, 0), im.getpixel((3, 3))[:3])
            self.assertGreater(ImageStat.Stat(im.convert("L")).stddev[0], 20)

