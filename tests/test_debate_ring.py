import unittest

from tests.portrait_stage_checks import PortraitStageChecks


class TestDebateRing(PortraitStageChecks, unittest.TestCase):
    filename = "ai_debate_ring.json"
    field = "debate_stage"
    renderer = "CineDebateRing"
    total = (33, 37)
    span = (3.5, 4.5)
    layouts = ["debate_hook", "speaker_drop", "speaker_drop", "speaker_drop",
               "speaker_drop", "clash_split", "verdict_board", "debate_outro"]

    def test_verdict_matches_speakers(self):
        speakers = self.boards[1:5]
        self.assertEqual(["GPT", "Claude", "Gemini", "DeepSeek"], [s["name"] for s in speakers])
        self.assertEqual([(s["name"], s["title"]) for s in speakers],
                         [(m["name"], m["tag"]) for m in self.boards[6]["cast"]])
