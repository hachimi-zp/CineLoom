import unittest

from tests.portrait_stage_checks import PortraitStageChecks


class TestSensoryPrism(PortraitStageChecks, unittest.TestCase):
    filename = "sensory_prism.json"
    field = "prism_stage"
    renderer = "CineSensoryPrism"
    total = (35, 35.11)
    span = (3.69, 5.54)
    layouts = ["prism_hook", *(["sense_unlock"] * 4), "fusion_orbit", "fusion_orbit", "prism_outro"]

    def test_gallery(self):
        self.assertEqual([1, 2, 3, 4], [s["sense"] for s in self.boards[1:5]])
        self.assertEqual(0, self.project["post_fx"]["vignette"])
