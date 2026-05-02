"""
alerts.py — Alert System
=========================
Handles:
  1. Snapshot capture (OpenCV imwrite)
  2. Email alert with snapshot attached (SMTP / Gmail)
  3. SMS alert via Fast2SMS API
  4. SMS alert via Twilio API
"""

import cv2
import os
import glob
import smtplib
import datetime
import requests
from email.mime.multipart import MIMEMultipart
from email.mime.text      import MIMEText
from email.mime.image     import MIMEImage

import config


class AlertSystem:
    def __init__(self, threshold):
        self.threshold = threshold

    # ─────────────────────────────────────
    #  SNAPSHOT
    # ─────────────────────────────────────
    def save_snapshot(self, frame, count, threshold, prefix="alert"):
        ts       = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{prefix}_{ts}_count{count}.jpg"
        path     = os.path.join(config.SNAPSHOT_DIR, filename)

        # draw alert banner on snapshot
        snap = frame.copy()
        h, w = snap.shape[:2]
        cv2.rectangle(snap, (0, 0), (w, 35), (0, 0, 0), -1)
        cv2.putText(snap, f"ALERT: {count} persons | Threshold: {threshold} | {ts}",
                    (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (0, 23, 255), 1, cv2.LINE_AA)

        encode_params = [cv2.IMWRITE_JPEG_QUALITY, config.SNAPSHOT_QUALITY]
        cv2.imwrite(path, snap, encode_params)

        # cleanup old snapshots
        self._cleanup_snapshots()
        return path

    def _cleanup_snapshots(self):
        files = sorted(glob.glob(os.path.join(config.SNAPSHOT_DIR, "*.jpg")))
        while len(files) > config.SNAPSHOT_MAX_FILES:
            os.remove(files.pop(0))

    # ─────────────────────────────────────
    #  DISPATCH (called in background thread)
    # ─────────────────────────────────────
    def dispatch_alerts(self, count, threshold, snap_path, zone_name):
        results = []

        if config.EMAIL_ENABLED:
            ok, msg = self.send_email(count, threshold, snap_path, zone_name)
            results.append(("EMAIL", ok, msg))

        if config.FAST2SMS_ENABLED:
            ok, msg = self.send_fast2sms(count, threshold, zone_name)
            results.append(("Fast2SMS", ok, msg))

        if config.TWILIO_ENABLED:
            ok, msg = self.send_twilio(count, threshold, zone_name)
            results.append(("Twilio", ok, msg))

        for channel, ok, msg in results:
            status = "✓" if ok else "✗"
            print(f"  [{status} {channel}] {msg}")

    # ─────────────────────────────────────
    #  EMAIL via SMTP (Gmail / any SMTP)
    # ─────────────────────────────────────
    def send_email(self, count, threshold, snap_path, zone_name):
        try:
            ts  = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            msg = MIMEMultipart()
            msg["From"]    = config.SMTP_USER
            msg["To"]      = ", ".join(config.EMAIL_TO)
            msg["Subject"] = config.EMAIL_SUBJECT

            body = f"""
CrowdSentinel — OVERCROWDING ALERT
====================================
Zone       : {zone_name}
Count      : {count} persons
Threshold  : {threshold}
Time       : {ts}

Please take immediate action to manage the crowd.
Snapshot is attached.

— CrowdSentinel Automated System
"""
            msg.attach(MIMEText(body, "plain"))

            # attach snapshot
            if snap_path and os.path.exists(snap_path):
                with open(snap_path, "rb") as f:
                    img = MIMEImage(f.read(), name=os.path.basename(snap_path))
                msg.attach(img)

            with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT) as server:
                server.ehlo()
                server.starttls()
                server.login(config.SMTP_USER, config.SMTP_PASSWORD)
                server.sendmail(config.SMTP_USER, config.EMAIL_TO, msg.as_string())

            return True, f"Email sent to {', '.join(config.EMAIL_TO)}"

        except Exception as e:
            return False, f"Email failed: {e}"

    # ─────────────────────────────────────
    #  SMS via Fast2SMS (India)
    # ─────────────────────────────────────
    def send_fast2sms(self, count, threshold, zone_name):
        try:
            message = (
                f"ALERT: Overcrowding at {zone_name}. "
                f"Count: {count} (Limit: {threshold}). "
                f"Take immediate action. -CrowdSentinel"
            )
            url = "https://www.fast2sms.com/dev/bulkV2"
            headers = {"authorization": config.FAST2SMS_API_KEY}
            payload = {
                "route":    "q",       # quick SMS
                "message":  message,
                "language": "english",
                "flash":    0,
                "numbers":  config.FAST2SMS_NUMBERS,
            }
            resp = requests.post(url, headers=headers, data=payload, timeout=10)
            data = resp.json()
            if data.get("return"):
                return True, f"SMS sent via Fast2SMS to {config.FAST2SMS_NUMBERS}"
            else:
                return False, f"Fast2SMS error: {data}"
        except Exception as e:
            return False, f"Fast2SMS failed: {e}"

    # ─────────────────────────────────────
    #  SMS via Twilio
    # ─────────────────────────────────────
    def send_twilio(self, count, threshold, zone_name):
        try:
            from twilio.rest import Client
            client = Client(config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN)
            body = (
                f"⚠ CrowdSentinel ALERT\n"
                f"Zone: {zone_name}\n"
                f"Count: {count} / Threshold: {threshold}\n"
                f"Time: {datetime.datetime.now().strftime('%H:%M:%S')}\n"
                f"Take immediate action!"
            )
            sent = []
            for to_num in config.TWILIO_TO_NUMBERS:
                msg = client.messages.create(
                    body=body,
                    from_=config.TWILIO_FROM_NUMBER,
                    to=to_num
                )
                sent.append(msg.sid)
            return True, f"Twilio SMS sent: {sent}"
        except ImportError:
            return False, "Twilio not installed: pip install twilio"
        except Exception as e:
            return False, f"Twilio failed: {e}"