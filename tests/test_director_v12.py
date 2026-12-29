"""Regression coverage for the V12 desk, seekable camera and editorial review."""
import json
import subprocess
import shutil
import unittest
from copy import deepcopy
from unittest.mock import patch

from src.config import BASE_DIR, PRESETS_DIR
from src.engine.director_review import review_project, review_shots
from src.engine.timeline import build_preview_timeline
from src.renderer import browser
from src.renderer.scene_cache import compute_scene_cache_entries


def preset(name="v12_lab"):
    return json.loads((PRESETS_DIR / (name + ".json")).read_text("utf8"))


def stage(doc, index):
    return doc["scenes"][index]["composition"]["atlas_stage"]


class DirectorTests(unittest.TestCase):
    def test_keyword_and_peak(self):
        doc = preset("v11_ai_1000days_epic")
        _, scenes, _ = build_preview_timeline(doc)
        track = scenes[6].composition["atlas_stage"]["track"]
        key = next(k for k in track if k.get("cue") == "Seed")
        self.assertAlmostEqual(key["end"], 104.04, places=3)
        self.assertAlmostEqual(key["end"] - key["start"], .8)
        for shot in review_shots(scenes[6]):
            self.assertFalse(any(k["start"] < shot["time_sec"] < k["end"] for k in track))
        self.assertTrue(any("gpu_16g" in s["reason"] for s in review_shots(scenes[4])))

    def test_word_landing_and_bad_metadata(self):
        doc = preset()
        a = stage(doc, 0)
        a["word_marks"] = [{"text":"光","t":1.2},{"text":"光","t":2.3}]
        k = a["camera_stops"][1]
        k.update(arrive_on={"on_word":"光","occurrence":2}, duration=.7)
        _, scenes, _ = build_preview_timeline(doc)
        stop = scenes[0].composition["atlas_stage"]["track"][1]
        self.assertAlmostEqual(stop["start"], 1.6)
        for change in ({"arrive_on":"隐藏词"}, {"move":"bad"}, {"move":"follow"},
                       {"duration":float("nan")}, {"arrive_on":{"on_word":"光","occurrence":3}}):
            bad = deepcopy(doc)
            stage(bad, 0)["camera_stops"][1].update(change)
            with self.assertRaisesRegex(ValueError, "atlas_stage"):
                build_preview_timeline(bad)

    def test_review_does_not_mutate_and_checks_sources(self):
        doc = preset()
        a = stage(doc, 0)
        a.update(timed_captions=[dict(start=0,end=.3,text="短"),dict(start=.2,end=2,text="长"*42)])
        node = a["nodes"][0]
        node["requires_source"] = True
        original = deepcopy(doc)
        codes = {i["code"] for i in review_project(doc)["issues"]}
        self.assertTrue({"flash","overlap","width","source"} <= codes)
        self.assertEqual(doc, original)
        node.update(source="https://example.org/data", as_of="2026-05-12")
        self.assertNotIn("source", [it["code"] for it in review_project(doc)["issues"]])

    def test_future_nodes_do_not_invalidate_earlier_shots(self):
        doc = preset()
        def keys():
            total, scenes, subs = build_preview_timeline(doc)
            rows = compute_scene_cache_entries(doc, scenes, subs, round(total*60), 60, 1920, 1080, "16:9")
            return [r.cache_key for r in rows]
        before = keys()
        stage(doc, 6)["nodes"][0]["wx"] += 12
        after = keys()
        self.assertEqual(before[:6], after[:6])
        self.assertNotEqual(before[6], after[6])

    def test_review_endpoint_and_letter(self):
        from app import app
        client = app.test_client()
        doc = preset("v11_prompt_journey")
        result = client.post("/api/director-review", json={"project": doc})
        self.assertEqual(result.status_code, 200)
        reasons = [p["reason"] for p in result.get_json()["shots"]]
        self.assertIn("信封", reasons)
        self.assertIn("回信", reasons)
        stage(doc, 1)["camera_stops"][1]["arrive_on"] = "不会出现的词"
        self.assertEqual(client.post("/api/director-review", json={"project": doc}).status_code, 400)

    def test_snapshot_report_filtered(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from src.renderer.snapshot import render_project_snapshots

        async def fake_capture(html, width, height, shots, fps, review_rows):
            self.assertEqual(len(shots), len(review_rows))
            for row in review_rows:
                row["occlusion"] = ["test_prop"]
        with TemporaryDirectory() as folder, patch("src.renderer.snapshot._capture_shots_async", fake_capture):
            snap = render_project_snapshots(preset(), out_dir=Path(folder), scene="2", review=True)
            report = json.loads(Path(snap["review_path"]).read_text(encoding="utf8"))
            self.assertEqual({s["scene_index"] for s in report["shots"]}, {1})
            self.assertEqual({i["code"] for i in report["issues"]}, {"occlusion"})

    def test_static_assets_counted_once(self):
        doc = preset("v11_prompt_journey")
        assets = review_project(doc)["assets"]
        gemini = next(a for a in assets if "gemini_casual_wave" in a["src"])
        self.assertEqual(gemini["scenes"], [8])
        self.assertEqual(gemini["count"], 1)

    def test_lab_prop_validation(self):
        for bad in ({"prop":"none"}, {"duration":0}, {"words":"不是数组"}, {"words":["三个字"]}):
            doc = preset()
            stage(doc, 0)["nodes"][0].update(bad)
            with self.assertRaises(ValueError):
                build_preview_timeline(doc)

    def test_browser_smoke_check_falls_back(self):
        from PIL import Image
        def draw(html, png, w, h, browser_exe, timeout):
            if browser_exe == "edge":
                raise RuntimeError("unavailable")
            Image.new("RGB", (w, h)).save(png)
        with patch.object(browser, "_candidate_browser_paths", return_value=["edge","chrome"]), \
             patch.object(browser.os.path, "isfile", return_value=True), \
             patch.object(browser.shutil, "which", return_value=None), \
             patch.object(browser, "render_html_to_png", side_effect=draw):
            self.assertEqual(browser._working_browser.__wrapped__(), "chrome")

    @unittest.skipUnless(shutil.which("node"), "Node is required for camera checks")
    def test_camera_continuity_and_seek(self):
        script = """
          global.window=global;
          require('./web/stage/core.js');
          require('./web/stage/journey.js');
          require('./web/stage/spatial_atlas.js');
          const assert=require('assert');
          const rotations=[];
          const ctx=new Proxy({globalAlpha:1,rotate:a=>rotations.push(a)},{
            get:(obj,k)=>obj[k]??(()=>{})
          });
          const token={prop:'tokens',paper_story:true,origin:0,span:8,beats:[.4,2.4,4.5]};
          const draw=(t,airborne)=>CineJourney.draw(ctx,()=>[0,0,0,1],token,t,1,{foot(){}},airborne);
          draw(.82,true);
          draw(9,false);
          assert.equal(rotations.length,0);
          draw(1.72,false);
          assert.equal(rotations.length,1);
          for(const move of ['sweep','dive','rebound','follow','orbit']){
            let k={start:0,end:1,cam_x:600,cam_y:300,move};
            if(move==='follow')k.flight={x1:0,y1:0,x2:600,y2:300,arc:60};
            if(move==='orbit')k.pivot=[200,100];
            const track=[{start:0,end:0,cam_x:0,cam_y:0},k];
            const at=t=>CineSpatialAtlas.cameraAt({nodes:[],track},t,1920,1080);
            const middle=at(.5);
            assert(Math.abs(at(1-1e-6).x-600)<.01);
            assert(Math.abs(at(1e-6).x)<.01);
            assert.deepEqual(middle,at(.5));
            assert(Number.isFinite(middle.y));
            if(move==='dive')assert(middle.z<.6);
            if(move==='follow') {
              const project=CineSpatialAtlas.makeProjector(middle,1920,1080);
              const [x,y]=project(...CineJourney.position(k.flight,.5));
              assert(Math.abs(x-960)<1e-6 && Math.abs(y-1080*.495)<1e-6);
            }
          }
        """
        subprocess.run(["node", "-e", script], cwd=BASE_DIR, check=True)
