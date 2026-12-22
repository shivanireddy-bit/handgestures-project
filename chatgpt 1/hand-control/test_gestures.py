import unittest
from types import SimpleNamespace

import config as c
from gestures import classify


def point(x, y):
    return SimpleNamespace(x=x, y=y, z=0)


def hand(raised=()):
    points = [point(0, 0) for _ in range(21)]
    points[0] = point(0.5, 0.85)
    points[1] = point(0.30, 0.78)
    points[2] = point(0.25, 0.70)
    points[3] = point(0.20, 0.68)
    points[4] = point(0.15, 0.65)
    for finger, (base, x) in enumerate(zip((5, 9, 13, 17), (0.35, 0.45, 0.55, 0.65))):
        ys = (0.55, 0.43, 0.32, 0.20) if finger in raised else (0.55, 0.48, 0.53, 0.57)
        for offset, y in enumerate(ys):
            points[base + offset] = point(x, y)
    return points


class GestureTests(unittest.TestCase):
    def test_finger_patterns(self):
        for raised, expected in [
            ((), c.NONE), ((0,), c.MOVE), ((0, 1), c.SCROLL),
            ((0, 1, 2, 3), c.PALM), ((1, 2), c.NONE),
        ]:
            with self.subTest(raised=raised):
                self.assertEqual(classify(hand(raised)), expected)

    def test_pinches(self):
        for tip, expected in [(8, c.LEFT), (12, c.RIGHT)]:
            with self.subTest(tip=tip):
                points = hand()
                points[4] = point(points[tip].x, points[tip].y)
                self.assertEqual(classify(points), expected)

    def test_pinch_scales_with_hand(self):
        points = hand()
        points[4] = point(points[8].x + 0.04, points[8].y)
        self.assertEqual(classify(points), c.LEFT)
        scaled = [point(p.x * 0.5 + 0.1, p.y * 0.5) for p in points]
        self.assertEqual(classify(scaled), c.LEFT)

    def test_volume(self):
        for y, expected in [(0.48, c.VOLUME_UP), (0.95, c.VOLUME_DOWN)]:
            with self.subTest(y=y):
                points = hand()
                points[4] = point(0.25, y)
                self.assertEqual(classify(points), expected)

    def test_diagonal_thumb_down_overlapping_folded_index(self):
        points = hand()
        points[4] = point(0.01, 0.99)
        points[8] = point(0.02, 0.98)
        self.assertEqual(classify(points), c.VOLUME_DOWN)

    def test_missing_or_degenerate(self):
        self.assertEqual(classify(None), c.NONE)
        self.assertEqual(classify([]), c.NONE)
        self.assertEqual(classify([point(0, 0)] * 21), c.NONE)

    def test_palm_requires_spread_thumb(self):
        points = hand((0, 1, 2, 3))
        points[4] = point(0.35, 0.49)
        self.assertEqual(classify(points), c.NONE)


if __name__ == "__main__":
    unittest.main()
