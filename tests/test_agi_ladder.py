import unittest

from tests.portrait_stage_checks import PortraitStageChecks


class TestAgiLadder(PortraitStageChecks, unittest.TestCase):
    filename = "agi_ladder.json"
    field = "agi_stage"
    renderer = "CineAgiLadder"
    total = (34, 39)
    span = (3.3, 5.5)
    layouts = ["ladder_hook", "level_card", "level_card", "level_card", "takeoff_split",
               "level_card", "level_card", "agi_horizon", "agi_outro"]

    def test_ascent(self):
        cards = [s for s in self.boards if s["layout"] == "level_card"]
        self.assertEqual([1, 2, 3, 4, 5], [s["level"] for s in cards])
        self.assertEqual(5, len({s["src"] for s in cards}))
        self.assertIn("2026", cards[2]["sub"])
        self.assertEqual(8, self.project["scenes"][0]["beats"])
