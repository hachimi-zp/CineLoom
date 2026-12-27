"""Shared integration assertions for vertical, full-canvas stages."""
import json
import tempfile
from pathlib import Path

from PIL import Image

from src.config import PRESETS_DIR
from src.engine.cover_builder import build_vertical_cover_html
from src.engine.stage_builder import build_master_stage_html
from src.engine.timeline import build_preview_timeline
from src.engine.validator import validate_project
from src.renderer.browser import find_browser_executable, render_html_to_png
from src.renderer.scene_cache import compute_scene_cache_entries


class PortraitStageChecks:
    bgm = "beat_sync"

    def setUp(self):
        self.project = json.loads((PRESETS_DIR / self.filename).read_text(encoding="utf8"))
        self.boards = [sc["composition"][self.field] for sc in self.project["scenes"]]
        self.cover = self.project["cover"]

    def test_validation(self):
        result = validate_project(self.project)
        self.assertEqual([], result.errors + result.warnings)
        self.assertEqual(self.bgm, self.project["bgm_id"])
        self.assertEqual(self.layouts, [s["layout"] for s in self.boards])
        duration, scenes, _ = build_preview_timeline(self.project)
        self.assertTrue(self.total[0] <= duration <= self.total[1])
        for scene in scenes:
            self.assertTrue(self.span[0] <= scene.end_sec - scene.start_sec <= self.span[1])
        for stage in [self.cover, *self.boards]:
            for obj in [stage, *stage.get("cast", [])]:
                if "src" in obj:
                    self.assertEqual("character_packs/jp_daily", Path(obj["src"]).parent.as_posix())
        self.boards[0].update(layout=self.cover["theme"], cast=[{"src": "missing.png"}])
        self.boards[1]["src"] = "missing.png"
        self.cover["cast"][0]["src"] = "missing.png"
        errors = str(validate_project(self.project).errors)
        for key in (".layout", ".cast[0].src", ".src"):
            self.assertIn(self.field + key, errors)
        self.assertIn("cover.cast[0].src", errors)

    def test_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "portrait.png"
            self.boards[0]["cast"][0]["src"] = self.boards[1]["src"] = str(path)
            duration, scenes, subs = build_preview_timeline(self.project)

            def keys(color):
                Image.new("RGB", (40, 60), color).save(path)
                entries = compute_scene_cache_entries(
                    self.project, scenes, subs, round(duration*30), 30, 1080, 1920, "9:16")
                return [entry.cache_key for entry in entries]

            before, after = keys("red"), keys("blue")
            self.assertNotEqual(before[0], after[0])
            self.assertNotEqual(before[1], after[1])
            self.assertEqual(before[-1], after[-1])

    def test_cover_escaping(self):
        self.cover["title"] = "</script><img>"
        html = build_vertical_cover_html(self.project)
        self.assertIn(self.renderer + ".render", html)
        self.assertIn(r"\u003c/script>\u003cimg>", html)
        self.assertNotIn("</script><img>", html)

    def test_chromium_safe_area(self):
        try:
            browser = find_browser_executable()
        except FileNotFoundError:
            self.skipTest("Chromium unavailable")
        duration, scenes, subs = build_preview_timeline(self.project)
        video = build_master_stage_html(self.project, scenes, subs, duration, aspect="9:16")
        poster = build_vertical_cover_html(self.project)
        probe = """
        <script>
        let safe = true, sawSubtitle = false, painted = '';
        const proto = CanvasRenderingContext2D.prototype, paint = proto.fillText;
        proto.fillText = function(text,x,y,...args) {
          if (this.canvas.width === 1080) {
            painted += text;
            const m = this.measureText(text);
            for (const a of [x-m.actualBoundingBoxLeft, x+m.actualBoundingBoxRight])
              for (const b of [y-m.actualBoundingBoxAscent, y+m.actualBoundingBoxDescent]) {
                const v = this.getTransform().transformPoint({x:a, y:b});
                if (v.x<86.4 || v.x>993.6 || v.y<297.6 ||
                    v.y>Math.min(window.__CINELOOM_CONFIG && "STAGE"==="chat_stage" ? 1344 : 1497.6,this.canvas.height)) safe=false;
              }
          }
          return paint.call(this,text,x,y,...args);
        };
        </script>""".replace("STAGE", self.field)
        check = """
        <script>
        addEventListener('load', async () => {
          if (window.__CINELOOM_CONFIG) {
            await window.__assetsReady;
            for (const scene of __CINELOOM_CONFIG.scenes) {
              for (const p of [0,.1,.35,.56,.8,.999]) {
                const t = scene.start+(scene.end-scene.start)*p;
                painted = '';
                __renderAt(t, Math.round(t*30));
                if (scene.composition.chat_stage) {
                  const el = document.querySelector('#subLine');
                  if (el.textContent) {
                    sawSubtitle = true;
                    const r = el.getBoundingClientRect();
                    if (r.left<86.4 || r.right>993.6 || r.top<1344 || r.bottom>1497.6) return;
                  }
                }
                if (!painted.includes(scene.composition.FIELD.title) ||
                    getComputedStyle(document.querySelector('#flipClock')).display !== 'none') return;
              }
            }
            if ("FIELD" === "chat_stage" && !sawSubtitle) return;
            if (!painted.includes('关注我 · 下一幕继续')) return;
          } else if (!painted.includes(POSTER_TITLE)) return;
          if (!safe) return;
          const mark = document.createElement('div');
          mark.style = 'position:fixed;left:0;top:0;width:8px;height:8px;background:lime;z-index:9999';
          document.body.append(mark);
        });
        </script>""".replace("FIELD", self.field).replace("POSTER_TITLE", json.dumps(self.cover["title"]))
        for height, html in [(1920, video), (1440, poster)]:
            with self.subTest(height=height), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "probe.png"
                page = html.replace("<script>", probe+"<script>", 1).replace("</html>", check+"</html>")
                render_html_to_png(page, path, 1080, height, browser)
                with Image.open(path) as image:
                    self.assertEqual((0, 255, 0), image.getpixel((3, 3))[:3])
