import cv2
import argparse
import time
import os
import datetime
import threading

from detector import PeopleDetector
from tracker  import CentroidTracker
from alerts   import AlertSystem
from logger   import BreachLogger
import config


# ─────────────────────────────────────────
# ARGUMENT PARSER
# ─────────────────────────────────────────
def parse_args():
    p = argparse.ArgumentParser(description="CrowdSentinel — Realtime Crowd Monitor")
    p.add_argument("--source", default="0", help="Video file or camera index")
    p.add_argument("--threshold", type=int, default=config.CROWD_THRESHOLD)
    p.add_argument("--no-display", action="store_true")
    return p.parse_args()


# ─────────────────────────────────────────
# OVERLAY
# ─────────────────────────────────────────
def draw_overlay(frame, objects, count, threshold, fps, zone, breach):
    h, w = frame.shape[:2]

    # Top bar
    cv2.rectangle(frame, (0, 0), (w, 50), (20, 20, 20), -1)

    cv2.putText(frame, "CrowdSentinel", (10, 20),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

    color = (0, 0, 255) if breach else (0, 255, 0)

    cv2.putText(frame, f"Count: {count}", (10, 45),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

    cv2.putText(frame, f"Threshold: {threshold}", (150, 45),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)

    cv2.putText(frame, f"FPS: {fps:.1f}", (w - 120, 20),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)

    # Draw boxes
    for obj_id, (cx, cy, x1, y1, x2, y2) in objects.items():
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        cv2.putText(frame, f"ID {obj_id}", (x1, y1 - 5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)

    # Alert banner
    if breach:
        cv2.putText(frame, "⚠ OVERCROWDING ALERT",
                    (10, h - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

    return frame


# ─────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────
def main():
    args = parse_args()

    source = int(args.source) if args.source.isdigit() else args.source
    threshold = args.threshold

    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        print("❌ Cannot open video source")
        return

    detector = PeopleDetector()
    tracker  = CentroidTracker()
    alerter  = AlertSystem(threshold)
    logger   = BreachLogger()

    last_alert_time = 0
    cooldown = config.ALERT_COOLDOWN_SECONDS

    fps_time = time.time()
    fps_count = 0
    fps = 0

    print("\n[INFO] System Started. Press Q to quit.\n")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        fps_count += 1
        if time.time() - fps_time >= 1:
            fps = fps_count / (time.time() - fps_time)
            fps_time = time.time()
            fps_count = 0

        # ── detection ──
        boxes = detector.detect(frame)

        # ── tracking ──
        objects = tracker.update(boxes)
        count = len(objects)

        # ── alert check ──
        breach = count >= threshold

        if breach:
            now = time.time()
            if now - last_alert_time > cooldown:
                last_alert_time = now

                print(f"[⚠ ALERT] Count={count} ≥ Threshold={threshold}")

                snap = alerter.save_snapshot(frame, count, threshold)
                print(f"[📷] Snapshot: {snap}")

                logger.log(count, threshold, snap, "CAM-00")

                threading.Thread(
                    target=alerter.dispatch_alerts,
                    args=(count, threshold, snap, "CAM-00"),
                    daemon=True
                ).start()

        # ── overlay ──
        frame = draw_overlay(frame, objects, count, threshold, fps, "CAM-00", breach)

        # ── display ──
        if not args.no_display:
            cv2.imshow("CrowdSentinel", frame)
            key = cv2.waitKey(1) & 0xFF

            if key == ord('q'):
                break
            elif key == ord('+'):
                threshold += 1
                print(f"Threshold → {threshold}")
            elif key == ord('-'):
                threshold = max(1, threshold - 1)
                print(f"Threshold → {threshold}")

    cap.release()
    cv2.destroyAllWindows()

    print("\n[INFO] System Stopped\n")


if __name__ == "__main__":
    main()