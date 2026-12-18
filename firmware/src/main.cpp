#include <Arduino.h>
#include <Wire.h>
#include "config.h"
#include "Anemometer.h"
#include "TemperatureSensor.h"
#include "Calibration.h"
#include "Aggregator.h"
#include "PayloadCodec.h"
#include "Transport.h"
#include "PowerManager.h"

using namespace uwsn;

// Anemometer driver and its calibration always go in pairs (see ANEMOMETER_TYPE in config.h)
#if ANEMOMETER_TYPE == ANEMO_ANALOG
static AnalogAnemometer  sensor(PIN_SPEED_ADC, PIN_DIR_ADC, PIN_SENSOR_POWER);
static AnalogCalibration calib;
#elif ANEMOMETER_TYPE == ANEMO_PULSE
static PulseAnemometer   sensor(PIN_REED, PIN_ANEMO_POWER);
static PulseCalibration  calib;
#endif

static TemperatureSensor tempSensor;
static LoRaWANTransport radio;
static PowerManager power;

static Aggregator agg;

// RAM is kept during deep sleep (STOP2), so seq only restarts at 0 after a reset or a
// battery change. The server sees that as one "missing packets" flag: fine for the prototype.
static uint16_t seq = 0;

/**
 * @brief (Re)starts the I2C bus and looks for the sensors. Called at start-up and by CMD_RESTART_SENSORS.
 * The radio is not touched: the TTN session stays as it is.
 */
static void startSensors() {
  static bool started = false;
  if (started) Wire.end();                   // restart: stop the bus first (never before its first begin)
  started = true;
  Wire.setSDA(PIN_I2C_SDA);                  // I2C2 of the LoRa-E5 mini
  Wire.setSCL(PIN_I2C_SCL);
  if (!sensor.begin())     Serial.println(F("Anemometer not detected"));      // windows will carry Q_SENSOR_FAULT
  else                     Serial.println(F("Anemometer OK"));
  if (!tempSensor.begin()) Serial.println(F("Temperature sensor not detected")); // windows will carry Q_TEMP_FAULT
  else                     Serial.println(F("Temperature sensor OK"));
}

/**
 * @brief Applies a calibration command from the server and keeps it in flash.
 * The node has no clock: this is the ONLY way its calibration changes.
 */
static void handleDownlink(const uint8_t* buf, size_t len) {
  if (len >= 1 && buf[0] == CMD_RESTART_SENSORS) {   // e.g. sensors powered after the battery
    Serial.println(F("Sensors restart asked by the server"));
    startSensors();
    return;
  }
  if (len >= 1 && buf[0] == CMD_REBOOT) {
    Serial.println(F("Reboot asked by the server"));
    Serial.flush();
    NVIC_SystemReset();                      // restarts from setup(): sensors detected again, TTN joined again
  }
#if ANEMOMETER_TYPE == ANEMO_PULSE
  PulseCalibParams p = calib.get();          // fields the command does not carry are kept
  if (PayloadCodec::decodeCalibration(buf, len, p)) {
    calib.set(p);
    calib.save();
    Serial.println(F("New calibration applied and saved"));
  } else {
    Serial.println(F("Unknown or invalid downlink, ignored"));
  }
#else
  (void)buf; (void)len;                      // analog anemometer: downlink calibration not implemented
#endif
}

void setup() {
  Serial.begin(115200);
  const uint32_t t0 = millis();
  while (!Serial && millis() - t0 < 2000) {}  // give the monitor time to open (USB-C only)
  Serial.println(F("\n=== UWSN " NODE_NAME " ==="));
  Serial.print(F("Window ")); Serial.print(WINDOW_S); Serial.print(F(" s, sampling ")); Serial.print(BURST_S);
  Serial.print(F(" s at ")); Serial.print(1000 / SAMPLE_PERIOD_MS); Serial.println(F(" Hz"));

#if ANEMOMETER_TYPE == ANEMO_PULSE
  if (!calib.load()) Serial.println(F("No saved calibration, using defaults"));
#endif
  startSensors();
  power.begin();
  Serial.println(F("Joining TTN..."));
  Serial.println(radio.begin() ? F("Joined") : F("LoRaWAN join failed, retried at each window"));
}

void loop() {
  // millis() only counts awake time (it stops during deep sleep), which is exactly what we
  // need: the time spent awake in this window, to sleep the rest of WINDOW_MS.
  const uint32_t windowStart = millis();

  // Sampling burst: SAMPLES_PER_BURST samples, one every SAMPLE_PERIOD_MS
  agg.reset();
  Serial.print(F("\nSampling for ")); Serial.print(BURST_S); Serial.println(F(" s..."));
  sensor.powerOn();
  uint32_t nextSample = millis();
  for (uint16_t i = 0; i < SAMPLES_PER_BURST; i++) {
    RawSample raw;
    if (sensor.read(raw)) agg.add(calib.apply(raw));
    else agg.addFault();

    if (i % TEMP_SAMPLE_EVERY_N == 0) {      // temperature changes slowly: read less often
      float t;
      if (tempSensor.read(t)) agg.addTemp(calib.applyTemp(t));
      else agg.addTempFault();
    }

    // Fixed rhythm: the time spent reading is not added on top of the period
    nextSample += SAMPLE_PERIOD_MS;
    const int32_t wait = (int32_t)(nextSample - millis());
    if (wait > 0) delay(wait);
  }
  sensor.powerOff();

  // Aggregate + flag quality
  WindAggregate wind_agg = agg.compute();
  if (power.isLow()) wind_agg.flags |= Q_LOW_BATTERY;

  // Encode + send (the downlink, if any, arrives during this call)
  uint8_t buf[UPLINK_SIZE];
  UplinkFrame frame = PayloadCodec::toFrame(wind_agg, seq++, power.readBatteryV());
  size_t encoded_message = PayloadCodec::encode(frame, buf);
  Serial.print(F("seq ")); Serial.print(frame.seq);
  Serial.print(F(": ")); Serial.print(wind_agg.meanSpeed_ms, 2);
  Serial.print(F(" m/s (gust ")); Serial.print(wind_agg.gust_ms, 2);
  Serial.print(F("), "));
  if (wind_agg.dirMissing) Serial.print(F("no direction, "));
  else { Serial.print(wind_agg.meanDir_deg, 0); Serial.print(F(" deg, ")); }
  if (wind_agg.hasTemp) { Serial.print(wind_agg.meanTemp_c, 2); Serial.print(F(" C")); }
  else Serial.print(F("no temp"));
  Serial.print(F(", ")); Serial.print(power.readBatteryV(), 2);
  Serial.print(F(" V, ")); Serial.print(wind_agg.nSamples);
  Serial.print(F(" samples, flags 0x")); Serial.println(wind_agg.flags, HEX);
  Serial.println(radio.send(buf, encoded_message) ? F("Sent") : F("Uplink failed, window lost"));

  // New calibration from the server?
  uint8_t dl[DOWNLINK_MAX_SIZE];
  size_t dlLen = 0;
  if (radio.pollDownlink(dl, dlLen)) handleDownlink(dl, dlLen);

  // Sleep the rest of the window
  radio.sleep();
  Serial.flush();
  const uint32_t awakeMs = millis() - windowStart;
  if (awakeMs < WINDOW_MS) {
    Serial.print(F("Next window in ")); Serial.print((WINDOW_MS - awakeMs) / 1000); Serial.println(F(" s"));
    Serial.flush();
    power.deepSleep(WINDOW_MS - awakeMs);
  }
}
