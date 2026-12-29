import unittest

from src.engine.comic import compile_story
from src.engine.timeline import build_preview_timeline
from src.engine.validator import validate_project
from tests.portrait_stage_checks import PortraitStageChecks


class TestComic(unittest.TestCase):
    filename = "tea_comic.json"
    field = "dialogue_stage"
    renderer = "CineComic"
    setUp = PortraitStageChecks.setUp
    test_cover_escaping = PortraitStageChecks.test_cover_escaping
    test_chromium_safe_area = PortraitStageChecks.test_chromium_safe_area

    def test_recap_and_subtitles(self):
        self.assertFalse(validate_project(self.project).errors)
        self.boards[0]["line"] = "改稿"
        total, scenes, subtitles = build_preview_timeline(self.project)
        page = scenes[-1].composition[self.field]["page"]
        self.assertEqual("改稿", page[0]["line"])
        self.assertNotIn("page", self.boards[-1])
        self.assertEqual(4, len(page))
        self.assertAlmostEqual(total - self.boards[-1]["recap"], subtitles[-1].end_sec)
        self.assertEqual(1, page[-1]["speaker"])

    def test_compile(self):
        panel = dict(who="GPT", line="好呀", bubble="thought", **{"with":["Claude"]})
        project, audio = compile_story(dict(title="试读", panels=[panel]*8))
        self.assertIsNone(audio)
        self.assertFalse(validate_project(project).errors)
        _, scenes, _ = build_preview_timeline(project)
        self.assertEqual([3,7], [s.index for s in scenes if "page" in s.composition[self.field]])
        for bad in (dict(who="unknown"), {"with":["GPT"]}, dict(line="a\nb\nc"), dict(seconds=-1)):
            with self.assertRaises(ValueError):
                compile_story(dict(title="测试",panels=[{**panel,**bad}]))

    def test_invalid_board(self):
        self.boards[0].update(recap=1, bubble="bad", speaker=4)
        self.boards[1]["cast"][0]["slot"] = 4
        errors = str(validate_project(self.project).errors)
        for key in ("recap", "bubble", "speaker", "cast"):
            self.assertIn(self.field+"."+key, errors)

    def test_static_page(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from PIL import Image
        from src.engine.comic import export_pages
        from src.renderer.browser import find_browser_executable
        try:
            find_browser_executable()
        except FileNotFoundError:
            self.skipTest("Chromium unavailable")
        with TemporaryDirectory() as tmp:
            paths = export_pages(self.project, Path(tmp))
            self.assertEqual([Path(tmp)/"page-01.png"], paths)
            with Image.open(paths[0]) as image:
                self.assertEqual((1080, 1440), image.size)
                self.assertGreater(len(image.convert("RGB").getcolors(2000000)), 1000)
