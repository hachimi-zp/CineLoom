import json
import os
import subprocess
import sys
import tempfile
import unittest
import wave
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import imageio_ffmpeg
import numpy as np

import app
from src.audio.aligner import align_lines_to_audio
from src.audio.micro_sfx import collect_events
from src.engine.timeline import build_preview_timeline, build_voice_and_timeline
from src.renderer.scene_cache import compute_scene_cache_entries


def scene(atlas, duration=8):
    return dict(duration_sec=duration, transition="none", composition=dict(atlas_stage=atlas))


def compile_stage(atlas, **options):
    project = dict(scenes=[scene(atlas)], **options)
    return build_preview_timeline(project)[1][0].composition["atlas_stage"]


def linked_stage():
    cue = dict(at_marker="turn", offset=.25)
    return dict(
        markers=dict(turn=3, landing=dict(at_marker="turn", offset=3)),
        camera_stops=[dict(t=0), dict(**cue, cam_x=800, duration=1, ease="100/33"),
                      dict(arrive_on=dict(at_marker="landing", offset=.2), cam_x=10, duration=.8)],
        nodes=[
            dict(id="card", items=["A"], steps=[dict(**cue, index=0, text="B")],
                 graphics=[dict(**cue, type="circle")]),
            dict(id="page", src="paper.png", paper_marks=[dict(**cue, rect=[5, 5, 50, 20])]),
            dict(id="actor", kind="character_standee", src="actor.png",
                 enter_at_marker="turn", enter_offset=-1),
            dict(id="stack", kind="voxel_stack", at_marker="turn", offset=-.5),
        ],
        actions=[dict(**cue, type=kind, target=target, duration=.5, scale=2)
                 for kind, target in (("read", "card"), ("perform", "actor"), ("gesture", "actor"),
                                      ("resize", "stack"), ("explode", "stack"))],
        edges=[{"from": "card", "to": "page", **cue}],
        timeline_spines=[cue],
        prop_cues=[dict(**cue, id="pen", kind="pencil", x=10, y=20)],
        sfx_silence_windows=[dict(at_marker="turn", offset=-1, duration=.5)],
    )


