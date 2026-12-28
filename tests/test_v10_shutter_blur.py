import asyncio
import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageStat

from src.engine.stage_builder import build_master_stage_html
from src.engine.timeline import build_preview_timeline
from src.renderer.scene_cache import compute_scene_cache_entries
from src.renderer.snapshot import _capture_shots_async


def fixture():
    path = Path(__file__).resolve().parents[1] / 'presets/motion_v10.json'
    return json.loads(path.read_text(encoding='utf-8'))


class Exposure(unittest.TestCase):
    def test_cache_inputs_and_outgoing_scene(self):
        project = fixture()
        _, scenes, subs = build_preview_timeline(project)

        def key(fps=60, **options):
            return compute_scene_cache_entries(dict(project, **options), scenes, subs, 600,
                                               fps, 1080, 1920, '9:16')[0].cache_key

        self.assertEqual(len({key(), key(30), key(shutter_angle=0), key(shutter_angle=180),
                              key(shutter_samples=7), key(force_blur=True)}), 6)
        original = key()
        scenes[1].composition['assets'][0]['tint'] = '#123456'
        self.assertNotEqual(original, key())

    def test_fractional_cut_uses_physical_frame_time(self):
        project = fixture()
        project['scenes'][0]['duration_sec'] = 2.003
        _, scenes, subs = build_preview_timeline(project)
        for fps in (24, 30, 60):
            entries = compute_scene_cache_entries(project, scenes, subs, 10*fps, fps, 1080, 1920, '9:16')
            self.assertEqual(entries[1].start_frame, 2*fps+1)
            self.assertEqual(entries[0].end_frame, entries[1].start_frame)

    def test_peak_card_and_cut_windows(self):
        project = fixture()
        total, scenes, subs = build_preview_timeline(project)
        html = build_master_stage_html(project, scenes, subs, total, fps=60)
        # Record the actual sample count as a grayscale patch outside the measured area.
        probe = """
        <style>.vignette {display:none!important}</style>
        <script>
        window.__renderAt = (t, i) => {
          // Map additional capture slots to the same physical times for A/B tests.
          if (t === 10) window.__renderShutterAt(1, 60, 180);
          else if (t === 11) window.__renderShutterAt(6, 360, 0);
          else if (t === 12) window.__renderShutterAt(1, 60, 180, 8);
          else window.__renderShutterAt(t, i, t===1 ? 0 : t===.1 ? 180 : undefined);
          const ctx = document.getElementById('bgCanvas').getContext('2d');
          const level = window.__lastShutterSamples*30;
          ctx.fillStyle = 'rgb('+[level,level,level]+')';
          ctx.fillRect(0,0,96,96);
        };
        </script>
        """
        times = [1, 10, .1] + [cut+i/60 for cut in (2,4,6,8) for i in (-1,0,1)] + [11, 12]
        with tempfile.TemporaryDirectory() as tmp:
            shots = [(t, Path(tmp)/f'{i}.jpg') for i, t in enumerate(times)]
            asyncio.run(_capture_shots_async(html.replace('</body>', probe+'</body>'),
                                             1920, 1080, shots, fps=60))
            frames = [Image.open(path).convert('L') for _, path in shots]
        for im, count in zip(frames, [1,5,1]+[5]*12+[1,8]):
            self.assertAlmostEqual(im.getpixel((32,32)), count*30, delta=5)
        sharp, blurred = [im.crop((0,100,1280,620)) for im in frames[:2]]
        edges = lambda im: sum(im.histogram()[85:200])
        self.assertGreater(edges(blurred), edges(sharp)*3)
        mean = lambda im: ImageStat.Stat(im).mean[0]
        self.assertLess(abs(mean(blurred)/mean(sharp)-1), .02)
        # The zoom cut changes scale discontinuously. Mixing the outgoing image
        # into the first incoming frame would produce a dark double exposure.
        self.assertLess(abs(mean(frames[10])/mean(frames[15])-1), .02)
        for start in range(3,15,3):
            a, b, c = frames[start:start+3]
            self.assertGreater(min(map(mean, (a,b,c))), 150)
            self.assertNotEqual(a.tobytes(), b.tobytes())
            self.assertNotEqual(b.tobytes(), c.tobytes())
