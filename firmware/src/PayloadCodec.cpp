#include "PayloadCodec.h"
#include "config.h"
#include <math.h>
#include <limits.h>

namespace uwsn {

/**
 * Helper functions
 */
static uint16_t clampU16(float v) { return v < 0 ? 0 : (v > 65535.f ? 65535 : (uint16_t)lroundf(v)); }
static uint8_t  clampU8 (float v) { return v < 0 ? 0 : (v > 255.f   ? 255   : (uint8_t) lroundf(v)); }

UplinkFrame PayloadCodec::toFrame(const WindAggregate& a, uint16_t seq, float batteryV) {
  UplinkFrame f{};
  f.version  = PAYLOAD_VERSION;
  f.seq      = seq;
  f.meanSpeed= clampU16(a.meanSpeed_ms / SPEED_LSB_MS);
  f.gust     = clampU16(a.gust_ms      / SPEED_LSB_MS);
  uint16_t dir = clampU16(a.meanDir_deg / DIR_LSB_DEG);
  const uint16_t fullTurn = (uint16_t)lroundf(360.0f / DIR_LSB_DEG);   // 3600
  if (dir >= fullTurn) dir -= fullTurn;   // 359.96 deg rounds to 360.0 -> send 0.0
  f.meanDir = a.dirMissing ? DIR_NA : dir;
  f.stdSpeed = clampU8 (a.stdSpeed_ms  / STD_LSB_MS);
  f.temp     = a.hasTemp ? (int16_t)lroundf(a.meanTemp_c / TEMP_LSB_C) : INT16_MIN;
  f.battery  = clampU8 ((batteryV - BATTERY_OFFSET_V) / BATTERY_LSB_V);
  f.flags    = a.flags;
  return f;
}

/**
 * Helper functions
 */
static void put16(uint8_t* p, uint16_t v) { p[0] = v >> 8; p[1] = v & 0xFF; }
static uint16_t get16(const uint8_t* p)   { return (uint16_t)(p[0] << 8 | p[1]); }

size_t PayloadCodec::encode(const UplinkFrame& f, uint8_t* buf) {
  buf[0] = f.version;
  put16(buf + 1, f.seq);
  put16(buf + 3, f.meanSpeed);
  put16(buf + 5, f.gust);
  put16(buf + 7, f.meanDir);
  buf[9] = f.stdSpeed;
  put16(buf + 10, (uint16_t)f.temp);
  buf[12] = f.battery;
  buf[13] = f.flags;
  return UPLINK_SIZE;
}

bool PayloadCodec::decode(const uint8_t* buf, size_t len, UplinkFrame& f) {
  if (len < UPLINK_SIZE) return false;
  f.version = buf[0];
  f.seq = get16(buf + 1);
  f.meanSpeed = get16(buf + 3);
  f.gust = get16(buf + 5);
  f.meanDir = get16(buf + 7);
  f.stdSpeed = buf[9];
  f.temp = (int16_t)get16(buf + 10);
  f.battery = buf[12];
  f.flags = buf[13];
  return true;
}

bool PayloadCodec::decodeCalibration(const uint8_t* buf, size_t len, PulseCalibParams& p) {
  if (len < 1) return false;

  if (buf[0] == CMD_RESET_CALIB) {
    p = PulseCalibParams{};          // firmware defaults
    return true;
  }
  if (buf[0] != CMD_SET_CALIB || len < DOWNLINK_CALIB_SIZE) return false;

  const uint16_t gainRaw = get16(buf + 1);
  if (gainRaw == 0) return false;    // a zero gain would read 0 m/s forever

  p.speedGain      = gainRaw * CALIB_GAIN_LSB;
  p.speedOffset_ms = (int16_t)get16(buf + 3) * CALIB_OFFSET_LSB_MS;
  p.dirOffsetDeg   = (int16_t)get16(buf + 5) * CALIB_DIR_LSB_DEG;
  p.tempOffsetC    = (int16_t)get16(buf + 7) * CALIB_TEMP_LSB_C;
  return true;
}

}  // namespace uwsn
