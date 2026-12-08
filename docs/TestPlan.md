# Verification and Test Plan

**Project:** Urban Wind Sensor Network · Proof of concept · 2 nodes (`node-2`, `node-3`) + 1 LoRaWAN gateway

## 1. What this document is

It says **what must be proven**: requirement → test → pass criterion → evidence.
It does not say how to run things:

| For | See |
|---|---|
| running the system (gateway, TTN, server, dashboard) | `docs/ttn_quickstart.md` |
| flashing a board and the hardware test programs | `firmware/test/README.md` |
| step-by-step checklists with boxes to tick (P-01 … P-14, PW-01 … PW-04) | `docs/test_procedures.md` |
| the requirements (MEC-, PER-, ELE-, FUN-, COM-, POW-, INT-) | `docs/Requirements.md` |

## 2. Overview and status

| Test | Proves | Run with | Checklist | Status (8 Dec 2026) |
|---|---|---|---|---|
| TEST-01 | rotor starts at 0.3 m/s | `test_reed`, fan, torque method | P-01 | to do |
| TEST-02 | wind-speed accuracy | `test_reed`, `test_bench`, server calibration | P-02 | to do |
| TEST-03 | wind-direction accuracy | `test_as5600`, `test_bench`, turntable | P-03 | to do |
| TEST-04 | temperature accuracy (DS18B20) | `test_temperature`, reference thermometer | P-04 | in progress |
| TEST-05 | aggregation and quality flags | `pio test -e native`, `python -m pytest`, `node` | P-05 … P-08, P-11 | unit tests pass; on-board to do |
| TEST-06 | LoRaWAN link and identity | `test_radio`, `node`, gateway, `main.py` | P-09, P-10, P-13 | chain works (Wio → TTN → database → dashboard); downlink to do |
| TEST-07 | 24 h power consumption | `node` with final timing, current logger | P-12, PW-01 … PW-04 | **blocked**: deep sleep does not wake up yet (`USE_DEEP_SLEEP 0`) |
| TEST-08 | field deployment | `node` on both boards outdoors | P-14 | to do |

Order: 01 → 02 → 03 / 04 → 05 → 06 → 07 → 08 → final report.
TEST-07 and TEST-08 use the final timing (`WINDOW_S 600`, `BURST_S 300`) and `USE_DEEP_SLEEP 1`;
the 60 s / 30 s values are for desk tries only.

**Equipment:** bench supply 3.6 V, current logger, multimeter, fan, reference anemometer,
marked turntable, reference thermometer, gateway, computer.

## 3. Tests

### TEST-01 · Starting torque and rotor
**Req.:** MEC-01 … MEC-14, PER-02. **Method:** assemble rotor, shaft, bearings, magnet; measure
bearing starting torque; raise the fan slowly next to the reference anemometer until the rotor
turns (≥ 5 trials); check one pulse per magnet with `test_reed`.
**Pass:** starts at 0.3 m/s; bearing torque < calculated aerodynamic torque; no binding; no missed
or double pulses. **Evidence:** torque values, geometry, photos, starting speeds.

### TEST-02 · Wind speed
**Req.:** PER-01, PER-02, PER-06, ELE-01 … ELE-05. **Method:** node and reference anemometer in
the fan flow at several speeds, repeated; log with `test_bench` (`pio device monitor > bench.csv`);
compute gain / offset on the server (`check_drift()`, `corrected_speed_params()`,
`build_downlink()`, `send_downlink()`); repeat with the calibrated node.
**Pass:** |V<sub>meas</sub> − V<sub>ref</sub>| ≤ 0.3 + 0.03·V<sub>ref</sub> (m/s) over the tested range;
pulse rate below the 500 Hz debounce limit. Untested ranges listed in the report.

### TEST-03 · Wind direction
**Req.:** PER-03, PER-04, ELE-06 … ELE-08. **Method:** vane on a marked turntable, define 0°,
turn through 360° in steps (incl. around 0° / 360°) with `test_as5600`; send the north offset by
downlink; re-check known angles.
**Pass:** full 0–360° covered, error ≤ ±10°, clean 0° / 360° transition.

### TEST-04 · Temperature
**Req.:** PER-05, ELE-09. **Method:** DS18B20 (`test_temperature`) next to a reference thermometer
at several temperatures; note the offset, send it by downlink, re-check.
**Pass:** |T<sub>meas</sub> − T<sub>ref</sub>| ≤ 0.5 °C (in the conditions available during the PoC).

### TEST-05 · Processing and quality flags
**Req.:** FUN-04 … FUN-06, PER-08 … PER-10, ELE-14. **Method:** `pio test -e native` and
`python -m pytest` (incl. `test_end_to_end.py`); then a real node: compare each uplink (printed
in the monitor by `node`) with its burst; check circular direction averaging; unplug a sensor and
check the flags (sensor fault, temp fault, few samples, stuck) and the server validation.
**Pass:** one record per window; aggregates match; node name from TTN and server timestamp present;
invalid data flagged.

### TEST-06 · LoRaWAN
**Req.:** COM-01 … COM-07, FUN-07 … FUN-09. **Method:** both nodes running at the same time; compare
sent (`seq` in the monitor) and stored (`stored node-X seq …` from `main.py`) messages; check the
message went through `uwsn-gateway` (TTN *Live data* → `rx_metadata`); send a calibration downlink,
check it is applied after the next uplink and kept after a reset.
**Pass:** each message attributed to the right node; P<sub>success</sub> = N<sub>received</sub> / N<sub>sent</sub> ≥ 95 %;
downlink applied and persistent.

### TEST-07 · Power (24 h)
**Req.:** POW-01 … POW-07. **Prerequisite:** deep sleep working (`USE_DEEP_SLEEP 1`), ST-Link
unplugged. **Method:** 3.6 V bench supply, current logger in series (≥ 10 Hz), final timing, 24 h.
Report I<sub>avg</sub> = Σ I<sub>k</sub>Δt<sub>k</sub> / Σ Δt<sub>k</sub>, sampling / sleep / TX levels and TX peak; compare with
`docs/PowBudg.md` (scenarios A / B).
**Pass:** 24 h without reset; levels identified; average quantified (0.45 mA is a benchmark, not a
pass/fail limit).

### TEST-08 · Field deployment
**Req.:** INT-01 … INT-06, COM-01 … COM-06. **Method:** both nodes and the gateway outdoors, final
timing, ≥ 3 h 20 min (20 windows per node); record positions (`register_sensors.py`) and conditions.
**Pass:** ≥ 19 of 20 messages per node; data every ~10 min; plausible, comparable trends.
Long-term weather resistance is not covered.

## 4. Final report

Per test: procedure done, measured vs reference values, pass / fail per requirement, calibration
curves, 24 h current profile vs PowBudg, packet statistics, field notes, and the requirements not
verified with the reason. A requirement that needs a physical check cannot pass on a calculation alone.
