"""
tracker.py — Centroid Tracker
==============================
Assigns persistent IDs to detected people across frames.
Uses Euclidean centroid distance to match detections → tracks.

Returns dict: { obj_id: (cx, cy, x1, y1, x2, y2) }
"""

import numpy as np
from collections import OrderedDict
import config


class CentroidTracker:
    def __init__(self, max_disappeared=None, max_distance=None):
        self.next_id       = 0
        self.objects       = OrderedDict()   # id -> (cx, cy, x1, y1, x2, y2)
        self.disappeared   = OrderedDict()   # id -> frames_missing
        self.max_disappeared = max_disappeared or config.TRACKER_MAX_DISAPPEARED
        self.max_distance    = max_distance    or config.TRACKER_MAX_DISTANCE

    def _centroid(self, x1, y1, x2, y2):
        return ((x1 + x2) // 2, (y1 + y2) // 2)

    def register(self, box):
        x1, y1, x2, y2 = box
        cx, cy = self._centroid(x1, y1, x2, y2)
        self.objects[self.next_id]     = (cx, cy, x1, y1, x2, y2)
        self.disappeared[self.next_id] = 0
        self.next_id += 1

    def deregister(self, obj_id):
        del self.objects[obj_id]
        del self.disappeared[obj_id]

    def update(self, detections):
        """
        detections: list of (x1, y1, x2, y2)
        Returns: dict { id: (cx, cy, x1, y1, x2, y2) }
        """
        if len(detections) == 0:
            for obj_id in list(self.disappeared.keys()):
                self.disappeared[obj_id] += 1
                if self.disappeared[obj_id] > self.max_disappeared:
                    self.deregister(obj_id)
            return self.objects

        # compute input centroids
        input_centroids = []
        for (x1, y1, x2, y2) in detections:
            input_centroids.append(self._centroid(x1, y1, x2, y2))

        if len(self.objects) == 0:
            for box in detections:
                self.register(box)
        else:
            obj_ids      = list(self.objects.keys())
            obj_centroids = [(v[0], v[1]) for v in self.objects.values()]

            # pairwise Euclidean distance matrix
            obj_arr = np.array(obj_centroids, dtype=float)
            inp_arr = np.array(input_centroids, dtype=float)
            D = np.linalg.norm(obj_arr[:, np.newaxis] - inp_arr[np.newaxis, :], axis=2)

            # greedy matching: sort rows by min value
            rows = D.min(axis=1).argsort()
            cols = D.argmin(axis=1)[rows]

            used_rows = set()
            used_cols = set()

            for (r, c) in zip(rows, cols):
                if r in used_rows or c in used_cols:
                    continue
                if D[r, c] > self.max_distance:
                    continue

                obj_id = obj_ids[r]
                x1, y1, x2, y2 = detections[c]
                cx, cy = input_centroids[c]
                self.objects[obj_id]     = (cx, cy, x1, y1, x2, y2)
                self.disappeared[obj_id] = 0
                used_rows.add(r)
                used_cols.add(c)

            # unmatched existing objects
            unused_rows = set(range(D.shape[0])) - used_rows
            for r in unused_rows:
                obj_id = obj_ids[r]
                self.disappeared[obj_id] += 1
                if self.disappeared[obj_id] > self.max_disappeared:
                    self.deregister(obj_id)

            # unmatched new detections → new objects
            unused_cols = set(range(D.shape[1])) - used_cols
            for c in unused_cols:
                self.register(detections[c])

        return self.objects