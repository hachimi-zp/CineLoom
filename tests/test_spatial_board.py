import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from src.config import PRESETS_DIR
from src.engine.cover_builder import build_vertical_cover_html
from src.engine.stage_builder import build_master_stage_html
from src.engine.timeline import build_preview_timeline
from src.engine.validator import validate_project
from src.renderer.browser import render_html_to_png


class SpatialBoard(unittest.TestCase):
    def setUp(self):
        self.project = json.loads((PRESETS_DIR / "spatial_board_demo.json").read_text(encoding="utf8"))

    def test_seekable_world(self):
        self.assertEqual(validate_project(self.project).errors, [])
        duration, scenes, _ = build_preview_timeline(self.project)
        self.assertEqual(duration, 32)
        first, last = [sc.composition["spatial_board"] for sc in (scenes[0], scenes[-1])]
        self.assertIs(first["track"], last["track"])
        self.assertIs(first["nodes"], last["nodes"])
        self.assertEqual(len(first["track"]), 9)
        self.assertEqual(sum(n["kind"] == "character_standee" for n in first["nodes"]), 2)
        self.assertTrue(all(sc.transition == "none" for sc in scenes[1:]))
        self.assertNotIn("track", self.project["scenes"][0]["composition"]["spatial_board"])

    def test_invalid_and_cover(self):
        b = self.project["scenes"][0]["composition"]["spatial_board"]
        b["focus_node"] = "missing"
        self.assertTrue(validate_project(self.project).errors)
        b["focus_node"] = "p0"
        b["nodes"][0]["w"] = -1
        self.assertTrue(validate_project(self.project).errors)
        self.project["cover"]["title"] = "</script><img>"
        html = build_vertical_cover_html(self.project)
        self.assertIn("CineSpatialBoard.render", html)
        self.assertNotIn("</script><img>", html)

    def test_chromium_focus_bounds_and_continuity(self):
        duration, scenes, subs = build_preview_timeline(self.project)
        probe = """
        <script>
        addEventListener('load', async () => {
          await window.__assetsReady;
          const {scenes,width:w,height:h}=__CINELOOM_CONFIG;
          let previous;
          for(const scene of scenes) {
            const board=scene.composition.spatial_board;
            const cam=t=>CineSpatialBoard.camera(board,t,w,h);
            if(previous){
              const left=CineSpatialBoard.camera(previous,scene.start-1e-7,w,h);
              const right=cam(scene.start);
              if(Object.keys(left).some(key=>Math.abs(left[key]-right[key])>1e-4))return;
            }
            previous=board;
            for(const t of [scene.start+2,scene.end-.01]) {
              __renderShutterAt(t,Math.round(t*60),0);
              const k=board.track.filter(k=>k.start<=t).at(-1);
              if(t<k.end)continue;
              for(const id of [].concat(k.focus_node)) {
                const box=__spatialBounds.find(b=>b.id===id);
                if(!box || box.points.some(([x,y])=>x<.08*w || x>.92*w || y<.155*h || y>.78*h))return;
              }
            }
          }
          document.body.innerHTML='<div style="position:fixed;inset:0;background:#00ff00"></div>';
        });
        </script>
        """
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"check.png"
            html = build_master_stage_html(self.project, scenes, subs, duration, fps=60, aspect="9:16")
            render_html_to_png(html.replace("</body>", probe+"</body>"), path, 1080, 1920)
            with Image.open(path) as frame:
                self.assertEqual(frame.getpixel((540, 960))[:3], (0, 255, 0))
