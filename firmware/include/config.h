#pragma once
#include <stdint.h>

// ---- Which board are you about to flash? (the ONLY line to change between boards) ----
#define NODE_ID            1      // 1 = node-1, 2 = node-2, 3 = node-3 (TTN end device names)

// ---- LoRaWAN keys (TTN: uwsn-app -> End devices -> node-x -> Overview) ----
static const uint64_t JOIN_EUI = 0x526973696E674846;   // also called AppEUI, same for all our nodes
#if NODE_ID == 1
#define NODE_NAME          "node-1"
static const uint64_t DEV_EUI  = 0x2CF7F12082603FE6;
static const uint8_t  APP_KEY[] = { 0xB2, 0x2E, 0xF6, 0x96, 0x74, 0x03, 0x97, 0x5E,
                                    0x60, 0x51, 0xED, 0xD7, 0xEE, 0xEC, 0xBA, 0x6F };
#elif NODE_ID == 2
#define NODE_NAME          "node-2"
static const uint64_t DEV_EUI  = 0x2CF7F12082600606;
static const uint8_t  APP_KEY[] = { 0x66, 0x0E, 0xF7, 0xB4, 0x0F, 0xA0, 0xA4, 0x6C,
                                    0x95, 0xEE, 0x71, 0xA4, 0xB3, 0xCA, 0x2F, 0xE8 };
#elif NODE_ID == 3
#define NODE_NAME          "node-3"
static const uint64_t DEV_EUI  = 0x2CF7F12082600704;
static const uint8_t  APP_KEY[] = { 0xB4, 0x8A, 0xD5, 0xD0, 0xBD, 0xE5, 0x91, 0x8F,
                                    0xB3, 0x1E, 0xA1, 0x97, 0x3C, 0x5E, 0x71, 0x05 };
#else
#error "NODE_ID must be 1, 2 or 3 (config.h). New node: register it in TTN, add a branch here."
#endif
// LoRaWAN 1.0.x: the network key is the same as APP_KEY (see Transport.cpp)

// ---- Anemometer selection ----
// We only use our own anemometer (ANEMO_PULSE). The analog driver is kept for reference.
#define ANEMO_ANALOG       1      // two analog voltage outputs (speed + vane)
#define ANEMO_PULSE        2      // our own: reed switch + AS5600
#define ANEMOMETER_TYPE    ANEMO_PULSE

// ---- Hardware: Seeed LoRa-E5 mini (STM32WLE5JC) ----
// Do NOT use PA4, PA5 (RF switch), PB0 (radio TCXO), PB13 (BOOT button), PA13/PA14 (SWD).
#define PIN_I2C_SDA        PA15   // I2C2, AS5600 only
#define PIN_I2C_SCL        PB15
#define PIN_TEMP_ONEWIRE   PB10   // DS18B20 data (1-Wire), marked D10 on the board
#define PIN_REED           PB4    // marked A4 on the board (any free pin with interrupt)
// How the reed switch is wired (see the team schematic):
// 1 = reed between 3V3 and the pin, external 10 kOhm pull-down to GND -> pin goes HIGH when the magnet passes
// 0 = reed between the pin and GND, internal pull-up -> pin goes LOW when the magnet passes
#define REED_ACTIVE_HIGH   1
#define PIN_ANEMO_POWER    -1     // AS5600 on the 3V3 rail, not power-gated
#define PIN_BATTERY_ADC    PB3    // marked A3 on the board; ADC input: battery + -> R1 -> PB3 -> R2 -> GND

// Analog anemometer only (not wired on our board, kept for reference)
#define PIN_SPEED_ADC      -1
#define PIN_DIR_ADC        -1
#define PIN_SENSOR_POWER   -1

#define ADC_BITS           12
#define ADC_VREF           3.3f   // volts (3V3 rail of the board)
#define BATTERY_DIVIDER    2.0f   // (R1 + R2) / R2, e.g. two 1 MOhm resistors
#define BATTERY_ADC_AVG    8      // ADC readings averaged per battery measurement

// ---- Power ----
// 1 = real deep sleep (STOP2) between windows: needed for battery life.
// 0 = plain wait instead (board stays awake): for desk tests, while deep sleep does not wake
//     up yet on our board (test_board stopped after the first deep sleep, Dec 2026).
#define USE_DEEP_SLEEP     0

// ---- Demo mode (presentations) ----
// 1 = one uplink every 15 s, so the dashboard moves while we talk. Server: UWSN_MODE=demo.
// 0 = normal 10-min windows. Do NOT leave a node in demo mode for hours (TTN fair use).
#define DEMO_MODE          1

// ---- Sampling / aggregation (only these numbers are typed by hand) ----
#define SAMPLE_PERIOD_MS   1000   // internal sampling at 1 Hz
#if DEMO_MODE
#define WINDOW_S           15     // MUST match window_s on the server (UWSN_MODE=demo, or UWSN_WINDOW_S=15)
#define BURST_S            9      // 9 samples: the LoRaWAN send + RX windows take ~6 s
#else
#define WINDOW_S           600    // one uplink per window (MUST match window_s in server/uwsn/config.py)
#define BURST_S            300    // how long we sample inside a window (<= WINDOW_S, saves battery)
#endif
#define SENSOR_WARMUP_MS   2000   // analog anemometer warm-up after power-on

