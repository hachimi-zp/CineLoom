"""Integration checks for the RPG arena boards and standalone poster."""
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from src.engine.cover_builder import build_vertical_cover_html
from src.engine.stage_builder import build_master_stage_html, file_to_data_uri
from src.engine.timeline import build_preview_timeline
from src.engine.validator import validate_project
from src.renderer.browser import find_browser_executable, render_html_to_png
from src.renderer.scene_cache import compute_scene_cache_entries


class TestArenaCards(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.paths = [self.root / f"{i}.png" for i in range(4)]
        for i, path in enumerate(self.paths):
            Image.new("RGB", (120, 80) if i % 2 else (80, 120), (10, 240, 55+i)).save(path)
        hero, card, row, poster = map(str, self.paths)
        self.stage = dict(layout="hero_card", src=hero, cast=[dict(src=card)], rows=[dict(src=row)])
        self.project = dict(title="六维图鉴", audio_mode="beat_sync", bpm=120,
                            cover=dict(theme="arena_poster", cast=[dict(src=poster)]),
                            scenes=[self.scene(self.stage)])

    @staticmethod
    def scene(stage):
        return dict(scene_id="hybrid", beats=6, transition="none", composition=dict(arena_stage=stage))

    def test_validation(self):
        for layout in ("arena_hook", "hero_card", "quick_matrix", "arena_outro"):
            self.stage["layout"] = layout
            self.assertEqual(validate_project(self.project).errors, [])
        for layout in ("arena_poster", "unknown", None):
            self.stage["layout"] = layout
            self.assertIn("arena_stage.layout", str(validate_project(self.project).errors))
        self.stage["layout"] = "arena_hook"
        for path in self.paths:
            path.unlink()
        report = validate_project(self.project)
        self.assertCountEqual(report.missing_assets, map(str, self.paths))
        for key in ("arena_stage.src", "arena_stage.cast[0].src", "arena_stage.rows[0].src",
                    "cover.cast[0].src"):
            self.assertIn(key, str(report.errors))

    def test_inline_and_invalidation(self):
        duration, scenes, subs = build_preview_timeline(self.project)
        html = build_master_stage_html(self.project, scenes, subs, duration)
        self.assertLess(html.index("global.CineArenaCards ="), html.index("global.CineHybridEngine ="))

        def key():
            return compute_scene_cache_entries(
                self.project, scenes, subs, 90, 30, 1080, 1920, "9:16")[0].cache_key

        for path in self.paths[:3]:
            self.assertIn(file_to_data_uri(path), html)
            original = key()
            Image.new("RGB", (40, 45), "blue").save(path)
            self.assertNotEqual(original, key())

    def test_poster_escaping(self):
        self.project["cover"].update(title="</script>【图鉴】", badge="<img>")
        html = build_vertical_cover_html(self.project)
        self.assertIn("CineArenaCards.render", html)
        self.assertIn(file_to_data_uri(self.paths[3]), html)
        self.assertIn(r"\u003c/script>【图鉴】", html)
        self.assertIn(r"\u003cimg>", html)

    def test_chromium_boards(self):
        try:
            find_browser_executable()
        except FileNotFoundError:
            self.skipTest("Chromium unavailable")
        cast = [dict(src=str(path)) for path in self.paths]
        self.project["cover"]["cast"] = cast
        stats = [dict(label=l, value=v) for l, v in zip(
            "编程 写作 推理 多模态 性价比 长文".split(), [98, 95, 92, 82, 78, 96])]
        self.project["scenes"] = [
            self.scene(dict(layout="arena_hook", cast=cast)),
            self.scene(dict(layout="hero_card", **cast[1], stats=stats, avoid_tag="额度偏紧",
                            best_for="最适合：【复杂工程】"*12)),
            self.scene(dict(layout="quick_matrix", rows=[
                dict(**item, need="长文精修"*6, badge="首选") for item in cast])),
            self.scene(dict(layout="arena_outro", credits=["署名"*30, "B"])),
        ]
        duration, scenes, subs = build_preview_timeline(self.project)
        video = build_master_stage_html(self.project, scenes, subs, duration, aspect="9:16")
        # Check unclipped glyph bounds, including highlights and intermediate frames.
        probe = """
        <script>
        let valid = true, count = 0;
        addEventListener('error', () => valid = false);
        const proto = CanvasRenderingContext2D.prototype;
        const originalText = proto.fillText;
        proto.fillText = function(text,x,y,...rest) {
          count++;
          const m = this.measureText(text);
          if (this.canvas.height === 1920) {
            for (const a of [x-m.actualBoundingBoxLeft, x+m.actualBoundingBoxRight])
              for (const b of [y-m.actualBoundingBoxAscent, y+m.actualBoundingBoxDescent]) {
                const q = this.getTransform().transformPoint({x:a,y:b});
                if (q.x<86.4 || q.x>993.6 || q.y<297.6 || q.y>1497.6) valid = false;
              }
          }
          return originalText.call(this,text,x,y,...rest);
        };
        </script>"""
        check = """
        <script>
        addEventListener('load', async () => {
          if (window.__renderAt) {
            await window.__assetsReady;
            const canvas = document.querySelector('canvas');
            __renderAt(0,0);
            const first = canvas.toDataURL();
            for (const scene of __CINELOOM_CONFIG.scenes) {
              for (const p of [0,.16,.41,.81]) {
                count = 0;
                const t = scene.start + p*3;
                __renderAt(t, Math.round(t*30));
                if (!count || getComputedStyle(document.querySelector('#flipClock')).display !== 'none')
                  valid = false;
              }
            }
            __renderAt(0,0);
            if (canvas.toDataURL() !== first) valid = false;
          }
          if (valid && count) {
            const c = document.querySelector('canvas').getContext('2d');
            c.fillStyle = '#ff0055';
            c.fillRect(0,0,12,12);
          }
        });
        </script>"""
        for height, html in [(1920, video), (1440, build_vertical_cover_html(self.project))]:
            with self.subTest(height=height):
                path = self.root / f"{height}.png"
                html = html.replace("<script>", probe+"<script>", 1).replace("</html>", check+"</html>")
                render_html_to_png(html, path, 1080, height)
                with Image.open(path) as im:
                    self.assertEqual(im.size, (1080, height))
                    self.assertEqual(im.getpixel((5, 5))[:3], (255, 0, 85))
                    # Both rows and both orientations have visible artwork at frame zero.
                    for x in (315, 765):
                        for y in ((750, 1200) if height == 1920 else (240, 990)):
                            r, g, b = im.getpixel((x, y))[:3]
                            self.assertTrue(g > 185 and r < 120 and b < 160, (x, y, r, g, b))
