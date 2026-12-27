"""Polygraph stage integration and real Chromium frame checks."""
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageStat

from src.engine.cover_builder import build_vertical_cover_html
from src.engine.stage_builder import build_master_stage_html, file_to_data_uri
from src.engine.timeline import build_preview_timeline
from src.engine.validator import validate_project
from src.renderer.browser import find_browser_executable, render_html_to_png
from src.renderer.scene_cache import compute_scene_cache_entries

LAYOUTS = ("polygraph_hook", "confidence_gauge", "next_token_trap",
           "memory_blur", "antidote_shield", "lab_outro")


class TestHallucinationLab(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.images = [self.root / f"actor{i}.png" for i in range(4)]
        for i, path in enumerate(self.images):
            size = (60, 40) if i % 2 else (40, 60)
            Image.new("RGB", size, (20*i, 200, 240)).save(path)

        self.stage = dict(layout=LAYOUTS[0], src=str(self.images[0]),
                          guide_src=str(self.images[1]),
                          cast=[dict(src=str(self.images[2]), name="测量员")])
        self.cover = dict(theme="hallucination_poster", cast=[dict(src=str(self.images[3]))])
        self.project = dict(title="测谎仪", audio_mode="beat_sync", bpm=120,
                            scenes=[dict(scene_id="hybrid", beats=4,
                                         composition=dict(hallucination_stage=self.stage))],
                            cover=self.cover)

    def test_validation(self):
        for layout in LAYOUTS:
            self.stage["layout"] = layout
            self.assertEqual([], validate_project(self.project).errors)
        for bad in ("hallucination_poster", None, "unknown"):
            self.stage["layout"] = bad
            self.assertIn("hallucination_stage.layout", str(validate_project(self.project).errors))
        self.stage["layout"] = LAYOUTS[0]
        for path in self.images:
            path.unlink()
        report = validate_project(self.project)
        self.assertCountEqual(report.missing_assets, map(str, self.images))
        for field in ("hallucination_stage.src", "hallucination_stage.guide_src",
                      "hallucination_stage.cast[0].src", "cover.cast[0].src"):
            self.assertIn(field, str(report.errors))

    def test_bundle_and_cache(self):
        duration, scenes, subs = build_preview_timeline(self.project)
        html = build_master_stage_html(self.project, scenes, subs, duration)
        lab = html.index("global.CineHallucinationLab =")
        self.assertLess(html.index("global.CineMythShatter ="), lab)
        self.assertLess(lab, html.index("global.CineHybridEngine ="))

        def key():
            return compute_scene_cache_entries(
                self.project, scenes, subs, 60, 30, 1080, 1920, "9:16")[0].cache_key

        for image in self.images[:3]:
            self.assertIn(file_to_data_uri(image), html)
            before = key()
            Image.new("RGB", (30, 40), "red").save(image)
            self.assertNotEqual(before, key())

    def test_cover(self):
        self.cover.update(title="</script>【测试】", badge="<b>")
        html = build_vertical_cover_html(self.project)
        self.assertIn("CineHallucinationLab.render", html)
        self.assertIn("setViewport(1080,1440,'3:4')", html)
        self.assertIn('"layout": "hallucination_poster"', html)
        self.assertIn(file_to_data_uri(self.images[3]), html)
        self.assertIn(r"\u003c/script>【测试】", html)
        self.assertIn(r"\u003cb>", html)

    def test_chromium_snapshots(self):
        try:
            find_browser_executable()
        except FileNotFoundError:
            self.skipTest("Chromium unavailable")
        scene = self.project["scenes"][0]
        self.project["scenes"] = [
            dict(scene, composition=dict(hallucination_stage=dict(
                self.stage, layout=layout, caption="【核验】"*20, credits=["A", "B"])))
            for layout in LAYOUTS
        ]
        duration, scenes, subs = build_preview_timeline(self.project)
        video = build_master_stage_html(self.project, scenes, subs, duration, aspect="9:16")
        cover = build_vertical_cover_html(self.project)
        # Paint a readiness marker only after all frames render, and remove it
        # on any uncaught error, rejected promise or out-of-bounds text.
        probe = """
        <script>
        let failed = false;
        function fail() {
          failed = true;
          document.getElementById('ready')?.remove();
        }
        addEventListener('error', fail);
        addEventListener('unhandledrejection', fail);
        const proto = CanvasRenderingContext2D.prototype;
        const draw = proto.fillText;
        let labels = 0;
        proto.fillText = function(s,x,y,...rest) {
          labels++;
          if (this.canvas.height === 1920) {
            const m = this.measureText(s);
            for (const a of [x-m.actualBoundingBoxLeft,x+m.actualBoundingBoxRight])
              for (const b of [y-m.actualBoundingBoxAscent,y+m.actualBoundingBoxDescent]) {
                const pt = this.getTransform().transformPoint({x:a,y:b});
                if (pt.x<86.4 || pt.x>993.6 || pt.y<297.6 || pt.y>1497.6) fail();
              }
          }
          return draw.call(this,s,x,y,...rest);
        };
        </script>"""
        check = """
        <script>
        addEventListener('load', async () => {
          if (window.__CINELOOM_CONFIG) {
            await window.__assetsReady;
            for (const scene of __CINELOOM_CONFIG.scenes) {
              for (const p of [0.33,0.8]) {
                labels = 0;
                const t = scene.start + 2*p;
                window.__renderAt(t, Math.round(t*30));
                if (!labels) fail();
              }
            }
            window.__renderAt(0,0);
          }
          if (failed || !labels) return;
          const mark = document.createElement('div');
          mark.id = 'ready';
          mark.style = 'position:fixed;top:0;left:0;width:10px;height:10px;background:#00ff00;z-index:99999';
          document.body.append(mark);
        });
        </script>"""
        for html, height in ((video, 1920), (cover, 1440)):
            with self.subTest(height=height):
                instrumented = html.replace("<script>", probe+"<script>", 1)
                path = self.root / f"{height}.png"
                render_html_to_png(instrumented.replace("</html>", check+"</html>"), path, 1080, height)
                with Image.open(path) as im:
                    self.assertEqual((1080, height), im.size)
                    self.assertEqual((0, 255, 0), im.getpixel((4, 4))[:3])
                    self.assertGreater(ImageStat.Stat(im.convert("L")).stddev[0], 25)
                    colors = im.convert("RGB").resize((54, 96)).getcolors(54*96)
                    self.assertTrue(any(b > 220 and g > 170 and r < 90
                                        for _, (r, g, b) in colors))

    def test_cute_style_snapshots(self):
        try:
            find_browser_executable()
        except FileNotFoundError:
            self.skipTest("Chromium unavailable")
        self.cover["style"] = "cute"
        scene = self.project["scenes"][0]
        self.project["scenes"] = [
            dict(scene, composition=dict(hallucination_stage=dict(
                self.stage, style="cute", layout=layout, caption="【核验】"*16, credits=["A", "B"])))
            for layout in LAYOUTS
        ]
        duration, scenes, subs = build_preview_timeline(self.project)
        video = build_master_stage_html(self.project, scenes, subs, duration, aspect="9:16")
        cover = build_vertical_cover_html(self.project)
        probe = """
        <script>
        let failed = false;
        function fail() { failed = true; document.getElementById('ready')?.remove(); }
        addEventListener('error', fail);
        addEventListener('unhandledrejection', fail);
        const proto = CanvasRenderingContext2D.prototype;
        const draw = proto.fillText;
        let labels = 0;
        proto.fillText = function(s,x,y,...rest) {
          labels++;
          if (this.canvas.height === 1920) {
            const m = this.measureText(s);
            for (const a of [x-m.actualBoundingBoxLeft,x+m.actualBoundingBoxRight])
              for (const b of [y-m.actualBoundingBoxAscent,y+m.actualBoundingBoxDescent]) {
                const pt = this.getTransform().transformPoint({x:a,y:b});
                if (pt.x<86.4 || pt.x>993.6 || pt.y<297.6 || pt.y>1497.6) fail();
              }
          }
          return draw.call(this,s,x,y,...rest);
        };
        </script>"""
        check = """
        <script>
        addEventListener('load', async () => {
          if (window.__CINELOOM_CONFIG) {
            await window.__assetsReady;
            for (const scene of __CINELOOM_CONFIG.scenes) {
              for (const p of [0.33, 0.8]) {
                labels = 0;
                const t = scene.start + 2*p;
                window.__renderAt(t, Math.round(t*30));
                if (!labels) fail();
              }
            }
            window.__renderAt(0,0);
          }
          if (failed || !labels) return;
          const mark = document.createElement('div');
          mark.id = 'ready';
          mark.style = 'position:fixed;top:0;left:0;width:10px;height:10px;background:#00ff00;z-index:99999';
          document.body.append(mark);
        });
        </script>"""
        for html, height in ((video, 1920), (cover, 1440)):
            with self.subTest(style="cute", height=height):
                instrumented = html.replace("<script>", probe+"<script>", 1)
                path = self.root / f"cute_{height}.png"
                render_html_to_png(instrumented.replace("</html>", check+"</html>"), path, 1080, height)
                with Image.open(path) as im:
                    self.assertEqual((1080, height), im.size)
                    self.assertEqual((0, 255, 0), im.getpixel((4, 4))[:3])
                    # Cute pastel background must be bright (high average luminance)
                    self.assertGreater(ImageStat.Stat(im.convert("L")).mean[0], 185)
                    self.assertGreater(ImageStat.Stat(im.convert("L")).stddev[0], 22)
