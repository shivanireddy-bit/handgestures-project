"""Run the mirrored webcam preview and gesture controller."""
import logging
import time

import cv2

import config as c
from actions import Actions
from gestures import classify
from tracker import HandTracker

log = logging.getLogger(__name__)


class Stabilizer:
    def __init__(self):
        self.gesture = c.NONE
        self.count = 0

    def update(self, gesture):
        if gesture == self.gesture:
            self.count += 1
        else:
            self.gesture = gesture
            self.count = 1
        return self.count >= c.STABLE_FRAMES


def draw_status(frame, gesture, paused, palm_progress, points):
    state = "PAUSED" if paused else "ACTIVE"
    cv2.putText(frame, f"{state} | {gesture}", (12, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    cv2.putText(frame, "Hold open palm 1s to toggle | Esc to quit", (12, 58),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
    if palm_progress > 0:
        cv2.rectangle(frame, (12, 68), (12 + round(150 * palm_progress), 74), (0, 255, 0), -1)
    if points is not None:
        height, width = frame.shape[:2]
        margin_x, margin_y = round(width * c.CURSOR_MARGIN), round(height * c.CURSOR_MARGIN)
        cv2.rectangle(frame, (margin_x, margin_y), (width - margin_x, height - margin_y), (160, 160, 0), 1)
        index = (round(points[8].x * width), round(points[8].y * height))
        cv2.circle(frame, index, 9, (0, 255, 255), 2)


def run():
    tracker = None
    camera = None
    actions = None
    paused = True
    palm_since = None
    palm_toggled = False
    stable = Stabilizer()
    failures = 0
    try:
        tracker = HandTracker()
        actions = Actions()
        camera = cv2.VideoCapture(c.CAMERA_INDEX)
        if not camera.isOpened():
            log.error("Cannot open camera %s", c.CAMERA_INDEX)
            return 1
        while True:
            ok, frame = camera.read()
            if not ok or frame is None:
                failures += 1
                actions.reset()
                stable = Stabilizer()
                palm_since = None
                palm_toggled = False
                paused = True
                log.warning("Camera frame read failed (%s)", failures)
                if failures >= c.MAX_FRAME_FAILURES:
                    return 1
                time.sleep(0.1)
                continue
            failures = 0
            frame = cv2.flip(frame, 1)
            points = tracker.landmarks(frame)
            gesture = classify(points)
            ready = stable.update(gesture)
            now = time.monotonic()
            # A missing hand must release immediately, even during a transition.
            if points is None:
                actions.reset()
                palm_since = None
                palm_toggled = False
            if gesture == c.PALM and ready:
                if palm_since is None:
                    palm_since = now
                if not palm_toggled and now - palm_since >= c.PALM_HOLD_SECONDS:
                    paused = not paused
                    palm_toggled = True
                    actions.reset()
                    log.info("Control %s", "paused" if paused else "resumed")
            elif ready and gesture != c.PALM:
                palm_since = None
                palm_toggled = False
            try:
                if paused or (ready and gesture in (c.NONE, c.PALM)):
                    actions.reset()
                elif ready:
                    actions.apply(gesture, points)
            except Exception:
                log.exception("OS action failed; pausing control")
                paused = True
                actions.reset()
            progress = min(1.0, (now - palm_since) / c.PALM_HOLD_SECONDS) if palm_since is not None else 0
            draw_status(frame, gesture, paused, progress, points)
            cv2.imshow(c.WINDOW_NAME, frame)
            if cv2.waitKey(1) & 0xFF == 27:
                break
        return 0
    except (OSError, RuntimeError, ValueError, cv2.error) as exc:
        log.error("Cannot run hand control: %s", exc)
        return 1
    finally:
        if actions is not None:
            actions.reset()
        if camera is not None:
            camera.release()
        if tracker is not None:
            tracker.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    raise SystemExit(run())
