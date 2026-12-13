"""Keep writing FAKE measurements into the fake database, so the dashboard feels alive without hardware.

    cd server
    python scripts/seed_fake_data.py               # once, if fake.sqlite does not exist yet
    python scripts/live_fake_data.py               # a message from every sensor every 10 s, until Ctrl+C
    python scripts/live_fake_data.py --every 5 --scene 45

In a second terminal:  UWSN_MODE=fake streamlit run uwsn/dashboard/app.py

It plays a loop of scenes, so every state of the dashboard comes by in a few minutes:

    breeze        air moving everywhere
    hot passage   the passage goes still and warm: "Hot and still", orange pin
    gusts         strong wind: the heat is blown away
    calm          almost no wind anywhere, same temperature: "Still, not warmer"
    low battery   the rooftop sensor reports a low battery

Only the fake database is ever written (the script refuses any other file). The rows go through
the real DataValidator, like every other message.
"""
import argparse
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))      # so "import uwsn" works

from uwsn.config import Settings                                   # noqa: E402
from uwsn.models import Measurement, QualityFlag                   # noqa: E402
from uwsn.storage import Repository                                # noqa: E402
from uwsn.validation import DataValidator                          # noqa: E402

FAKE_DB = Settings.DATABASES["fake"]
SENSORS = ["uwsn-01", "uwsn-02", "uwsn-03"]          # Esplanade, Passage between buildings, Rooftop reference

# scene -> per sensor (wind speed m/s, temperature °C, battery V)
SCENES = [
    ("breeze",      {"uwsn-01": (2.8, 20.0, 3.90), "uwsn-02": (1.6, 20.4, 3.88), "uwsn-03": (4.0, 19.8, 3.86)}),
    ("hot passage", {"uwsn-01": (2.2, 20.2, 3.90), "uwsn-02": (0.3, 22.4, 3.88), "uwsn-03": (3.4, 19.9, 3.86)}),
    ("gusts",       {"uwsn-01": (6.5, 19.6, 3.90), "uwsn-02": (3.0, 20.1, 3.88), "uwsn-03": (8.2, 19.3, 3.86)}),
    ("calm",        {"uwsn-01": (0.15, 20.0, 3.90), "uwsn-02": (0.1, 20.2, 3.88), "uwsn-03": (0.2, 19.9, 3.86)}),
    ("low battery", {"uwsn-01": (2.4, 20.1, 3.90), "uwsn-02": (1.2, 20.5, 3.88), "uwsn-03": (3.6, 19.8, 3.21)}),
]
DIRECTION = {"uwsn-01": 225.0, "uwsn-02": 200.0, "uwsn-03": 235.0}      # mostly south-west


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=FAKE_DB, help="database file (default: %(default)s)")
    ap.add_argument("--every", type=float, default=10, help="seconds between messages (default: %(default)s)")
    ap.add_argument("--scene", type=float, default=60, help="seconds per scene (default: %(default)s)")
    args = ap.parse_args()

    db = Path(args.db)
    if not db.name.startswith("fake"):
        sys.exit(f"{db} is not a fake database. This script only writes files whose name starts with 'fake'.")
    if not db.exists():
        sys.exit(f"{db} does not exist yet. Run scripts/seed_fake_data.py first.")

    repo, validator, rng = Repository(str(db)), DataValidator(), np.random.default_rng()
    known = set(repo.load_sensors()["device_id"])
    sensors = [s for s in SENSORS if s in known]
    if not sensors:
        sys.exit(f"None of {SENSORS} is registered in {db}. Run scripts/seed_fake_data.py first.")

    state = {s: list(SCENES[0][1][s]) for s in sensors}           # current speed, temperature, battery
    seq, started, last_scene = 0, time.monotonic(), None
    print(f"Writing fake messages to {db} every {args.every:g} s. Stop with Ctrl+C.")
    try:
        while True:
            name, target = SCENES[int((time.monotonic() - started) // args.scene) % len(SCENES)]
            if name != last_scene:
                print(f"{datetime.now():%H:%M:%S}  scene: {name}")
                last_scene = name
            now = datetime.now(timezone.utc).replace(microsecond=0)
            for s in sensors:
                goal = target[s]
                state[s][0] += 0.55 * (goal[0] - state[s][0])              # wind eases towards the scene
                state[s][1] += 0.45 * (goal[1] - state[s][1])              # temperature a little slower
                state[s][2] = goal[2]
                speed = max(0.0, state[s][0] * (1 + rng.normal(0, 0.10)) + rng.normal(0, 0.03))
                std = 0.25 * speed + 0.05
                repo.save_measurement(validator.validate(Measurement(
                    device_id=s, ts=now, seq=seq % 65536,
                    mean_speed_ms=round(speed, 2), gust_ms=round(speed + 2.2 * std, 2),
                    mean_dir_deg=round((DIRECTION[s] + rng.normal(0, 12 + 30 / (1 + speed))) % 360, 1),
                    std_speed_ms=round(std, 2), temp_c=round(state[s][1] + rng.normal(0, 0.05), 2),
                    battery_v=round(state[s][2] + rng.normal(0, 0.004), 2), flags=QualityFlag(0))))
            seq += 1
            time.sleep(args.every)
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
