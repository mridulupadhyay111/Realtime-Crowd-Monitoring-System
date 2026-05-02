"""
config.py — CrowdSentinel Configuration (SECURE VERSION)
=======================================================
All sensitive data is loaded from environment variables.
"""

import os
from dotenv import load_dotenv

# Load .env file
load_dotenv()

# ─────────────────────────────────────────
#  CROWD DETECTION
# ─────────────────────────────────────────
CROWD_THRESHOLD        = 10
ALERT_COOLDOWN_SECONDS = 15
WARNING_RATIO          = 0.80

# ─────────────────────────────────────────
#  HOG DETECTOR SETTINGS
# ─────────────────────────────────────────
HOG_WIN_STRIDE   = (8, 8)
HOG_PADDING      = (4, 4)
HOG_SCALE        = 1.05
HOG_MEAN_SHIFT   = True

# ─────────────────────────────────────────
#  TRACKER SETTINGS
# ─────────────────────────────────────────
TRACKER_MAX_DISAPPEARED = 30
TRACKER_MAX_DISTANCE    = 80

# ─────────────────────────────────────────
#  PATHS
# ─────────────────────────────────────────
BASE_DIR     = os.path.dirname(os.path.abspath(__file__))
SNAPSHOT_DIR = os.path.join(BASE_DIR, "snapshots")
LOG_DIR      = os.path.join(BASE_DIR, "logs")

os.makedirs(SNAPSHOT_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

# ─────────────────────────────────────────
#  EMAIL ALERT (SECURE)
# ─────────────────────────────────────────
EMAIL_ENABLED  = os.getenv("EMAIL_ENABLED", "False") == "True"

SMTP_HOST      = "smtp.gmail.com"
SMTP_PORT      = 587
SMTP_USER      = os.getenv("SMTP_USER")
SMTP_PASSWORD  = os.getenv("SMTP_PASSWORD")
EMAIL_TO       = os.getenv("EMAIL_TO", "").split(",")

EMAIL_SUBJECT  = "⚠ CrowdSentinel ALERT — Overcrowding Detected"

# ─────────────────────────────────────────
#  SMS ALERT
# ─────────────────────────────────────────
SMS_ENABLED    = os.getenv("SMS_ENABLED", "False") == "True"

# ── Option A: Fast2SMS ───────────────────
FAST2SMS_ENABLED = os.getenv("FAST2SMS_ENABLED", "False") == "True"
FAST2SMS_API_KEY = os.getenv("FAST2SMS_API_KEY")
FAST2SMS_NUMBERS = os.getenv("FAST2SMS_NUMBERS")

# ── Option B: Twilio ─────────────────────
TWILIO_ENABLED       = os.getenv("TWILIO_ENABLED", "False") == "True"
TWILIO_ACCOUNT_SID   = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN    = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_FROM_NUMBER   = os.getenv("TWILIO_FROM_NUMBER")
TWILIO_TO_NUMBERS    = os.getenv("TWILIO_TO_NUMBERS", "").split(",")

# ─────────────────────────────────────────
#  SNAPSHOT SETTINGS
# ─────────────────────────────────────────
SNAPSHOT_QUALITY    = 90
SNAPSHOT_MAX_FILES  = 500