// Derived values: use these, never retype the numbers
#define WINDOW_MS          (WINDOW_S * 1000UL)
#define BURST_MS           (BURST_S * 1000UL)
#define SAMPLES_PER_BURST  (BURST_MS / SAMPLE_PERIOD_MS)
static_assert(BURST_S <= WINDOW_S, "the sampling burst must fit inside the window");
static_assert(BURST_MS % SAMPLE_PERIOD_MS == 0, "BURST_S must be a whole number of sample periods");
static_assert(SAMPLES_PER_BURST <= 65535, "sample counters are uint16");

// ---- Quality thresholds of one window ----
#define MIN_SAMPLE_RATIO   0.8f   // fewer good samples than this share of SAMPLES_PER_BURST -> Q_FEW_SAMPLES
#define SENSOR_FAULT_RATIO 0.5f   // more failed reads than this share -> Q_SENSOR_FAULT (wind unusable)

// ---- Analog anemometer ----
#define ANEMO_ADC_AVG          8   // ADC readings averaged per sample
#define ANEMO_ADC_RAIL_MARGIN  20  // counts below full scale considered "stuck at rail" (fault)

// ---- Our anemometer (reed switch + AS5600) ----
#define REED_DEBOUNCE_US   2000   // ignore edges closer than this (contact bounce); caps at 500 Hz
#define AS5600_I2C_ADDR    0x36   // fixed I2C address of the AS5600
#define AS5600_STARTUP_MS  10     // power-up time before the first I2C read

// ---- Plausibility limits (on-node sanity check) ----
#define SPEED_MAX_MS       60.0f
#define LOW_BATTERY_V      3.3f

// ---- Uplink payload scaling (fixed-point, see docs/payload_format.md) ----
#define PAYLOAD_VERSION    1
#define UPLINK_PORT        1
#define SPEED_LSB_MS       0.01f   // uint16 -> 0 .. 655.35 m/s
#define DIR_LSB_DEG        0.1f    // uint16 -> 0 .. 359.9 deg
#define DIR_NA             0xFFFF  // meanDir when the window has no direction (AS5600 missing): speed still valid
#define STD_LSB_MS         0.05f   // uint8  -> 0 .. 12.75 m/s
#define TEMP_LSB_C         0.01f   // int16  -> -327.68 .. 327.67 C
#define BATTERY_OFFSET_V   2.0f
#define BATTERY_LSB_V      0.01f   // uint8  -> 2.00 .. 4.55 V

// ---- Downlink: calibration commands (see docs/payload_format.md) ----
#define DOWNLINK_PORT        2
#define DOWNLINK_MAX_SIZE    64     // bigger than any command we accept
#define CMD_SET_CALIB        0x01   // 9 bytes: cmd, gain, speed offset, dir offset, temp offset
#define CMD_RESET_CALIB      0x02   // 1 byte: back to the defaults
#define CMD_RESTART_SENSORS  0x03   // 1 byte: look for the sensors again (I2C + 1-Wire), TTN session kept
#define CMD_REBOOT           0x04   // 1 byte: restart the whole board, like the reset button (joins TTN again)
#define DOWNLINK_CALIB_SIZE  9
#define CALIB_GAIN_LSB       0.0001f  // uint16 -> 0 .. 6.5535 m/s per Hz
#define CALIB_OFFSET_LSB_MS  0.001f   // int16  -> +-32.767 m/s
#define CALIB_DIR_LSB_DEG    0.1f     // int16  -> +-3276.7 deg (server sends -180..180)
#define CALIB_TEMP_LSB_C     0.01f    // int16  -> +-327.67 C
#define CALIB_EEPROM_ADDR    0        // where the calibration is stored in the emulated EEPROM

// ---- Temperature sensor (DS18B20, 1-Wire, TO-92 package, no breakout board) ----
// VDD on 3V3, GND, DATA on PIN_TEMP_ONEWIRE + 4.7 kOhm pull-up between DATA and 3V3.
#define TEMP_RESOLUTION_BITS  10
#define TEMP_CONVERSION_MS    188     // max conversion time at 10 bits
#if DEMO_MODE
#define TEMP_SAMPLE_EVERY_N   5       // short burst: still 3 temperature reads per window
#else
#define TEMP_SAMPLE_EVERY_N   10      // read temperature every N wind samples (it changes slowly)
#endif
#define TEMP_MIN_C           -20.0f
#define TEMP_MAX_C            60.0f
static_assert(TEMP_RESOLUTION_BITS >= 9 && TEMP_RESOLUTION_BITS <= 12, "DS18B20: 9 to 12 bits");
static_assert(TEMP_CONVERSION_MS < SAMPLE_PERIOD_MS, "a temperature read must fit in one sample period");

// ---- Stuck-sensor detection (TBD: tune with field data) ----
#define STUCK_MIN_SPEED_MS   1.0f   // above this speed the vane always moves a little
#define STUCK_DIR_TOL_DEG    1.0f   // smaller change = vane did not move
#if DEMO_MODE                       // only 9 samples per window: the frozen-vane check never triggers
#define STUCK_VANE_N         10
#define STUCK_CUPS_MOVES     5
#else
#define STUCK_VANE_N         120    // windy samples in a row with a frozen vane -> vane stuck
#define STUCK_CUPS_MOVES     60     // vane moved this often in a window with 0 m/s the whole time -> cups/reed stuck
#endif
