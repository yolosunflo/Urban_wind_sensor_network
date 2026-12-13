# Quick start: from the Wio to the dashboard

Team TTN account (login: see on whatsapp): gateway `uwsn-gateway`, application `uwsn-app`,
nodes `node-1`, `node-2`, `node-3`. Console: <https://eu1.cloud.thethings.network/console>.
**Antenna on before powering the gateway or a Wio, always.**

## How it fits together

```
the Wio communicates to the gateway by radio
the gateway is connected to internet and communicates with TTN.
the database is updated by main.py (fetches the data from TTN)
the dashboard fetches the data from the database
```
- **Uploading code** needs the **ST-Link**.
  After that the Wio only needs **power** (USB-C or battery): the program stays on the chip.
- **Run:** Wio on USB-C only = **live output** in the serial monitor.
- Only `test_radio` and the real firmware `node` use the radio; sensor tests only print for now.
- Gateway connected (**green dot** in TTN) → messages in *TTN → Live data*.
- **`python main.py` must run** to store them in the database / dashboard, otherwise they are lost.
- RST after an upload is optional (the program starts by itself); it only replays the output.

## 1. One-time setup on laptop

Python environment (kept outside the project folder, so iCloud / OneDrive cannot break it):

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| create | `python3 -m venv ~/venvs/uwsn` | `python -m venv $HOME\venvs\uwsn` |
| **activate** (every new terminal) | `source ~/venvs/uwsn/bin/activate` | `& $HOME\venvs\uwsn\Scripts\Activate.ps1` |

Then, activated, in `server/`: `pip install -r requirements.txt`.
PlatformIO: install the VS Code extension; `pio` commands run from the project root.

## 2. Gateway: connect it to your internet (only when the Wi-Fi / hotspot changes)

1. Power it, hold the setup button **5-10 s** (slow blue blink).
2. Join its Wi-Fi `ThinkNode-G1_XXXXXX`, open **192.168.1.1** (root / root).
3. *Network → Wireless → Scan*, pick your Wi-Fi / hotspot. iPhone: *Maximise compatibility* on.
4. *LoRaWAN → Packet Forwarder*: mode **Semtech UDP**, server `eu1.cloud.thethings.network`,
   ports **1700 / 1700**.
5. Save with **Apply unchecked** ("Device unreachable" afterwards is normal), then *System → Reboot*.
6. TTN → *Gateways* → `uwsn-gateway`: **green dot = OK** (whatever the gateway's LED does).

## 3. Each session: 3 terminals

**Terminal 1, server**:

Activate the environment (see 1.), then:
```
cd server
python main.py
```
→ `Connected, subscribed to ...`, then one `stored node-3 seq ...` line per message.

**Terminal 2, Wio** (project root, ST-Link plugged in). First set `NODE_ID` (1, 2 or 3) at the top of
`firmware/include/config.h` for the board you are flashing; the build prints `joins TTN as node-X`.
```
pio run -e test_radio -t upload     # must end with [SUCCESS]
pio device list                     # find the Wio's port
pio device monitor -p <port>        # Ctrl+C to quit
```
Port: macOS `/dev/cu.usbserial-XXXX`, Linux `/dev/ttyUSB0`, Windows `COM3` (the one that
disappears when you unplug the Wio's USB-C). Other tests: replace `test_radio` by
`test_board`, `test_temperature`, `test_i2c`, `test_as5600`, `test_reed`, or `node`. 

**Terminal 3, dashboard** (activate the environment, then):
```
cd server
streamlit run uwsn/dashboard/app.py
```
→ <http://localhost:8501>, reload the page to see new data.

Databases: `server/uwsn/config.py` (`UWSN_MODE`: `fake`, `live`, `demo`, `final`; default `live`). `demo` = one uplink every 30 s: flash the node with `DEMO_MODE 1` in `firmware/include/config.h`.
New node in the database (once): `python scripts/register_sensors.py --add node-3 --lat 46.5184 --lon 6.5683 --height 2 --site "..."`.

## Boards still on the factory firmware (no ST-Link): AT commands

`pio device monitor -p <port> -b 9600 --eol CRLF --echo`, then **one command at a time**:
```
AT+JOIN                                   → +JOIN: Network joined
AT+PORT=1
AT+MSGHEX="010004007B00FA08CA08073AA000"  → 1.23 m/s, gust 2.50, 225°, 18.50 °C
```
Bytes 2-3 (`0004`) = sequence number: increase it each time. Max 1 message per minute.
A flashed board no longer answers `AT`.

## If it fails

| Symptom | Fix |
|---|---|
| `[FAIL] join` | gateway not green; it retries at each send. Gateway green, wait 5 minutes, it takes time to connect. Still failing: TTN → node → *Settings → Network layer → Advanced → Resets join nonces* |
| `rssi` around -110 | received by another TTN gateway, not ours: check our gateway's green dot |
| `No module named ...` | environment not activated |
| `CERTIFICATE_VERIFY_FAILED` | `pip install -r requirements.txt` |
| dashboard shows nothing | `main.py` and dashboard must use the same database (`UWSN_MODE`) |