class Markers(unittest.TestCase):
    def test_sources_forward_chain_and_scene_origin(self):
        atlas = dict(
            markers=dict(chain=dict(at_marker="second", offset=-.25), second=dict(at_marker="raw", offset=1),
                         raw=2, seconds=dict(t=1), half=dict(at=.5), downbeat=dict(beat=0),
                         beat=dict(beat=3, offset=.25), word=dict(on_word="点", occurrence=2),
                         keyword=dict(on_keyword="点", occurrence=2, offset=.1), line=dict(on_line=1, offset=-.5)),
            timed_captions=[dict(start=1, end=3, text="点一点啊"), dict(start=4, end=5, text="下一句")],
            word_marks=[dict(text="点", t=2.2), dict(text="点", t=1)],
        )
        project = dict(bpm=120, scenes=[scene({"world": "intro"}, 2), scene(atlas)])
        original = deepcopy(project)
        for _ in range(2):
            result = build_preview_timeline(project)[1][1].composition["atlas_stage"]["resolved_markers"]
            for name, t in dict(chain=2.75, second=3, raw=2, seconds=1, half=4, downbeat=0,
                                 beat=1.75, word=2.2, keyword=2.1, line=3.5).items():
                self.assertAlmostEqual(result[name]["t"], t)
                self.assertAlmostEqual(result[name]["abs"], 2+t)
            json.dumps(result, allow_nan=False)
            self.assertEqual(project, original)

    def test_beat_grid_lead_in_and_scene_phase(self):
        project = dict(audio_mode="beat_sync", beat_times=[.2, .65, 1.2, 1.8, 2.3],
                       scenes=[dict(scene({"markers": {"zero": {"beat": 0}}}), beats=2),
                               dict(scene({"markers": {"next": {"beat": 1}}}), beats=2)])
        for scenes in (build_preview_timeline(project)[1], build_voice_and_timeline(project, Path(".")).timed_scenes):
            first, second = [s.composition["atlas_stage"]["resolved_markers"] for s in scenes]
            self.assertEqual(first["zero"]["t"], .2)
            self.assertAlmostEqual(second["next"]["t"], .6)
            self.assertAlmostEqual(second["next"]["abs"], 1.8)

    def test_voice_lines_and_word_marks_after_paper(self):
        stage = dict(markers={"line": {"on_line": 1}, "key": {"on_keyword": "结论"}},
                     word_marks=[dict(text="词", t=2)], nodes=[linked_stage()["nodes"][1], dict(id="w", on_word="词")])
        stage["nodes"][0]["paper_marks"] = [dict(t=.5, rect=[0, 0, 10, 10])]
        project = dict(scenes=[dict(scene(stage), lines=["开始讲解", "结论如下"])])
        _, scenes, subtitles = build_preview_timeline(project)
        result = scenes[0].composition["atlas_stage"]
        self.assertEqual(result["nodes"][1]["enter"], 2)
        for point in result["resolved_markers"].values():
            self.assertEqual(point["abs"], subtitles[1].start_sec)

    def test_errors_and_epsilon(self):
        for specs in ([], {"a": None}, {"a": True}, {"a": float("nan")}, {"a": float("inf")},
                      {"a": -1}, {"a": 8.001}, {"a": {"at": 2}}, {"a": {"t": 1, "at": .2}},
                      {"a": {"at_marker": "missing"}}, {"a": {"at_marker": "b"}, "b": {"at_marker": "a"}},
                      {"a": {"beat": 1}}, {"a": {"on_keyword": "缺失"}}, {"a": {"on_word": "缺失"}},
                      {"a": 8, "b": {"at_marker": "a", "offset": .1}}):
            with self.subTest(specs=specs), self.assertRaisesRegex(ValueError, "^atlas_stage"):
                compile_stage(dict(markers=specs, caption="说明"))
        with self.assertRaisesRegex(ValueError, "atlas_stage .*missing"):
            compile_stage(dict(nodes=[dict(id="a", at_marker="missing")]))
        result = compile_stage(dict(markers=dict(lo=-.0000005, hi=8.0000005)))
        self.assertEqual([result["resolved_markers"][k]["t"] for k in ("lo", "hi")], [0, 8])

    def test_shift_consumers_and_whoosh_centroid(self):
        stage = linked_stage()

        def times():
            project = dict(scenes=[scene(stage)], micro_sfx_mode="transitions_only", sfx_dynamics=True)
            _, scenes, subs = build_preview_timeline(project)
            audit = []
            collect_events(scenes, subs, project, audit)
            whoosh = next(x for x in audit if x["source"] == "atlas_camera")
            a = scenes[0].composition["atlas_stage"]
            card, paper, actor, stack = a["nodes"]
            self.assertAlmostEqual(whoosh["at"], a["track"][1]["start"] + whoosh["centroid_u"])
            self.assertEqual(len(a["motion"]), 5)
            return [a["track"][1]["start"], a["track"][2]["end"], card["steps"][0]["start"],
                    card["graphics"][0]["start"], paper["paper_marks"][0]["start"], actor["enter"],
                    stack["enter"], a["prop_tracks"][0]["keys"][0]["start"], a["edges"][0]["enter"],
                    a["timeline_spines"][0]["enter"], a["sfx_silence_windows"][0]["start"],
                    whoosh["at"], *(m["start"] for m in a["motion"])]

        before = times()
        self.assertEqual(before[:11], [3.25, 6.2, 3.25, 3.25, 3.25, 2, 2.5, 3.25, 3.25, 3.25, 2])
        stage["markers"]["turn"] += .2
        for a, b in zip(before, times()):
            self.assertAlmostEqual(b-a, .2)

    def test_explicit_equivalence_and_cache_scope(self):
        stage = dict(markers=dict(turn=2, unused=1),
                     camera_stops=[dict(t=0), dict(at_marker="turn", cam_x=500)],
                     nodes=[dict(id="n", items=["A"], steps=[dict(at_marker="turn", index=0)])])
        explicit = json.loads(json.dumps(stage).replace('"at_marker": "turn"', '"t": 2'))
        del explicit["markers"]
        a, b = compile_stage(stage), compile_stage(explicit)
        self.assertEqual(a["track"], b["track"])
        self.assertEqual(a["nodes"][0]["steps"], b["nodes"][0]["steps"])
        project = dict(scenes=[scene({}), scene(stage), scene({})])

        def keys():
            total, scenes, subs = build_preview_timeline(project)
            return [e.cache_key for e in compute_scene_cache_entries(
                project, scenes, subs, round(total*60), 60, 1080, 1920, "9:16")]

        original = keys()
        stage["markers"]["unused"] += 1
        self.assertEqual(original, keys())
        stage["markers"]["turn"] += .2
        self.assertEqual([a != b for a, b in zip(original, keys())], [False, True, False])


