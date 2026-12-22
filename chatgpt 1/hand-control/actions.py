"""Translate stable gestures into Windows input."""
import ctypes
import logging
import math
import time

import pyautogui as gui

import config as c

log = logging.getLogger(__name__)
gui.FAILSAFE = True
gui.PAUSE = 0


def screen_coordinate(value, extent):
    usable = 1 - 2 * c.CURSOR_MARGIN
    fraction = (value - c.CURSOR_MARGIN) / usable
    position = max(0, min(1, fraction)) * (extent - 1)
    return max(c.CURSOR_EDGE_INSET, min(extent - 1 - c.CURSOR_EDGE_INSET, position))


def smooth_position(position, target, elapsed):
    alpha = 1 - math.exp(-elapsed / c.CURSOR_SMOOTH_SECONDS)
    return tuple(old + alpha * (new - old) for old, new in zip(position, target))


class Actions:
    def __init__(self):
        self.width, self.height = gui.size()
        self.down = False
        self.position = None
        self.last_move = None
        self.previous = c.NONE
        self.last_fire = {}
        self.scroll_y = None
        self.scroll_remainder = 0.0
        self.last_scroll = 0.0

    def release(self):
        if not self.down:
            return
        try:
            gui.mouseUp()
        except Exception:
            log.exception("Mouse release failed")
            # shortcut: Windows release keeps a drag from sticking at a failsafe corner.
            ctypes.windll.user32.mouse_event(0x0004, 0, 0, 0, 0)
        self.down = False

    def reset(self):
        self.release()
        self.previous = c.NONE
        self.scroll_y = None
        self.scroll_remainder = 0.0
        self.position = None
        self.last_move = None

    def move(self, point):
        now = time.monotonic()
        target = (screen_coordinate(point.x, self.width),
                  screen_coordinate(point.y, self.height))
        if self.position is None:
            self.position = tuple(gui.position())
        elapsed = now - self.last_move if self.last_move is not None else c.CURSOR_SMOOTH_SECONDS
        self.position = smooth_position(self.position, target, elapsed)
        self.last_move = now
        gui.moveTo(*(round(value) for value in self.position))

    def ready(self, gesture, cooldown, now):
        if now - self.last_fire.get(gesture, float("-inf")) < cooldown:
            return False
        self.last_fire[gesture] = now
        return True

    def apply(self, gesture, points):
        now = time.monotonic()
        if gesture != c.LEFT:
            self.release()
        if gesture != c.SCROLL:
            self.scroll_y = None
            self.scroll_remainder = 0.0
        entered = gesture != self.previous
        self.previous = gesture
        if gesture in (c.MOVE, c.LEFT):
            self.move(points[8])
        if gesture == c.LEFT and entered and self.ready(c.LEFT, c.CLICK_COOLDOWN, now):
            gui.mouseDown()
            self.down = True
        elif gesture == c.RIGHT and entered and self.ready(c.RIGHT, c.CLICK_COOLDOWN, now):
            gui.rightClick()
        elif gesture in c.VOLUME_KEYS and entered and self.ready(gesture, c.VOLUME_COOLDOWN, now):
            gui.press(c.VOLUME_KEYS[gesture])
            log.info("Sent %s key", c.VOLUME_KEYS[gesture])
        elif gesture == c.SCROLL:
            self.scroll(points[8].y, now)

    def scroll(self, y, now):
        if self.scroll_y is not None:
            self.scroll_remainder += (self.scroll_y - y) / c.SCROLL_STEP
        self.scroll_y = y
        if now - self.last_scroll < c.SCROLL_COOLDOWN:
            return
        steps = max(-c.MAX_SCROLL_STEPS, min(c.MAX_SCROLL_STEPS, int(self.scroll_remainder)))
        if steps:
            gui.scroll(steps)
            self.scroll_remainder -= steps
            self.last_scroll = now
