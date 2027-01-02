"""V16 P0-B. Exercise authored JSON through the same clock and canvas as export."""
import asyncio
import base64
import json
import shutil
import subprocess
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from PIL import Image

from src.audio.micro_sfx import collect_events
from src.config import BASE_DIR
from src.engine.director_review import review_project
from src.engine.growth import manifest
from src.engine.stage_builder import build_master_stage_html, detect_required_stage_files
from src.engine.timeline import build_preview_timeline
from src.renderer.browser import find_browser_executable
from src.renderer.scene_cache import compute_scene_cache_entries
from src.renderer.video import _browser_session


def scene(nodes, **atlas):
    return dict(duration_sec=8, transition="none", composition=dict(atlas_stage=dict(nodes=nodes, **atlas)))


def mark(kind="circle", **kw):
    return dict(type=kind, rect=[32, 44, 125, 40], **kw)


def chart():
    return dict(id="data", kind="morph_chart", title="示例", present=True, illustrative=True,
                items=[dict(id="a", label="甲"), dict(id="b", label="乙", color="#088877")],
                steps=[dict(t=0, mode="bar", values=[3, 5]),
                       dict(t=2, mode="stacked", values=[3, 5]),
                       dict(t=4, mode="line", values=[6, 4], highlight="a"),
                       dict(t=6, mode="compare", values=[8, 9], values_b=[3, 5], highlight=0)])


def compiled(node, **atlas):
    project = dict(scenes=[scene([node], **atlas)])
    return build_preview_timeline(project)[1][0].composition["atlas_stage"]["nodes"][0]


