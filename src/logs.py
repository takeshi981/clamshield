import os
from datetime import datetime

def save_log(output):
    log_dir = os.path.expanduser("~/.local/share/clamshield/logs")
    os.makedirs(log_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    log_path = os.path.join(log_dir, f"{timestamp}.log")

    with open(log_path, "w", encoding="utf-8") as f:
        f.write(output)

    return log_path
