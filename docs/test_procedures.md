# How to Use

- Do the procedures in order: P-01, P-02, P-03, P-04, P-05, P-06, P-07, P-08, P-09, P-10, P-11, P-12, P-13, P-14, then the power design track PW-01, PW-02, PW-03, PW-04.

- Tick each box as you complete the step. A procedure is only "pass" when every step is ticked and every pass box is ticked.

- When a step fails, write the failure in the Notes line under the procedure and stop the procedure. Don't keep going, or you'll mix pass and fail evidence.

- Save the artifact files in evidence/ using the exact filename shown.

## Iteration Header

Fill this in once per iteration before starting.

- **Iteration number:** __________

- **Date:** __________

- **Firmware commit:** __________

- **Hardware revision:** __________

- **Node IDs tested:** __________

- **Person running the tests:** __________

## P-01, Reed pulse quality

What you need: test_reed build, scope (2 channels), bench supply with current limit, fan setup, handheld reference anemometer

**Steps:**

  - [ ] Power at 3.6 V, current limit 100 mA
  - [ ] Scope CH1 on reed pin, CH2 on spare GPIO (toggles once per revolution)
  - [ ] Spin cups by hand 10 revolutions; compare scope count to serial count
  - [ ] Capture one pulse at 100 µs/div; measure bounce duration
  - [ ] Fan to top speed; record 60 s of serial + scope screenshot
  - [ ] Repeat fan test at 1, 3, 5, 10 m/s
  - [ ] Cups still, no wind, 5 min; count false pulses

