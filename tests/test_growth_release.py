import contextlib
import io
import json
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image

from src.audio.atlas_bgm import loop_track, select_local_track
from src.audio.micro_sfx import collect_events
from src.audio.tts import (SynthesisResult, WordBound, _read_mono_f32, _trim_lead,
                           _write_mono_wav, synthesize_multi_act_voice)
from src.config import PRESETS_DIR
from src.engine.cover_builder import build_cover_html, impact_lines, mobile_proof
from src.engine.exporter import export_publish_pack
from src.engine.generator import build_v11_atlas_prompt
from src.engine.growth import evaluate, main, manifest, retention_drops, select_cut
from src.engine.timeline import build_preview_timeline
from src.engine.validator import validate_project
from src.renderer.video import _build_audio_filter_complex


class GrowthReleaseTest(unittest.TestCase):
    def setUp(self):
        self.project = json.loads((PRESETS_DIR / "v11_opensource_catchup_growth.json").read_text(encoding="utf8"))
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_edits_and_safety(self):
        for cut, count, low, high in [("short",7,50,82), ("full",8,90,150)]:
            project = select_cut(self.project, cut)
            report = validate_project(project)
            self.assertEqual(report.errors + report.warnings, [])
            dur, scenes, subs = build_preview_timeline(project)
            self.assertEqual(len(scenes), count)
            self.assertTrue(low <= dur <= high)
            self.assertTrue(2.5 <= scenes[0].end_sec <= 4)
            self.assertFalse(any("take" in sc.composition["atlas_stage"] for sc in scenes))
            self.assertTrue(scenes[1].composition["atlas_stage"]["track"][0]["portrait_focus"])
        self.assertEqual(len(self.project["scenes"]), 8)
        self.assertNotIn("cut", self.project)

    def test_cut_compatibility(self):
        project = {"scenes":[{"lines":["old"]},{"lines":["all"]}]}
        self.assertEqual(select_cut(project,"short")["scenes"], project["scenes"])
        project["scenes"][0].update(cuts=["full"])
        project["scenes"][1].update(cuts=["short"],mobile_lines=["alt"])
        self.assertEqual(select_cut(project,"short")["scenes"][0]["lines"], ["alt"])
        self.assertEqual(len(select_cut(project)["scenes"]), 1)
        project["scenes"][0]["cuts"] = "full"
        with self.assertRaises(ValueError):
            select_cut(project)

    def test_fast_variants(self):
        for style in ("hook_slam","versus_clash","question_flip","timeline_pulse"):
            node = self.project["scenes"][0]["composition"]["atlas_stage"]["nodes"][0]
            node.update(style=style, fast_hook=style!="hook_slam")
            _, scenes, subs = build_preview_timeline(self.project)
            hook = scenes[0].composition["atlas_stage"]["nodes"][0]
            self.assertEqual((hook["enter"],hook["beat1_end"]), (0,1.8))
            self.assertEqual(hook["hook_end"],scenes[0].end_sec)
            self.assertEqual([e[1] for e in collect_events(scenes,subs) if e[0]==0],["shutter_snap"])

    def test_title_checks(self):
        self.project["cover"].update(title="过长的标题"*5, impact_color="#FDFDFD")
        self.assertEqual(len(validate_project(self.project).warnings),2)
        self.assertEqual(impact_lines("一二三四"),("一二","三四"))
        self.project["cover"].update(title="<b>甲\n乙",cast=[])
        for aspect in ["3:4","16:9"]:
            markup = build_cover_html(self.project,aspect)
            self.assertIn("&lt;b&gt;甲",markup)
            self.assertIn("2027 前夜",markup)
        x,y=self.root/"x.png",self.root/"y.png"
        Image.new("RGB",(32,18)).save(x)
        Image.new("RGB",(30,40)).save(y)
        with Image.open(mobile_proof(x,y)) as im:
            self.assertEqual(im.size,(496,320))

    def test_prompt_and_editorial_feedback(self):
        prompt,_ = build_v11_atlas_prompt("示例")
        for word in ("hook_slam","pinned_comment","impact_badge","mobile_lines","20–30","5–8"):
            self.assertIn(word,prompt)
        check = evaluate("一万张工单，钱花在哪？",["大家好","查快递这么贵吗？","第三句","第四句"])
        self.assertEqual(len(check["first_three"]),3)
        self.assertLess(check["first_three"][0]["score"],check["first_three"][1]["score"])

    def test_release_and_retention(self):
        duration,scenes,subs = build_preview_timeline(self.project)
        pack=export_publish_pack(self.project,scenes,subs,duration,self.root,"eve")
        data=pack["publish_copy"]
        self.assertIn("还是",data["pinned_comment"])
        self.assertEqual(len({data["platforms"][k]["title"] for k in self.project["platform_titles"]}),4)
        doc = json.loads(Path(pack["growth_path"]).read_text(encoding="utf8"))
        boundary = scenes[1].start_sec
        rows=[dict(second=0,retention_pct=100),dict(second=boundary,retention_pct=79)]
        hit=retention_drops(doc,rows)[0]
        self.assertEqual((hit["scene"], hit["drop_pp"]), (scenes[1].chapter,21))
        self.assertTrue(hit["shot"]["focus_node"])
        self.assertIn(subs[0].raw_text,hit["lines"])
        with self.assertRaises(ValueError):
            retention_drops(doc,rows[::-1])

    def test_local_experiment_comparison(self):
        dur,scenes,subs=build_preview_timeline(self.project)
        path=self.root/"test.json"
        path.write_text(json.dumps(manifest(self.project,scenes,subs,dur)))
        curve=self.root/"curve.csv"
        curve.write_text("second,retention_pct\n0,100\n3,70\n")
        for name,views in (("A",10),("B",12)):
            args=["growth","record",str(path),"--platform","douyin","--window","24h",
                  "--variant",name,"--log",str(self.root/"runs.jsonl"),"--retention",str(curve),
                  "--metrics",json.dumps({"views":views})]
            with patch("sys.argv",args),contextlib.redirect_stdout(io.StringIO()) as out:
                main()
        result=json.loads(out.getvalue())
        self.assertEqual(result["comparison"]["change"]["views"],2)
        self.assertEqual(result["largest_drops"][0]["drop_pp"],30)

    def test_voice_trim_adjusts_word_clock(self):
        path=_write_mono_wav(np.r_[np.zeros(12000),np.ones(4800)*.1], self.root/"test.wav")
        result=_trim_lead(SynthesisResult(path,.7,"edge",[WordBound(.5,.7,"字")]))
        self.assertAlmostEqual(result.word_bounds[0].start,.035,places=3)
        self.assertAlmostEqual(result.duration_sec,.235,places=3)
        self.assertLessEqual(np.argmax(abs(_read_mono_f32(result.audio_path))>.008)/24000,.06)

    def test_act_tone_and_reference(self):
        def fake(text,out_audio,style,reference_audio_url):
            return _write_mono_wav(np.sin(np.arange(24000)*.1)*.1,out_audio)
        with patch("src.audio.tts._synthesize_seed_audio_1_5",side_effect=fake) as calls:
            synthesize_multi_act_voice(["开场","数据","结尾"],self.root,
                style="tech_creator_female",act_tones=["hook","reveal","debate"])
        prompts=[c.kwargs["style"] for c in calls.call_args_list]
        self.assertEqual(len(set(prompts)),3)
        self.assertIn("反问",prompts[0])
        refs=[c.kwargs["reference_audio_url"] for c in calls.call_args_list]
        self.assertTrue(refs[1] and refs[1]==refs[2])

    def test_music_loop_and_ducking(self):
        self.assertIsNone(select_local_track(self.root,"epic_versus"))
        wav=_write_mono_wav(np.sin(np.arange(24000)*.1)*.15,self.root/"tension_tech_test.wav")
        self.assertEqual(select_local_track(self.root,"tension_tech"),wav)
        out=loop_track(wav,self.root/"loop.wav",2.5)
        with wave.open(str(out)) as stream:
            self.assertEqual(stream.getnframes(),120000)
            stream.setpos(100000)
            self.assertGreater(np.max(np.frombuffer(stream.readframes(200),dtype="<i2")),500)
        chain,_=_build_audio_filter_complex(2.5,out,.2,0)
        for token in ("ratio=2.4","release=180","d=0.12"):
            self.assertIn(token,chain)

    def test_transitions_only_micro_sfx_mode(self):
        from src.audio.micro_sfx import collect_events
        from src.engine.timeline import TimedScene
        scenes=[
            TimedScene(0,"s0","opening",0.0,4.0,composition={"atlas_stage":{
                "nodes":[{"kind":"card","enter":0.5},{"kind":"voxel_stack","enter":1.2}],
                "motion":[{"type":"read","start":1.0,"end":3.0,"ramp":0.3}],
                "track":[{"start":2.0,"end":3.0,"ease":"ae_snap"}]
            }},params={"sfx_events":[{"t":1.5,"type":"card_pop","gain":0.5},{"t":2.2,"type":"whoosh_fast","gain":0.4}]}),
            TimedScene(1,"s1","body",4.0,9.0,composition={"atlas_stage":{
                "nodes":[{"kind":"card","enter":4.5}],
                "track":[{"start":6.5,"end":7.5,"ease":"ae_glide"}]
            }},params={"sfx_events":[{"t":0.8,"type":"ui_tick","gain":0.5}]}),
        ]
        ev=collect_events(scenes,[],{"micro_sfx_mode":"transitions_only"})
        self.assertTrue(ev)
        self.assertTrue(all(kind in ("whoosh_fast","whoosh_soft") for _,kind,_ in ev))
        for a,b in zip(ev,ev[1:]):
            self.assertGreaterEqual(b[0]-a[0],2.2)