class LivingCards(unittest.TestCase):
    def test_marks_and_clock_sources(self):
        cues = [dict(t=.25), dict(at=.25), dict(on_line=1), dict(on_keyword="答案"),
                dict(on_word="词"), dict(at_marker="peak", offset=-.25)]
        kinds = ["highlight", "circle", "underline", "strike", "bracket", "circle"]
        marks = [mark(k, **cue) for k, cue in zip(kinds, cues)]
        marks[-1].update(end_at={"at_marker": "exit"}, fade_out=.2, width=3, seed=41)
        atlas = dict(markers=dict(peak=6, exit=7), word_marks=[dict(text="词", t=5)],
                     timed_captions=[dict(start=1, end=2, text="开头"), dict(start=3, end=4, text="答案")])
        expected = [.25, 2, 3, 3, 5, 5.75]
        for kind in ["card", "model_card", "chart_card", "radar_card", "morph_chart"]:
            node = chart() if kind == "morph_chart" else dict(id="paper", kind=kind)
            node["ink_marks"] = marks
            doc = dict(scenes=[scene([], world="intro"), scene([node], **atlas)])
            original = deepcopy(doc)
            actual = build_preview_timeline(doc)[1][1].composition["atlas_stage"]["nodes"][0]["ink_marks"]
            self.assertEqual([m["start"]-8 for m in actual], expected)
            self.assertAlmostEqual(actual[0]["end"], 8.67)
            self.assertEqual(actual[-1]["end_at"], 15)
            self.assertEqual(doc, original)
        for cue, start in zip(cues, expected):
            node = chart()
            node["steps"] = [dict(mode="bar", values=[1, 2], **cue)]
            self.assertEqual(compiled(node, **atlas)["steps"][0]["start"], start)

    def test_reject_bad_ink(self):
        for change in (dict(type="scribble"), dict(rect=[1, 2]), dict(rect=[1, -1, 2, 3]),
                       dict(rect=[0, 0, 481, 50]), dict(rect=[0, 0, 1, 0]), dict(rect=[0, 0, True, 3]),
                       dict(at_marker="bad"), dict(t=-1), dict(t=7.9), dict(t=float("inf")),
                       dict(width=0), dict(seed=1.2), dict(side="up"), dict(duration=0),
                       dict(duration=float("nan")), dict(end_at=.2), dict(end_at=1, fade_out=2)):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "^atlas_stage"):
                compiled(dict(id="p", ink_marks=[{**mark(), **change}]))
        with self.assertRaisesRegex(ValueError, "^atlas_stage"):
            compiled(dict(id="v", kind="voxel_stack", ink_marks=[mark()]))

    def test_legacy_and_styled_paper(self):
        cue = dict(rect=[0, 0, 120, 80], t=1)
        page = dict(id="p", src="scan.png", paper_marks=[cue])
        self.assertEqual(compiled(page)["paper_marks"], [dict(rect=cue["rect"], start=1, end=2.2)])
        for kind in ("highlight", "circle", "bracket", "strike", "underline"):
            cue.update(mark_style=kind, color="#008877")
            result = compiled(page)["paper_marks"][0]
            self.assertEqual((result["mark_style"], result["color"]), (kind, "#008877"))
        cue["mark_style"] = "unknown"
        with self.assertRaisesRegex(ValueError, "^atlas_stage"):
            compiled(page)

    def test_study_sheet_and_empty_ink(self):
        sheet = dict(subject="S", title="T", question="Q", formula="F", condition="C",
                     coordinate="Y", value="V", axis="A", x=.5)
        node = compiled(dict(id="study", study_sheet=sheet, ink_marks=[mark("bracket", side="both")]))
        self.assertEqual(node["ink_marks"][0]["side"], "both")
        doc = dict(scenes=[scene([dict(id="plain", ink_marks=[])])])
        files = detect_required_stage_files(doc, build_preview_timeline(doc)[1])
        self.assertNotIn("ink_marks.js", files)
        self.assertNotIn("morph_chart.js", files)

    def test_chart_clock_read_and_bundle(self):
        node = chart()
        node["steps"][2] = dict(mode="line", at_marker="turn", offset=.2, values=[2, 3])
        doc = dict(scenes=[scene([dict(**node, ink_marks=[mark()])], markers={"turn": 4},
                                 actions=[dict(type="read", target="data", t=5)])])
        original = deepcopy(doc)
        scenes = build_preview_timeline(doc)[1]
        stages = detect_required_stage_files(doc, scenes)
        self.assertIn("morph_chart.js", stages)
        self.assertIn("ink_marks.js", stages)
        steps = scenes[0].composition["atlas_stage"]["nodes"][0]["steps"]
        self.assertEqual([s["start"] for s in steps], [0, 2, 4.2, 6])
        self.assertEqual(steps[0]["ease"], "56/78")
        self.assertAlmostEqual(steps[2]["end"], 4.92)
        self.assertEqual(doc, original)

    def test_invalid_chart(self):
        for change in (dict(items=[]), dict(items=chart()["items"][:1]), dict(steps=[]),
                       dict(items=chart()["items"]*2), dict(items=[dict(id=str(i), label="x") for i in range(9)])):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "^atlas_stage"):
                compiled({**chart(), **change})
        for change in (dict(mode="pie"), dict(values=[3]), dict(values=[True, 4]),
                       dict(values=[float("nan"), 3]), dict(mode="compare"), dict(mode="compare", values_b=[0]),
                       dict(t=.5), dict(t=6), dict(t=7.9), dict(duration=-1), dict(max_value=0),
                       dict(highlight="missing"), dict(highlight=2)):
            node = chart()
            node["steps"][1].update(change)
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "^atlas_stage"):
                compiled(node)

    def test_shared_factual_gate(self):
        url = "https://example.org/data"
        for metadata, missing in [({}, True), (dict(source=url), True),
                                  (dict(source=" ", as_of="2026-12-31"), True),
                                  (dict(source=url, as_of="2026-02-30"), True),
                                  (dict(source=url, as_of="2026-12-31"), False),
                                  (dict(illustrative=True), False)]:
            node = chart()
            node.pop("illustrative")
            node.update(metadata)
            doc = dict(scenes=[scene([node])])
            dur, scenes, subs = build_preview_timeline(doc)
            flags = review_project(doc, scenes=scenes)["issues"]
            self.assertEqual(any(f["code"] == "source" for f in flags), missing)
            growth = manifest(doc, scenes, subs, dur)
            self.assertEqual(growth["atlas_review"]["check_chart_sources"], ["data"] if missing else [])

    def test_explicit_foley(self):
        node = dict(id="paper", ink_marks=[mark(t=1, sfx="paper_slide", sfx_gain=.6), mark(t=2)])
        doc = dict(scenes=[scene([node])], micro_sfx_mode="transitions_only")
        _, scenes, subs = build_preview_timeline(doc)
        self.assertEqual(collect_events(scenes, subs, doc), [])
        for target in (doc, doc["scenes"][0]):
            target["explicit_foley"] = True
            self.assertEqual(collect_events(scenes, subs, doc), [(1., "paper_slide", .14)])
            del target["explicit_foley"]

    def test_future_isolation_and_past_plateaus(self):
        node = chart()
        node["ink_marks"] = [mark(t=4), mark(t=6, end_at=7)]
        doc = dict(scenes=[scene([]), scene([node]), scene([])])
        def keys():
            dur, scenes, subs = build_preview_timeline(doc)
            return [e.cache_key for e in compute_scene_cache_entries(
                doc, scenes, subs, int(dur*60), 60, 1080, 1920, "9:16")]
        before = keys()
        original_marks = node.pop("ink_marks")
        self.assertEqual(keys()[0], before[0])
        node["ink_marks"] = original_marks
        node["steps"][1]["values"][0] += 1
        self.assertEqual(keys()[0], before[0])
        self.assertNotEqual(keys()[1], before[1])
        before = keys()
        node["ink_marks"][0]["color"] = "#abcdef"
        self.assertEqual(keys()[0], before[0])
        self.assertNotEqual(keys()[1], before[1])
        self.assertNotEqual(keys()[2], before[2])
        before = keys()
        node["ink_marks"][0]["t"] += .1
        node["ink_marks"][1]["seed"] = 8
        self.assertEqual(keys()[2], before[2])

    @unittest.skipUnless(shutil.which("node"), "Node required")
    def test_all_mode_pairs_and_stroke_paths(self):
        node = compiled(dict(**chart(), ink_marks=[mark(t=1, end_at=3.8, fade_out=.3)]))
        script = """
        global.window=global;
        const assert=require('node:assert/strict');
        for (const name of ['core','ink_marks','morph_chart','study_sheet','spatial_atlas'])
          require('./web/stage/'+name+'.js');
        const n=JSON.parse(require('fs').readFileSync(0,'utf8')), atlas={nodes:[n]};
        for (const [t,moving] of [[1.1,true],[1.7,false],[2.1,true],[3.1,false],[3.6,true],[3.9,false]])
          assert.equal(CineSpatialAtlas.moving(atlas,t),moving);
        Math.random=()=>{throw Error('unseeded path')};
        for (const a of n.steps) for (const b of n.steps) {
          const chart={...n,steps:[{...a,start:0,end:1},{...b,start:2,end:3}]};
          const mid=CineMorphChart.state(chart,2.4);
          assert(mid.u>0 && mid.u<1);
          const first=CineMorphChart.layout(n,a), last=CineMorphChart.layout(n,b);
          mid.items.forEach((pair,i)=>pair.forEach((g,j)=>{
            for (const key of Object.keys(g))
              assert.equal(g[key],CineCore.lerp(first[i][j][key],last[i][j][key],mid.u));
          }));
          for (const t of [0.3, 2.2, 2.49, 2.51, 2.95, 3.0]) {
            const labels=CineMorphChart.displayLabels(CineMorphChart.state(chart,t));
            const pcts=labels.filter(l=>l.primary.endsWith('%')).map(l=>Number(l.primary.slice(0,-1)));
            assert(labels.every(l=>!l.primary.includes('.') && !l.secondary.includes('.')), 'integer readout expected');
            if (pcts.length) {
              assert.equal(pcts.length, labels.length);
              assert.equal(pcts.reduce((x,y)=>x+y, 0), 100);
            }
          }
        }
        assert.deepEqual(CineMorphChart.allocatePercentages([1,1,1]), [34,33,33]);
        assert.deepEqual(CineMorphChart.allocatePercentages([36,60,96,48]), [15,25,40,20]);
        assert.deepEqual(CineMorphChart.allocatePercentages([0,0]), [0,0]);
        const fracChart={...n,steps:[{mode:'bar',values:[1.5,2.3],start:0,end:1}]};
        assert.deepEqual(CineMorphChart.displayLabels(CineMorphChart.state(fracChart,1)).map(l=>l.primary), ['1.5','2.3']);
        function trace(seed) {
          const ops=[];
          const c=new Proxy({globalAlpha:1},{get:(o,k)=>o[k] ?? ((...xs)=>ops.push([k,...xs]))});
          for (const type of ['circle','highlight','bracket','underline','strike'])
            CineInkMarks.stroke(c,n,0,{...n.ink_marks[0],type,seed},.83);
          return JSON.stringify(ops);
        }
        const original=trace(4);
        assert.notEqual(original,trace(5));
        assert.equal(original,trace(4));
        const cue={start:0,end:2,rect:[80,50,100,40]};
        const paper={id:'p',w:480,h:300,paper_marks:[cue]};
        const ellipses=[], scales=[];
        const ctx=new Proxy({globalAlpha:1,ellipse:(...args)=>ellipses.push(args),
          scale:(...args)=>scales.push(args)}, {get:(o,k)=>o[k] ?? (()=>{})});
        CinePaperMarks(ctx,paper,paper,2);
        assert.deepEqual(ellipses,[[130,70,100*.49,40*.47,0,-.25,-.25+6.43]]);
        assert.equal(ctx.strokeStyle,'#df482e');
        cue.mark_style='highlight';
        for(const t of [1,3]) CinePaperMarks(ctx,paper,paper,t);
        assert.deepEqual(scales,[[2,2],[1,1]]);
        assert.equal(ellipses.length,1);
        """
        subprocess.run(["node", "-e", script], cwd=BASE_DIR, check=True, input=json.dumps(node), text=True)

    def test_chromium_random_access(self):
        try:
            browser = find_browser_executable()
        except FileNotFoundError:
            self.skipTest("Chromium required")
        with tempfile.TemporaryDirectory() as tmp:
            image = Path(tmp)/"scan.png"
            Image.new("RGB", (480, 300), "#dfecef").save(image)
            page = dict(id="page", src=str(image), present=True, wy=-180,
                        paper_marks=[dict(t=1, duration=2, rect=[48, 30, 140, 70], mark_style="highlight")],
                        ink_marks=[mark(t=1.6), mark("underline", t=2.1), mark("strike", t=3),
                                   mark("bracket", t=4, side="both", note="note")])
            data = dict(**chart(), wy=250, ink_marks=[mark("circle", t=5)])
            doc = dict(scenes=[scene([page, data], tilt_x_deg=8, yaw_deg=0)], shutter_angle=180,
                       shutter_samples=4, post_fx=False)
            dur, scenes, subs = build_preview_timeline(doc)
            html = build_master_stage_html(doc, scenes, subs, dur, 60, "9:16")

            async def check(cdp):
                seen = {}
                for t in (.8, 1.8, 2.4, 4.3, 6.3, 7.5, 2.4, 1.8, .8):
                    expression = f"""(() => {{
                        __renderShutterAt({t},{round(t*60)},180,4);
                        return [__lastShutterSamples, document.getElementById('bgCanvas').toDataURL()];
                    }})()"""
                    res = await cdp("Runtime.evaluate", dict(expression=expression, returnByValue=True))
                    samples, url = res["result"]["value"]
                    self.assertEqual(samples, 1 if t in (.8, 7.5) else 4)
                    png = base64.b64decode(url.split(",")[1])
                    self.assertEqual(png, seen.setdefault(t, png))
                self.assertEqual(len(set(seen.values())), 6)
            asyncio.run(_browser_session(0, html, 540, 960, browser, False, check))
