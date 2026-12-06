
import csv
from datetime import datetime
from pathlib import Path

FILE = Path(__file__).parent / "process_events.csv"

def log_step(case_id, activity):
    new_file = not FILE.exists()

    with open(FILE, "a", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)

        if new_file:
            writer.writerow(["case_id", "activity", "timestamp"])

        writer.writerow([
            case_id,
            activity,
            datetime.now().isoformat()
        ])
