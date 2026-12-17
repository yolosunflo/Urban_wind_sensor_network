"""Restart the sensors of one or more nodes from the computer, without touching the radio.

    cd server
    python scripts/reboot_node.py node-2              # look for the sensors again (TTN session kept)
    python scripts/reboot_node.py node-1 node-3       # several nodes
    python scripts/reboot_node.py node-2 --full       # restart the whole board, like its reset button

Default: the node starts the I2C bus again and looks for the AS5600 and the DS18B20, then goes on
measuring. It stays connected to TTN. Useful when the sensors were powered after the battery.
--full: the board restarts from zero and joins TTN again; its seq restarts at 0, so the server marks
one "missing packets" flag. In both cases the calibration is kept (it is in flash).

LoRaWAN class A: the node only listens right after it sends, so the command arrives just after its
NEXT uplink (up to one window later: 10 s in demo mode, 10 min otherwise). Do not send it twice:
each command waits in the TTN queue and is run once more.
The serial monitor of the node prints "Sensors restart asked by the server" (or "Reboot ...").
"""
import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))      # so "import uwsn" works

from uwsn.calibration import CalibrationManager                    # noqa: E402
from uwsn.ingestion import send_downlink                           # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("device_ids", nargs="+", metavar="DEVICE_ID", help="TTN End device ID, e.g. node-2")
    ap.add_argument("--full", action="store_true", help="restart the whole board (joins TTN again)")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if args.full:
        cmd, what = CalibrationManager.build_reboot_downlink(), "board restart"
    else:
        cmd, what = CalibrationManager.build_restart_sensors_downlink(), "sensors restart"
    for dev in args.device_ids:
        send_downlink(dev, cmd)
        print(f"{dev}: {what} queued, it happens just after its next uplink")
    return 0


if __name__ == "__main__":
    sys.exit(main())
