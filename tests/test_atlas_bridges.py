"""The original and experimental desk must share timecodes, not mutable state."""
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from src.engine.spatial_atlas import compile_bridge
from src.engine.timeline import build_preview_timeline
from src.renderer import video
from tools.render_range import frame_span


ROOT = Path(__file__).resolve().parents[1]


def project(stem="reloj_46_motion"):
    return json.loads((ROOT / "presets" / (stem+".json")).read_text("utf8"))


class AtlasBridgesTest(unittest.TestCase):
    def test_motion_variant(self):
        duration, scenes, _ = build_preview_timeline(project())
        old_duration, old_scenes, _ = build_preview_timeline(project("reloj_46"))
        self.assertEqual(duration, old_duration)
        atlas = scenes[0].composition["atlas_stage"]
        old = old_scenes[0].composition["atlas_stage"]
        self.assertEqual([{k: v for k, v in s.items() if k != "bridge"} for s in atlas["track"]],
                         old["track"])
        moves = {s["bridge"]["kind"]: s["bridge"] for s in atlas["track"] if "bridge" in s}
        self.assertEqual(set(moves), {"whip", "wipe", "rack", "pullback", "through", "match"})
        self.assertEqual(moves["through"]["from"], [1824, 4181])
        self.assertEqual(moves["through"]["to"], [3210, 4670])
        self.assertEqual(next(n["study_sheet"]["start"] for n in atlas["nodes"] if "study_sheet" in n), 3.43)

    def test_bad_marks(self):
        nodes = [dict(id="n", kind="card", wx=1, wy=2, wz=0, w=40, h=25, enter=0, leave=3)]
        spec = {"kind": "match", "from": ["n", 10, 20], "to": ["n", 0, 0]}
        for change in ({"from": ["n", -1, 0]}, {"to": ["none", 0, 0]}, {"kind": "bad"},
                       {"cut": 1}, {"from": ["n", 2, float("nan")]}, {"to": None}):
            with self.assertRaises(ValueError):
                compile_bridge({**spec, **change}, nodes, 1, 2)
        with self.assertRaises(ValueError):
            compile_bridge(spec, nodes, 1, 4)

    def test_projection_and_random_seek(self):
        subprocess.run(["node", "-e", """
          global.window=global;
          require('./web/stage/core.js');
          require('./web/stage/spatial_atlas.js');
          const assert=require('node:assert/strict');
          const {cameraAt,makeProjector}=CineSpatialAtlas;
          const start={start:0,end:0,cam_x:-50,cam_y:80,zoom:1.3};
          const stop={start:1,end:2,cam_x:200,cam_y:120,zoom:.8};
          for(const [w,h] of [[1080,1920],[1920,1080]]) {
            for(const kind of ['through','match','rack','whip','wipe','pullback']) {
              const bridge={kind,cut:.42,from:[50,36],to:[120,85]};
              const sample=t=>cameraAt({nodes:[],track:[start,{...stop,bridge}]},t,w,h);
              const mid=sample(1.42);
              for(const t of [1,2])assert.deepEqual(sample(t),cameraAt({nodes:[],track:[start,stop]},t,w,h));
              assert.deepEqual(mid,sample(1.42));
              if(kind==='through'||kind==='match'){
                const {outgoing,incoming}=mid.reveal;
                const a=makeProjector(outgoing,w,h)(...bridge.from);
                const b=makeProjector(incoming,w,h)(...bridge.to);
                assert.deepEqual(a.slice(0,2),b.slice(0,2));
                assert.equal(a[0],w/2);
              }
            }
          }
        """], cwd=ROOT, check=True)

    def test_scan_lens_timing_and_bounds(self):
        p = project()
        board = p["scenes"][0]["composition"]["atlas_stage"]
        page = board["nodes"][2]
        del page["study_sheet"], page["folio"]
        page.update(src=board["nodes"][1]["src"],
                    paper_marks=[dict(t=3.5, duration=.7, rect=[50, 75, 460, 70]),
                                 dict(t=4.2, duration=.7, rect=[50, 175, 460, 70])])
        def compiled():
            return build_preview_timeline(p)[1][0].composition["atlas_stage"]["nodes"][2]
        self.assertEqual(compiled()["paper_marks"][0]["end"], 4.2)
        for change in [dict(t=4.1), dict(rect=[30, 30, 999, 50]), dict(duration=0)]:
            copy = dict(page["paper_marks"][1])
            page["paper_marks"][1].update(change)
            with self.assertRaisesRegex(ValueError, "paper_marks"):
                compiled()
            page["paper_marks"][1] = copy

    def test_frame_span_and_short_clip(self):
        self.assertEqual(frame_span(18, 22.8, 46.25, 60), (1080, 1368))
        self.assertEqual(frame_span(.017, .05, 1, 60), (2, 3))
        for a, b in [(-1, 1), (.01, .011), (2, 1), (0, 3)]:
            with self.assertRaises(ValueError):
                frame_span(a, b, 2, 60)
        with patch.object(video, "_render_parallel_sync") as render:
            video.render_stage_to_mp4("", .2, None, None, Path("x.mp4"), fps=60, frame_offset=121)
        self.assertEqual(render.call_args.kwargs["total_frames"], 12)
        self.assertEqual(render.call_args.kwargs["frame_offset"], 121)
