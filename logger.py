import datetime
import os
from config import LOG_DIR

class BreachLogger:
    def __init__(self):
        self.log_file = os.path.join(LOG_DIR, "log.txt")

    def log(self, count, threshold, snap_path, zone_name):
        time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        msg = f"[{time}] ALERT in {zone_name} | Count: {count} | Threshold: {threshold} | Snapshot: {snap_path}"
        
        print(msg)

        with open(self.log_file, "a") as f:
            f.write(msg + "\n")