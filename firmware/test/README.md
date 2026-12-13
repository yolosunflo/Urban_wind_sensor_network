# Tests

| Folder | Runs on | Command (from the project root) |
|---|---|---|
| `test_native/` | your computer, no board | `pio test -e native` |
| `hardware/` | the Wio | `pio run -e <test> -t upload`, then `pio device monitor -p <port>` |
| `../../server/tests/` | your computer | `cd server`, then `python -m pytest` |

Without a board you can also check that everything compiles: `pio run -e node -e test_radio`.

## Safety

1. **Antenna on** before powering a Wio or the gateway: transmitting without it can destroy the radio.
2. **One power source at a time**: USB-C on the desk, battery outdoors, never both.
3. ST-Link wires: **DIO, CLK, GND, RST** only (never 3V3: the Wio is powered by its USB-C).

## First time with a board (once)

The factory firmware is read-protected; remove the protection with **STM32CubeProgrammer**:
ST-LINK, Mode *Under reset*, Reset mode *Hardware reset*, **Connect** (no button with the RST wire;
"Data read failed" is normal) → **OB** tab → *Read Out Protection* **RDP = AA** → **Apply** (or
*Unlock chip*) → **Disconnect** → quit CubeProgrammer (`pio` cannot use the ST-Link while it is open).
The board no longer answers `AT` commands afterwards.

**Which node is this board?** Set `NODE_ID` at the top of `firmware/include/config.h` before
uploading (`test_radio` or `node`). The build prints `UWSN: this build joins TTN as node-X`,
and the board prints its name at start-up.

## Hardware tests, in this order

`[ OK ]` / `[FAIL]` lines give the result. Board pin names: D10 = PB10, A4 = PB4, A3 = PB3.

| Test | Connect | OK if | If not |Done ? 
|---|---|---|---|---|
| `test_board` | antenna, USB-C | supply 3.2–3.4 V, counter keeps going | nothing printed: protection still on; garbage: no `-b 9600` |    |
| `test_radio` | antenna, gateway green in TTN | `[ OK ] join`, one message per minute in TTN *Live data* | first join may fail, it retries; TTN *Resets join nonces* |    |
| `test_i2c` | AS5600 on SDA / SCL | `0x36` found | SDA/SCL swapped, no 3V3 |    |
| `test_temperature` | DS18B20: DATA on D10 + 4.7 kΩ to 3V3 | room temperature, rises when held | `not found`: wiring, resistor |  ok  |
| `test_as5600` | AS5600 + vane magnet | `magnet OK`, angle smooth 0–360° | magnet too far / close / off-centre | ok   |
| `test_reed` | reed switch A4 → GND | one turn = one pulse per magnet | double pulses: raise `REED_DEBOUNCE_US` |  ok  |
| `test_battery` | divider on A3 | within 0.05 V of a multimeter | fix `BATTERY_DIVIDER` in `config.h` |    |
| `test_bench` | everything | one CSV line per second (`pio device monitor > bench.csv`) | — |    |

full integration tests : 
1. test one full device soldered together with the gateaway, check :
   a. speed detected every ..: the speed detected correct with the real anemometer 
   b. direction detected every.. : check that we can do a full cercle 
   c. temperature detected every .. : check with the real anemometer the true temperature
   d. mechanics : check that the full prototype is stable, accrochable
   e. vent min et max detecté :
     min : prendre fan et s eloigner petit a petit voir vitesse real avec anemometre et verif que detecté
     max: rapprocher le fan le plus possible avec vitesse max et voir si detecté si tt est detecté tourner le truc le plus vite possible et voir la max obtenue 

3. 2 devices: solder another device:
     a. do the alone tests of 1 to check that the device is working well
     b. connect the 2 devices with the gateaway and check that we receive the informations of both et que valeur recap des 2 sont logiques--> limer la part ou est le AS5600
     
   

Then the real firmware: `pio run -e node -t upload`. For a message every minute instead of
10, set `WINDOW_S 60` / `BURST_S 30` in `config.h` and `window_s = 60` in
`server/uwsn/config.py` (put back 600 / 300 / 600 after). Note while testing: the vane angle
pointing north (direction offset) and the temperature difference from a thermometer.

## Known limitation

`USE_DEEP_SLEEP` is 0 in `config.h`: the board does not wake up from deep sleep yet, so it
stays awake between windows (fine on the desk, not for battery life). To be fixed before TEST-07.

If an upload says `OpenOCD init failed`: hold RST, start the upload, release it when
`Open On-Chip Debugger` appears.
