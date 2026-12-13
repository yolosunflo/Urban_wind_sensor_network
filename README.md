# Urban Wind Sensor Network

Battery-powered nodes on street lamps measure wind speed, wind direction and air temperature,
send a 10-minute summary over LoRaWAN, and a Python server checks, stores, analyses and
displays the data.

```
Wio-E5 node --radio--> gateway --> The Things Network --> server (main.py) --> SQLite --> dashboard
reed switch + AS5600 + DS18B20                                  calibration downlinks <--
```

## Where to find what

| I want to… | Go to |
|---|---|
| run the whole chain (gateway, TTN, server, dashboard) | [`docs/ttn_quickstart.md`](docs/ttn_quickstart.md) |
| flash a board, test the hardware, unit tests | [`firmware/test/README.md`](firmware/test/README.md) |
| understand the code, the payload and downlink formats | [`docs/code_documentation.md`](docs/code_documentation.md) |
| change pins, timing, thresholds, **which node a board is** (`NODE_ID`) | `firmware/include/config.h` |
| change the database, TTN app, validation limits | `server/uwsn/config.py` |
| what we must prove, and the status | [`docs/TestPlan.md`](docs/TestPlan.md) → checklists in [`docs/test_procedures.md`](docs/test_procedures.md) |
| requirements, interfaces / wiring, power budget | [`docs/Requirements.md`](docs/Requirements.md), [`docs/ICD.md`](docs/ICD.md), [`docs/PowBudg.md`](docs/PowBudg.md) |

## Bise's chat (dashboard mascot)

Click Bise, the orange mascot at the top left of the dashboard, to ask about the data. Three preset
questions always work. Free questions ("Where should I eat my lunch out of the wind?") are answered by
Apertus, the Swiss AI model, from a summary of the dashboard's data
([`server/uwsn/dashboard/bise_chat.py`](server/uwsn/dashboard/bise_chat.py)).

Free questions need a Swiss AI API key. For the Friday demo the team uses **Albert's student key**,
which he shares in the team chat. Questions use his free tokens, so keep it within the team.
To switch the chat on, on your computer, once:

```bash
cd server
python scripts/set_swissai_key.py     # paste the key from the team chat; it is hidden while you type
```

The script checks the key and saves it in `server/.streamlit/secrets.toml`. That file is in
`.gitignore`. **Never commit it and never paste the key into code or an issue: this repository is
public**, and bots collect keys from public repositories within minutes. Without a key the dashboard
works as before and Bise explains how to switch the chat on. If the key stops working, ask Albert.

## Folders

| Folder | Content |
|---|---|
| `firmware/` | C++ for the Wio-E5 mini (PlatformIO): `src/` the node, `include/` settings, `test/` tests, `tools/` simulator |
| `server/` | Python: TTN ingestion, validation, storage, analysis, calibration, Streamlit dashboard |
| `hardware/` | CAD files (vane, platform) |
| `arduino_uno_tests/` | early sensor sketches on an Arduino Uno, kept for reference |
| `docs/` | everything listed above |

## Current state (Dec 2026)

- Working: Wio → gateway → TTN → server → database → dashboard, with `test_radio` on `node-2` / `node-3`.
- In progress: sensor tests one by one, then the real firmware (`node`) with live data.
- Open: deep sleep does not wake up yet (`USE_DEEP_SLEEP 0` in `config.h`), needed before the power test.
- TTN app ID and API key are in `server/uwsn/config.py` and the node keys in `config.h`, on
  purpose (private repo, prototype).
