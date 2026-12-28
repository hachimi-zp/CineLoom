import subprocess
import tempfile
import unittest
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

from src.audio.micro_sfx import DURATIONS, RATE, align_sfx_peak, collect_events, load_clip, render_track, synthesize
from src.engine.timeline import TimedScene, TimedSubtitle, build_preview_timeline
from src.renderer.video import _build_audio_filter_complex


class MicroSFX(unittest.TestCase):
    def test_peak_and_waveform(self):
        self.assertEqual(len(DURATIONS), 8)
        for kind, duration in DURATIONS.items():
            clip = synthesize(kind)
            self.assertEqual(clip.shape, (round(duration*RATE), 2))
            self.assertTrue(np.isfinite(clip).all())
            self.assertLess(abs(clip).max(), 1)
            self.assertGreater(abs(clip).max(), .1)
            self.assertTrue((clip[[0,-1]] == 0).all())
            peak = align_sfx_peak(clip, .8) + np.argmax(abs(clip[:,0]))
            self.assertLess(abs(peak/RATE-.8), .015, kind)

    def test_events(self):
        project = dict(audio_mode="silent", scenes=[
            dict(duration_sec=2, composition=dict(spatial_board=dict(
                nodes=[dict(id="a", t=.3)], focus_node="a"))),
            dict(duration_sec=2, composition=dict(spatial_board=dict(focus_node="a", ease="100/100")),
                 sfx_events=[dict(type="ui_tick", at=.7), dict(type="chime_hit", t=.8)])])
        _, scenes, subs = build_preview_timeline(project)
        events = collect_events(scenes, subs)
        self.assertEqual([round(t,3) for t, _, _ in events], [.3, 2.475, 2.8, 3.4])
        sc = TimedScene(1, "hybrid", "", 2, 4, transition="zoom_match",
                        params={"sfx_events":[dict(type="ui_tick", on_keyword="着陆")]})
        events = collect_events([sc], [TimedSubtitle(3, 4, "着陆", scene_index=1)])
        self.assertEqual(events, [(2, "shutter_snap", .48), (3, "ui_tick", .7)])

    def test_external_and_aac(self):
        ff = imageio_ffmpeg.get_ffmpeg_exe()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wav = render_track([(.5, "card_pop", 1)]*10, 1, root/"pop.wav")
            with wave.open(str(wav)) as stream:
                self.assertEqual(stream.getnchannels(), 2)
                self.assertEqual(stream.getframerate(), RATE)
            subprocess.run([ff, "-v", "error", "-i", str(wav), str(root/"pop.mp3")], check=True)
            for name in ("pop.wav", "pop.mp3"):
                self.assertLess(abs(align_sfx_peak(load_clip(name, root), .5)), .015*RATE)
            with self.assertRaises(ValueError):
                load_clip("../pop.wav", root)
            for voice, music in [(False,False),(False,True),(True,False),(True,True)]:
                fc, bg = _build_audio_filter_complex(1, wav if music else None, .2, 0,
                                                     has_voice=voice, has_micro_sfx=True)
                self.assertEqual(bg, music)
                cmd = [ff, "-y", "-hide_banner", "-f", "lavfi", "-i", "color=s=32x32:d=1"]
                cmd += ["-i", str(wav)]*(1+int(voice)+int(music))
                cmd += ["-filter_complex", fc, "-map", "[aout]", "-c:a", "aac", "-ar", "48000",
                        "-ac", "2", str(root/"mix.m4a")]
                subprocess.run(cmd, capture_output=True, check=True)
                result = subprocess.run([ff, "-hide_banner", "-i", str(root/"mix.m4a"), "-f", "null", "-"],
                                        capture_output=True, text=True, check=True)
                self.assertRegex(result.stderr, r"Audio: aac.*48000 Hz, stereo")
