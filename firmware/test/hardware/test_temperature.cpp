// Test 3: temperature sensor (DS18B20 on 1-Wire, pin PIN_TEMP_ONEWIRE), with the real driver.
// Prints the temperature every 2 s with the running min / max.
// Check: close to a reference thermometer (+-0.5 C), rises when you hold the sensor
// between two fingers, comes back down after.
// "not found" -> check VDD on 3V3, GND, DATA on the right pin and the 4.7 kOhm pull-up
//                between DATA and 3V3 (pins: flat face towards you = GND, DATA, VDD).
#include "bringup.h"
#include "TemperatureSensor.h"

using namespace uwsn;

static TemperatureSensor sensor;
static float tMin = 1000, tMax = -1000;
static uint32_t fails = 0, reads = 0;

void setup() {
  bringupBegin("temperature sensor (DS18B20)");
  const bool ok = sensor.begin();
  printResult(ok, F("DS18B20 found on the 1-Wire bus"));
  if (!ok) LOG.println(F("-> check the wiring and the 4.7 kOhm pull-up (DATA to 3V3)"));
  LOG.println(F("\n   temp (C)     min      max    failed reads"));
}

void loop() {
  float t;
  reads++;
  if (sensor.read(t)) {
    tMin = min(tMin, t);
    tMax = max(tMax, t);
    LOG.print(F("   "));
    LOG.print(t, 2);
    LOG.print(F("       "));
    LOG.print(tMin, 2);
    LOG.print(F("    "));
    LOG.print(tMax, 2);
  } else {
    fails++;
    LOG.print(F("   read failed (no answer, bad CRC, or outside "));
    LOG.print(TEMP_MIN_C, 0);
    LOG.print(F(" .. "));
    LOG.print(TEMP_MAX_C, 0);
    LOG.print(F(" C)"));
  }
  LOG.print(F("    "));
  LOG.print(fails);
  LOG.print('/');
  LOG.println(reads);
  delay(2000);
}