**Pass:**

  - [ ] Pulses/rev matches magnet count in all 10 hand-spun runs
  - [ ] Bounce duration < firmware debounce value (check the #define)
  - [ ] Top speed: pulse rate < 500 Hz
  - [ ] Top speed: firmware count = scope count
  - [ ] Zero false pulses in 5 min stationary

Save: evidence/P01_<date>_<node>.csv + one scope PNG

**Notes: ________________________________________________**
## P-02, Anemometer calibration

What you need: test_anemo build, fan, handheld reference anemometer, rigid mount (node cups and reference at same height, ≥30 cm apart)

**Steps:**

  - [ ] Mount node and reference anemometer side by side, same height
  - [ ] For each target speed [1, 2, 3, 5, 8, 12] m/s:
    - [ ] Set fan, wait 30 s
    - [ ] Read reference 3× over 10 s, record each
    - [ ] Run test_anemo 60 s, save CSV
  - [ ] Repeat the whole sequence 3× in a different order
  - [ ] Fit V = a·f + b over all points; get gain and offset
  - [ ] Load CSVs into server (check_drift(), corrected_speed_params())
  - [ ] Send gain and offset by downlink (P-10)
  - [ ] Re-check at 3 and 8 m/s only

**Pass:**

  - [ ] At every fan setting after calibration: |node − reference| ≤ 0.3 + 0.03 × reference (m/s)
  - [ ] Rotor starts at ≤ 0.3 m/s when raising fan slowly from 0
  - [ ] Pulse rate at 12 m/s < 500 Hz
  - [ ] Tested speeds and untested ranges written in the run log

Save: evidence/P02_<date>_<node>.csv + one fit plot

**Notes: ________________________________________________**
## P-03, Wind vane angle readout + magnet tolerance

What you need: test_as5600 build, turntable with degree markings (or printed angle scale), shims for 0.5 mm gap steps, serial terminal

**Steps:**

  - [ ] Turntable to 0°, record raw angle (3 samples, middle one)
  - [ ] Rotate 15° steps to 360°, record raw angle at each step
  - [ ] Extra stops every 5° between 345° and 15°
  - [ ] At 0/90/180/270°: increase magnet gap by 0.5 mm up to +2 mm; record angle + status bits at each gap
  - [ ] At same 4 angles: move magnet sideways ±1 mm in 0.5 mm steps; record angle each time
  - [ ] Send north offset by downlink; re-check 4 angles

**Pass:**

  - [ ] Raw angle monotonic over 0–360° (no adjacent 15° step differs by > 20°)
  - [ ] Correct 0°/360° crossing (no jump; e.g. 359° → 0° or 1°, not 180°)
  - [ ] Heading error ≤ ±10° after offset at all 4 check angles
  - [ ] Usable magnet gap window written down
  - [ ] Stationary 5 min: no reported angle changes > 5°

Save: evidence/P03_angles.csv + evidence/P03_gap.csv

**Notes: ________________________________________________**
## P-04, Temperature readout

What you need: test_temp build, reference thermometer, fridge (optional), the actual cable length used in final assembly

**Steps:**

  - [ ] Node and reference in same air, ≥5 cm apart, out of direct sunlight
  - [ ] Log both 10 min at 1 Hz
  - [ ] Move both to fridge (~4 °C), wait 15 min, repeat 10 min log
  - [ ] Bring back to room, wait 15 min, repeat 10 min log
  - [ ] Compute offset = mean(T_node) − mean(T_ref) at each temperature
  - [ ] Send offset by downlink; repeat room-temperature log

**Pass:**

  - [ ] |T_node − T_ref| ≤ 0.5 °C at every tested temperature (after offset)
  - [ ] Node standard deviation ≤ 0.1 °C over 10 min at stable temperature
  - [ ] 100% of reads succeeded (no missing samples)
  - [ ] Zero CRC errors over the whole run

Save: evidence/P04_<date>_<node>.csv

**Notes: ________________________________________________**
## P-05, Power-on and self-test

What you need: the normal firmware build (the one that runs in the field), all sensors at final cable lengths, bench supply

**Steps:**

  - [ ] Power-cycle 10×; record serial banner each time
  - [ ] Leave powered 60 min with gateway on; count resets
  - [ ] Repeat 10× power-cycle at 3.3 V
  - [ ] Repeat 60 min run at 3.3 V
  - [ ] Repeat 10× power-cycle at 3.8 V
  - [ ] Repeat 60 min run at 3.8 V

**Pass:**

  - [ ] 10 / 10 boots succeed at 3.3 V, 3.6 V, 3.8 V
  - [ ] All sensors detected on every boot
  - [ ] Zero resets in 60 min at every voltage

Save: evidence/P05_<date>_<node>.log

**Notes: ________________________________________________**
## P-06, Aggregation and fault flags

What you need: test_burst build with RAW_DUMP=1, a script that recomputes the aggregate from raw samples (must not use the node's own summary)

**Steps:**

  - [ ] Run one normal burst; save raw samples + node summary
  - [ ] Run script; compare to node summary field by field
  - [ ] Repeat 5× under different conditions (no wind, fan on, several vane angles, one direction crossing 0/360°)
  - [ ] Fault: unplug anemometer mid-burst
  - [ ] Fault: unplug temperature sensor mid-burst
  - [ ] Fault: hold vane still for whole burst
  - [ ] Fault: block cups with fan on
  - [ ] Fault: force implausible value from firmware
  - [ ] Fault: disconnect 1-wire during read
  - [ ] For each fault: check flag set, uplink sent, server records flag

**Pass:**

  - [ ] Script vs node summary agree for all healthy bursts (within 0.01 m/s or 0.1°)
  - [ ] Direction circular mean correct across 0°/360°
  - [ ] Every fault sets its flag and the uplink still goes out with that flag
  - [ ] No fault makes the node hang or reset

Save: evidence/P06_bursts.csv + evidence/P06_faults.csv

**Notes: ________________________________________________**
## P-07, Timing and duty cycle

What you need: test_timing build (GPIO toggled at burst start/end and TX start/end), scope with 2 channels

**Steps:**

  - [ ] Scope CH1 = burst GPIO, CH2 = TX GPIO; 10 s/div; capture 5 min
  - [ ] Measure burst duration (CH1 high)
  - [ ] Measure sleep duration (CH1 low)
  - [ ] Measure TX on-time (CH2 high)
  - [ ] Compare to WINDOW_S and BURST_S in firmware
  - [ ] Run 60 min; overlay all bursts; check jitter
  - [ ] Gateway off; run 30 min; check retry behaviour, resets, lock-up

**Pass:**

  - [ ] Burst and sleep within ±5% of configured values
  - [ ] Jitter over 60 min < 1 s
  - [ ] TX on-time matches LoRaWAN regional parameter for the SF used
  - [ ] Gateway off: no reset, no lock-up, bounded retries

Save: evidence/P07_timing.csv + one scope PNG

**Notes: ________________________________________________**
## P-08, Payload integrity

What you need: test_payload build, LoRaWAN decoder (server or local), server log access

**Steps:**

  - [ ] For each field (speed, direction, temperature, flags, node_id, version):
    - [ ] Set to minimum, send, decode, record
    - [ ] Set to maximum, send, decode, record
    - [ ] Set to mid value, send, decode, record
  - [ ] Flip one byte in a valid payload, send; record decoder response
  - [ ] Send unknown version byte; record decoder response
  - [ ] Send 10 random valid payloads; compare every field

**Pass:**

  - [ ] 100% exact round trip for all fields, all test values (the number sent = the number decoded)
  - [ ] Byte-flipped payload rejected or flagged, never silently accepted
  - [ ] Unknown version rejected with error message naming the unsupported version

Save: evidence/P08_roundtrip.csv + evidence/P08_negative.log

**Notes: ________________________________________________**
## P-09, Uplink reception and identity

What you need: ≥2 nodes registered, gateway on, normal firmware, device serial log (with TX timestamps), server uplink log

**Steps:**

  - [ ] Power all nodes at the same time
  - [ ] Let ≥20 scheduled uplinks run (at WINDOW_S = 600: 200 min)
  - [ ] Export server uplink log
  - [ ] From device log: count actual transmission attempts per node
  - [ ] From server log: count receptions per node
  - [ ] Check 10 received frames: decoded fields vs device log

**Pass:**

  - [ ] Received / attempted ≥ 95% per node
  - [ ] Every received frame attributed to correct node (no cross-attribution)
  - [ ] Decoded fields match device log for all 10 checked frames

Save: evidence/P09_uplinks.csv + evidence/P09_summary.txt

**Notes: ________________________________________________**
## P-10, Downlink, configuration, persistence

What you need: P-09 passing, firmware that accepts a calibration downlink, network server with downlink ability

**Steps:**

  - [ ] Send calibration downlink with known values
  - [ ] Wait for next uplink; confirm node reports new values
  - [ ] Power-cycle node; confirm values still applied
  - [ ] Send interval-change downlink; confirm timing changed
  - [ ] Send malformed downlink; confirm ignored safely

**Pass:**

  - [ ] Downlink takes effect after next uplink (not immediately)
  - [ ] Values survive power-cycle
  - [ ] Malformed downlink: previous config kept, error logged, no reset

Save: evidence/P10_<date>_<node>.log

**Notes: ________________________________________________**
## P-11, Failure injection

What you need: test_fault build (or normal firmware + serial fault hooks), gateway on, bench supply with adjustable current limit

Steps: Reset node between cases.

  - [ ] Case 1: unplug each sensor before boot
  - [ ] Case 2: unplug each sensor mid-run
  - [ ] Case 3: vane held, cups blocked, 3 bursts
  - [ ] Case 4: implausible value injected, 3 bursts
  - [ ] Case 5: gateway off 30 min, then on
  - [ ] Case 6: PSU 3.6 V → 3.0 V over 2 min → back
  - [ ] Case 7: current limit 30 mA during one TX
  - [ ] Case 8: power-cycle during a burst

**Pass:**

  - [ ] No hang, no watchdog loop, no silent data loss
  - [ ] Recovery within one burst after fault removed
  - [ ] Every fault visible as flag on server
  - [ ] Case 7: survives, or resets cleanly and rejoins within 2 bursts; config not corrupted

Save: evidence/P11_<date>_<node>_<case>.log

**Notes: ________________________________________________**
## P-12, Power profile

What you need: normal firmware, current logger (≥1 kHz, µA resolution) or scope + precision shunt, bench supply at battery voltage (3.6 V for typical Li-SOCl2)

Measurement point: current logger goes between the bench supply and the boost converter input, so the boost's own draw is included and you see the total system drain on the battery.

**Steps:**

  - [ ] PSU at 3.6 V, verified with multimeter
  - [ ] Logger in series between PSU and boost converter input
  - [ ] Run node: join, ≥5 bursts, ≥5 TX
  - [ ] Log continuously ≥60 min
  - [ ] Compute I_avg = Σ(I_k · Δt_k) / Σ(Δt_k)
  - [ ] Identify sleep, burst, TX-peak levels
  - [ ] Compare to PW-02 prediction

**Pass:**

  - [ ] Continuous log, no gaps > 1 s
  - [ ] Three levels clearly identifiable
  - [ ] I_avg reported with uncertainty
  - [ ] No unexpected resets
  - [ ] Measured I_avg within 10% of PW-02 prediction (or mismatch documented)

Save: evidence/P12_current.csv + evidence/P12_summary.txt

**Notes: ________________________________________________**
## P-13, Range and link budget

What you need: normal firmware, RSSI/SNR visible (server or serial), RF attenuator set (0, 5, 10, 15, 20 dB) or walk-away path

**Steps:**

  - [ ] Same room, 10 uplinks, record RSSI/SNR
  - [ ] 5 dB attenuator, 10 uplinks, record
  - [ ] 10 dB attenuator, 10 uplinks, record
  - [ ] 15 dB attenuator, 10 uplinks, record
  - [ ] 20 dB attenuator, 10 uplinks, record
  - [ ] Walk-away (if possible): 10, 50, 100, 300 m line of sight
  - [ ] Log SF per uplink

**Pass:**

  - [ ] RSSI monotonic with attenuation (no plateaus or jumps)
  - [ ] Packet delivery ratio ≥ 95% at required field distance
  - [ ] SF and TX power logged correctly for every uplink

Save: evidence/P13_link.csv

**Notes: ________________________________________________**
## P-14, Short field deployment

What you need: 2 nodes with normal firmware, gateway, outdoor mounts, laptop with server log, handheld thermometer (optional)

**Steps:**

  - [ ] Install 2 nodes ≥10 m apart; gateway fixed
  - [ ] Record positions, height, orientation, weather
  - [ ] Run ≥3 h 20 min continuous
  - [ ] Export uplinks per node
  - [ ] Plot speed / direction / temperature per node
  - [ ] Handheld thermometer spot checks: 3 per node

**Pass:**

  - [ ] Both nodes ran full duration
  - [ ] ≥19/20 scheduled uplinks received per node
  - [ ] Temperature within 3 °C of handheld reference at spot checks
  - [ ] Direction not frozen
  - [ ] Speed not stuck at 0 when wind is clearly present
  - [ ] No resets, no config loss
  - [ ] Report says explicitly this does not prove weather resistance

Save: evidence/P14_uplinks.csv + evidence/P14_plots.png + evidence/P14_installation.md

**Notes: ________________________________________________**
# Power Design Track

These are design procedures, not pass/fail gates on the node. They feed the battery decision. All power measurements are taken on the battery side of the boost converter (between bench supply/battery and boost input), so the boost's own consumption is included.
## PW-01, Measure the charge used by each mode

What you need: normal firmware + ability to force each mode, current logger or scope + shunt, between bench supply and boost converter input

**Steps:**

  - [ ] Capture ≥60 s pure sleep current
  - [ ] Capture ≥10 bursts (sampling window, sensors active)
  - [ ] Capture ≥10 TX events at each candidate SF
  - [ ] Capture one full join procedure
  - [ ] For each capture: extract average current, duration, charge (mAh/event)

Save: evidence/PW01_summary.csv with columns mode, I_mean_mA, duration_s, charge_mAh

**Notes: ________________________________________________**
## PW-02, Size the battery

What you need: PW-01 summary, target deployment life (e.g. 12 months), usable-fraction values for candidate chemistries (Li-SOCl2 ≈ 0.7, Li-ion ≈ 0.8, alkaline cold ≈ 0.5)

**Steps:**

  - [ ] E_window = N_bursts · Q_burst + N_tx · Q_tx + Q_sleep · T_window (mAh, T_window in hours)
  - [ ] E_day = (86400 / WINDOW_S) · E_window
  - [ ] I_day = E_day / 24
  - [ ] C = I_day · 24 · 30 · L / η (L months, η usable fraction)
  - [ ] Build table: config × (I_day, C for 6/12/24 months)

**Design gates:**

  - [ ] Model reproduces measured I_avg from P-12 within ±10%
  - [ ] ≥1 config meets 12-month target with a cell that fits the enclosure
  - [ ] Recommended config documented with its trade-off (energy vs link margin)

Save: evidence/PW02_energy_model.csv + recommendation

**Notes: ________________________________________________**
## PW-03, Check the chosen battery can supply TX peak

What you need: PW-01 TX captures, datasheet for each candidate cell (max pulse current, internal resistance at 25 °C and cold, capacity)

**Steps:**

  - [ ] From PW-01, extract TX peak current and pulse duration
  - [ ] From datasheet, extract cell's max pulse current and internal resistance
  - [ ] Compute sag: ΔV = I_peak · R_internal at 25 °C
  - [ ] Compare to MCU brown-out threshold − 200 mV safety margin
  - [ ] If too large, compute bulk cap: C ≥ I_peak · t_pulse / ΔV_allowed
  - [ ] Repeat sag at coldest expected temperature

**Design gates:**

  - [ ] Cell pulse current rating ≥ 2× TX peak
  - [ ] Sag at cold leaves ≥ 200 mV above brown-out, with bulk cap sized
  - [ ] If neither holds, shortlist revised

Save: evidence/PW03_battery_sag.md

**Notes: ________________________________________________**
## PW-04, Choose sampling / packaging / TX strategy

What you need: PW-02 model, link margin from P-13, application data-resolution requirement

**Steps:**

  - [ ] Grid: WINDOW_S ∈ {60, 300, 600, 1800, 3600}, BURST_S ∈ {30, 60, 120, 300}, SF ∈ {7, 9, 12}, TX power ∈ {min from P-13, max}
  - [ ] For each combination, compute E_day and C for 12 months
  - [ ] Cross out combinations that fail P-13 link margin
  - [ ] Cross out combinations below required data resolution
  - [ ] Rank remaining by E_day; pick top 1–2

**Design gates:**

  - [ ] ≥3 configurations survive all constraints
  - [ ] Recommended config justified against data resolution and link margin, not just energy
  - [ ] Chosen WINDOW_S, BURST_S, SF, TX power written into firmware config, referenced by P-07, P-12, P-14

Save: evidence/PW04_config_sweep.csv + evidence/PW04_recommendation.md

**Notes: ________________________________________________**