class Studio(unittest.TestCase):
    def setUp(self):
        self.client = app.app.test_client()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.output = self.root / "output"
        self.output.mkdir()
        self.wav = self.output / "tone.wav"
        with wave.open(str(self.wav), "wb") as stream:
            stream.setparams((2, 2, 8000, 0, "NONE", ""))
            pcm = np.zeros((8000, 2), dtype="<i2")
            pcm[2000:4000] = -16000
            pcm[6000:] = 8000
            stream.writeframes(pcm.tobytes())
        roots = patch.multiple(app, BASE_DIR=self.root, OUTPUT_DIR=self.output,
                               BGM_DIR=self.output, VOICE_UPLOAD_DIR=self.output)
        roots.start()
        self.addCleanup(roots.stop)

    def test_waveform_sources_duration_bins_peaks_and_onsets(self):
        for key in ("voice_id", "bgm_id", "path"):
            data = self.client.get("/api/audio-peaks", query_string={key: "tone.wav"}).get_json()
            self.assertTrue(data["ok"])
            self.assertEqual(data["duration_sec"], 1)
            self.assertEqual(data["bins"], 480)
            self.assertEqual(data["peaks"], [0]*120 + [1]*120 + [0]*120 + [.5]*120)
            self.assertTrue(any(abs(t-.25) < .03 for t in data["beats"]))
        for n, expected in ((1, 64), (128, 128), (3000, 1200)):
            data = self.client.post("/api/audio-peaks", json=dict(path="output/tone.wav", bins=n)).get_json()
            self.assertEqual(data["bins"], expected)
            self.assertEqual(len(data["peaks"]), expected)

    def test_compressed_and_episodes(self):
        (self.root / "episodes").mkdir()
        for ext in ("mp3", "m4a", "flac"):
            path = "episodes/tone." + ext
            subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", str(self.wav),
                            str(self.root / path)], check=True)
            data = self.client.get("/api/audio-peaks", query_string=dict(path=path)).get_json()
            self.assertTrue(data["ok"])
            self.assertAlmostEqual(data["duration_sec"], 1, delta=.15)
            self.assertEqual(max(data["peaks"]), 1)

    def test_traversal_and_missing(self):
        (self.root / "outside.wav").write_bytes(self.wav.read_bytes())
        for key in ("voice_id", "bgm_id", "path"):
            for bad in ("../outside.wav", r"..\outside.wav", "output/../output/tone.wav",
                        str(self.wav), "no.wav", "tone.wav:stream", "https://example.org/tone.wav"):
                with self.subTest(key=key, path=bad):
                    response = self.client.post("/api/audio-peaks", json={key: bad})
                    self.assertIn(response.status_code, (400, 403))

    def test_preview_markers(self):
        project = dict(scenes=[scene({}, 1), scene({"markers": {"go": 1.23456}})])
        r = self.client.post("/api/preview-stage", json=dict(project=project))
        self.assertEqual(r.status_code, 200)
        first, second = r.get_json()["scenes"]
        self.assertEqual(first["markers"], {})
        self.assertEqual(second["markers"]["go"]["t"], 1.23456)
        self.assertAlmostEqual(second["markers"]["go"]["abs"], 2.23456)


class StableTS(unittest.TestCase):
    script = [(0, "【你好】世界"), (1, "下一句话")]

    def test_stabilized_word_mapping(self):
        backend = Mock()
        model = backend.load_model.return_value
        words = [SimpleNamespace(word="你好", start=.1, end=.5), dict(word="世界", start=.5, end=1),
                 dict(word="下一句话", start=1.5, end=3)]
        model.transcribe.return_value = SimpleNamespace(segments=[SimpleNamespace(words=words)])
        with patch.dict(sys.modules, stable_whisper=backend), patch.dict(os.environ, WHISPER_MODEL="tiny"):
            result = align_lines_to_audio(self.script, Path("sample.wav"), 3, align_mode="stable_ts")
        backend.load_model.assert_called_once_with("tiny")
        self.assertEqual(model.transcribe.call_args.kwargs["language"], "zh")
        self.assertTrue(model.transcribe.call_args.kwargs["vad"])
        self.assertEqual(result.method_used, "stable_ts")
        self.assertEqual([(s.start_sec, s.end_sec) for s in result.spans], [(.1, 1), (1.5, 3)])
        self.assertEqual([(s.scene_index, s.raw_text) for s in result.spans], self.script)

    def test_optional_dependency_fallback(self):
        with patch.dict(sys.modules, stable_whisper=None), patch("src.audio.aligner.decode_mono_pcm") as decode:
            decode.return_value = np.zeros(48000, dtype=np.float32)
            for error, method in ((None, "numpy_vad"), (OSError(), "proportional")):
                decode.side_effect = error
                result = align_lines_to_audio(self.script, Path("sample.wav"), 3, align_mode="stable_ts")
                self.assertIn("stable_whisper", result.detail)
                self.assertIn("回退", result.detail)
                self.assertEqual(result.method_used, method)
                self.assertEqual(len(result.spans), 2)
