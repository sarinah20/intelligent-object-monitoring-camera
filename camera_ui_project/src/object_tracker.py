import cv2
import math


class ObjectTracker:
    def __init__(self):
        self.tracker = None
        self.active = False
        self.initial_center = None
        self.radius_violated = False

    def _create_tracker(self):
        if hasattr(cv2, "legacy"):
            return cv2.legacy.TrackerCSRT_create()
        return cv2.TrackerCSRT_create()

    def start(self, frame, bbox):
        """
        bbox: (x1, y1, x2, y2)
        """
        x1, y1, x2, y2 = bbox
        w, h = x2 - x1, y2 - y1

        self.tracker = self._create_tracker()
        self.tracker.init(frame, (x1, y1, w, h))

        self.initial_center = (x1 + w // 2, y1 + h // 2)
        self.radius_violated = False
        self.active = True

    def update(self, frame, radius):
        if not self.active:
            return False, None, False

        success, box = self.tracker.update(frame)

        if not success:
            self.active = False
            return False, None, False

        x, y, w, h = map(int, box)
        cx = x + w // 2
        cy = y + h // 2

        distance = math.hypot(
            cx - self.initial_center[0],
            cy - self.initial_center[1]
        )

        self.radius_violated = distance > radius

        return True, (x, y, w, h), self.radius_violated

    def reset(self):
        self.tracker = None
        self.active = False
        self.initial_center = None
        self.radius_violated = False