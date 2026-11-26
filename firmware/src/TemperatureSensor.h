#pragma once
#include <Arduino.h>
#include <OneWire.h>
#include <DallasTemperature.h>
#include <stdint.h>
#include "config.h"

namespace uwsn {

/**
 * @brief Reads the air temperature from a DS18B20 (1-Wire bus, one data wire)
 *
 * The DS18B20 idles at ~1 uA by itself between conversions: each read() starts one
 * conversion, waits for it, then reads the result.
 */
class TemperatureSensor {
 public:
  /**
   * @param pin data pin of the 1-Wire bus
   */
  explicit TemperatureSensor(uint8_t pin = PIN_TEMP_ONEWIRE);

  /**
   * @brief Looks for the sensor on the bus and sets its resolution
   * @returns false if no answers
   */
  bool begin();

  /**
   * @brief Starts one conversion, waits for it, reads the result
   * @param tempC the temperature to fill, in degrees C
   *
   * Blocks for about TEMP_CONVERSION_MS.
   * If the sensor was not found at begin() (bad contact at start-up), it is searched again.
   *
   * @returns false if the sensor does not answer, the data is corrupted (CRC) or the
   *          value is implausible (e.g. -127 C = no answer, 85 C = power-on value)
   */
  bool read(float& tempC);

 private:
  OneWire bus_;
  DallasTemperature sensors_;
  DeviceAddress addr_;     // 64-bit ROM code of our sensor, found at begin()
  bool found_ = false;
};

}  // namespace uwsn
