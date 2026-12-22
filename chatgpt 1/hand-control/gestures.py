"""Pure gesture classification from normalized MediaPipe landmarks."""
import math

import config as c


def distance(a, b):
    return math.hypot(a.x - b.x, a.y - b.y)


def joint_angle(a, b, d):
    u = (a.x - b.x, a.y - b.y)
    v = (d.x - b.x, d.y - b.y)
    length = math.hypot(*u) * math.hypot(*v)
    if length < c.MIN_HAND_SIZE:
        return 0.0
    cosine = (u[0] * v[0] + u[1] * v[1]) / length
    return math.degrees(math.acos(max(-1.0, min(1.0, cosine))))


def extended(points, base):
    return (joint_angle(points[base], points[base + 1], points[base + 3])
            >= c.FINGER_ANGLE_DEGREES
            and distance(points[0], points[base + 3]) > distance(points[0], points[base + 1]))


def thumb_direction(points, size):
    tip, base = points[4], points[2]
    dx, dy = tip.x - base.x, tip.y - base.y
    palm_x = (points[0].x + points[5].x + points[17].x) / 3
    palm_y = (points[0].y + points[5].y + points[17].y) / 3
    tip_distance = math.hypot(tip.x - palm_x, tip.y - palm_y)
    base_distance = math.hypot(base.x - palm_x, base.y - palm_y)
    if (abs(dy) / size < c.THUMB_VERTICAL_RATIO
            or abs(dy) < abs(dx) * c.THUMB_DIAGONAL_RATIO
            or tip_distance / size < c.THUMB_PALM_DISTANCE_RATIO
            or (tip_distance - base_distance) / size < c.THUMB_EXTENSION_RATIO):
        return c.NONE
    return c.VOLUME_UP if dy < 0 else c.VOLUME_DOWN


def classify(points):
    if points is None or len(points) != 21:
        return c.NONE
    size = distance(points[5], points[17])
    if size < c.MIN_HAND_SIZE:
        return c.NONE
    fingers = tuple(extended(points, base) for base in (5, 9, 13, 17))
    # A clearly extended thumb can overlap a folded fingertip in the image.
    if not any(fingers):
        direction = thumb_direction(points, size)
        if direction != c.NONE:
            return direction
    if distance(points[4], points[8]) / size < c.PINCH_RATIO:
        return c.LEFT
    if distance(points[4], points[12]) / size < c.PINCH_RATIO:
        return c.RIGHT
    if fingers == (True, True, True, True):
        return c.PALM if distance(points[4], points[5]) / size >= c.PALM_THUMB_SPREAD_RATIO else c.NONE
    if fingers == (True, True, False, False):
        return c.SCROLL
    if fingers == (True, False, False, False):
        return c.MOVE
    return c.NONE
