"""
detector.py — People Detection
================================
Uses OpenCV HOG descriptor (CPU-based, no GPU needed).
Optionally falls back to dlib's frontal face / body detector.

Detection returns a list of (x1, y1, x2, y2) bounding boxes.
"""

import cv2
import numpy as np
import config


class PeopleDetector:
    """
    HOG-based pedestrian detector (OpenCV built-in).
    Fast, runs on CPU, works on any platform.
    """

    def __init__(self):
        self.hog = cv2.HOGDescriptor()
        self.hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
        print("[Detector] HOG People Detector initialized (CPU)")

    def detect(self, frame):
        """
        Detect people in a frame.
        Returns list of (x1, y1, x2, y2) bounding boxes.
        """
        # resize for faster processing
        scale_factor = 1.0
        h, w = frame.shape[:2]
        if w > 800:
            scale_factor = 800 / w
            frame_small  = cv2.resize(frame, (800, int(h * scale_factor)))
        else:
            frame_small  = frame.copy()

        gray = cv2.cvtColor(frame_small, cv2.COLOR_BGR2GRAY)

        # HOG detect
        rects, weights = self.hog.detectMultiScale(
            gray,
            winStride = config.HOG_WIN_STRIDE,
            padding   = config.HOG_PADDING,
            scale     = config.HOG_SCALE,
        )

        boxes = []
        if len(rects) > 0:
            if config.HOG_MEAN_SHIFT:
                # non-maximum suppression via groupRectangles
                rects2 = [[x, y, x+w2, y+h2] for (x,y,w2,h2) in rects]
                rects2, _ = cv2.groupRectangles(rects2 + rects2, 1, 0.2)
                for (x1,y1,x2,y2) in rects2:
                    # scale back up
                    boxes.append((
                        int(x1 / scale_factor),
                        int(y1 / scale_factor),
                        int(x2 / scale_factor),
                        int(y2 / scale_factor),
                    ))
            else:
                for (x,y,w2,h2) in rects:
                    boxes.append((
                        int(x  / scale_factor),
                        int(y  / scale_factor),
                        int((x+w2) / scale_factor),
                        int((y+h2) / scale_factor),
                    ))

        return boxes


class DlibDetector:
    """
    Optional: use dlib's HOG-based pedestrian detector.
    Slightly more accurate but slower.
    Install: pip install dlib
    """

    def __init__(self):
        try:
            import dlib
            self.detector = dlib.get_frontal_face_detector()
            # For full body: use dlib's HOG pedestrian detector
            # self.detector = dlib.fhog_object_detector("person.svm")
            self._dlib = dlib
            print("[Detector] Dlib HOG Detector initialized")
        except ImportError:
            print("[Detector] dlib not installed — falling back to OpenCV HOG")
            self._dlib = None
            self._fallback = PeopleDetector()

    def detect(self, frame):
        if self._dlib is None:
            return self._fallback.detect(frame)

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        dets = self.detector(rgb, 1)
        boxes = []
        for d in dets:
            boxes.append((d.left(), d.top(), d.right(), d.bottom()))
        return boxes