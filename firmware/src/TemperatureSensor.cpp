#include "TemperatureSensor.h"
#include "config.h"
#include <Arduino.h>

namespace uwsn {

TemperatureSensor::TemperatureSensor(uint8_t pin) : bus_(pin), sensors_(&bus_) {}

bool TemperatureSensor::begin() {
  sensors_.begin();                               // scans the bus
  found_ = sensors_.getAddress(addr_, 0);         // first (and only) DS18B20
  if (!found_) return false;

  sensors_.setResolution(addr_, TEMP_RESOLUTION_BITS);
  sensors_.setWaitForConversion(true);            // requestTemperatures() returns when done
  return true;
}

bool TemperatureSensor::read(float& tempC) {
  if (!found_ && !begin()) return false;          // retry if it was missing at start-up

  // The library polls the bus and returns as soon as the conversion is finished
  if (!sensors_.requestTemperaturesByAddress(addr_)) return false;

  // getTempC() checks the CRC of the data and returns DEVICE_DISCONNECTED_C (-127) on error
  tempC = sensors_.getTempC(addr_);

  return tempC > TEMP_MIN_C && tempC < TEMP_MAX_C;
}

}  // namespace uwsn
