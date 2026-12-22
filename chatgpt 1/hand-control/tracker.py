"""MediaPipe Tasks video-mode hand tracking."""
import time

import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

import config as c


class HandTracker:
    def __init__(self):
        if not c.MODEL_PATH.is_file():
            raise FileNotFoundError(f"Hand model missing: {c.MODEL_PATH}")
        options = vision.HandLandmarkerOptions(
            base_options=python.BaseOptions(model_asset_path=str(c.MODEL_PATH)),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=1,
        )
        self.detector = vision.HandLandmarker.create_from_options(options)
        self.last_timestamp = -1

    def landmarks(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        timestamp = max(time.monotonic_ns() // 1_000_000, self.last_timestamp + 1)
        self.last_timestamp = timestamp
        result = self.detector.detect_for_video(image, timestamp)
        return result.hand_landmarks[0] if result.hand_landmarks else None

    def close(self):
        self.detector.close()
