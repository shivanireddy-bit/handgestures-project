import importlib.util
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import config as c


def load_actions():
    gui = SimpleNamespace(size=lambda: (1920, 1080), position=lambda: (960, 540),
                          moveTo=Mock(), mouseUp=Mock(), mouseDown=Mock(), press=Mock())
    path = Path(__file__).with_name("actions.py")
    spec = importlib.util.spec_from_file_location("pointer_test_actions", path)
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {"pyautogui": gui}):
        spec.loader.exec_module(module)
    return module, gui


class PointerTests(unittest.TestCase):
    def setUp(self):
        self.actions, self.gui = load_actions()

    def test_mapping_follows_preview_axes(self):
        coordinate = self.actions.screen_coordinate
        self.assertLess(coordinate(0.25, 1920), coordinate(0.75, 1920))
        self.assertLess(coordinate(0.25, 1080), coordinate(0.75, 1080))
        self.assertGreaterEqual(coordinate(-1, 1920), 0)
        self.assertLess(coordinate(2, 1920), 1920)

    def test_smoothing_moves_toward_target_without_rounding(self):
        smooth = self.actions.smooth_position
        x, y = smooth((100, 100), (500, 50), 0.06)
        self.assertTrue(100 < x < 500)
        self.assertTrue(50 < y < 100)
        self.assertGreater(smooth((x, y), (500, 50), 0.06)[0], x)

    def test_move_sends_mapped_coordinates(self):
        controller = self.actions.Actions()
        controller.move(SimpleNamespace(x=0.8, y=0.2))
        x, y = self.gui.moveTo.call_args.args
        self.assertGreater(x, 960)
        self.assertLess(y, 540)

    def test_volume_down_sends_one_key_per_gesture(self):
        controller = self.actions.Actions()
        controller.apply(c.VOLUME_DOWN, None)
        controller.apply(c.VOLUME_DOWN, None)
        self.gui.press.assert_called_once_with("volumedown")


if __name__ == "__main__":
    unittest.main()
