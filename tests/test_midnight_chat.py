import re
import unittest

from tests.portrait_stage_checks import PortraitStageChecks


class TestMidnightChat(PortraitStageChecks, unittest.TestCase):
    filename = "midnight_chat.json"
    field = "chat_stage"
    renderer = "CineMidnightChat"
    bgm = "soundscape"
    total = (33, 44)  # Preview uses a fixed 4.8 characters per second.
    span = (2, 6)
    layouts = ["midnight_hook", "chat_exchange", "comparison_night", "chat_exchange",
               "chat_exchange", "context_reset", "starry_reflection", "midnight_outro"]

    def test_narration(self):
        scenes = self.project["scenes"]
        text = "".join(line for scene in scenes for line in scene["lines"])
        self.assertIn(len(re.findall("[一-龥]", text)), range(140, 166))
        self.assertTrue(scenes[6]["is_quote_climax"])
        self.assertEqual(.34, self.project["bgm_volume"])
