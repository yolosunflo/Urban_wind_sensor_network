# TTN quick start: from the Wio to the dashboard

Everything below already works on the **team TTN account**: gateway `uwsn-gateway`,
application `uwsn-app`, end device `node-1`. 

TTN console: <https://eu1.cloud.thethings.network/console> (cluster *Europe 1*).
Antenna on before powering the gateway or the Wio, always.

## 1. Gateway: connect it to your internet

Needed whenever the gateway uses a new Wi-Fi or hotspot.

1. Power it, hold the setup button **5 s** (slow blue blink).
2. Connect to its Wi-Fi `ThinkNode-G1_XXXXXX` (no password), open **192.168.1.1** (root / root).
3. *Network → Wireless → Scan*, pick your Wi-Fi or hotspot, type its password.
   iPhone hotspot: turn on *Maximise compatibility*, use a phone name without spaces or
   accents, keep the hotspot screen open.
4. Apply with **Apply unchecked** (a plain *Save & Apply* rolls back after 90 s).
   "Device unreachable" afterwards is normal.
5. Back on your normal internet, TTN → *Gateways* → `uwsn-gateway`:
   **green dot = OK** (whatever the gateway's LED does).

## 2. Wio: join and send (factory firmware, no ST-Link)

Serial monitor: `pio device monitor -b 9600 --eol CRLF --echo`. The Wio already has its
keys; place it a few metres from the gateway, then:

```
AT+JOIN                       → +JOIN: Network joined
AT+PORT=1
AT+MSGHEX="010004007B00FA08CA08073AA000"
```
The test message = 1.23 m/s, gust 2.50, 225°, 18.50 °C, 3.6 V. Bytes 2-3 are the sequence
number (`0004`): increase it each time. Max one message per minute.
Check: TTN → *Applications* → `uwsn-app` → `node-1` → *Live data*.

## 3. Server, on your computer

Only once:
```
cd server
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/register_sensors.py --add node-1 --lat 46.5191 --lon 6.5668 --height 1 --site "desk test"
```

Each time (3 terminals, each starting with `cd server` and `source .venv/bin/activate`):

| Terminal | Command |
|---|---|
| 1. server | `export TTN_APP_ID="uwsn-app"` + `export TTN_API_KEY="NNSXS.BDS5V3ZKEQQXKLDW6ZGK7AR2UOYAMPX2EGNH4XA.H6XTRDQTVUMVNTGXL77C7VMR2ZIBAWBS4B7O34DV7GUNET32HV2A"`, then `python main.py` |
| 2. Wio | `pio device monitor -b 9600 --eol CRLF --echo` |
| 3. dashboard (optional) | `streamlit run uwsn/dashboard/app.py` |

Working = `INFO:uwsn.pipeline:stored node-1 seq 4: 1.23 m/s ...` in terminal 1.

## Downlink test (calibration, server → node)

TTN → `node-1` → *Messaging → Downlink*: FPort `2`, payload `01138800640064FFCE`, schedule.
Send one more uplink: the Wio prints `PORT: 2; RX: "01138800640064FFCE"`.

## If it fails

| Symptom | Fix |
|---|---|
| `CERTIFICATE_VERIFY_FAILED` | `pip install -r requirements.txt` (needs `certifi`) |
| `TTN refused the connection` | wrong `TTN_APP_ID` / `TTN_API_KEY` |
| `Join failed`, nothing in TTN | gateway not green (redo step 1), antenna, distance |
| `Join failed`, join request visible in TTN | keys do not match (ask Blanche) |
| `Please join network first` | `AT+JOIN` |
| `No module named ...` | `source .venv/bin/activate` |
