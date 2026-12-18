#include "Aggregator.h"
#include "config.h"
#include <math.h>

namespace uwsn {

/**
 * Helper functions
 */
static float rad_to_deg(float x) {return x * 180.0f / (float)M_PI;}
static float deg_to_rad(float x) {return x * (float)M_PI / 180.0f;}

void Aggregator::reset() { *this = Aggregator(); }

void Aggregator::addTemp(float tempC) {
  tSum_ += tempC;
  tGood_++;
}

void Aggregator::add(const WindSample& s) {
  sample_count++;
  const float d = s.speed_ms - mean_;
  mean_ += d / sample_count;
  m2_   += d * (s.speed_ms - mean_);
  if (s.speed_ms > maxSpeed_) maxSpeed_ = s.speed_ms;

  if (s.dirMissing) { dirBad_++; return; }   // speed kept; no direction, no vane checks for this sample
  dirGood_++;
  const float rad = deg_to_rad(s.dir_deg);
  sumSin_ += sinf(rad);
  sumCos_ += cosf(rad);

  // Stuck detection: the cups (speed) and the vane (angle) check each other
  if (lastDir_ >= 0) {
    float dDir = fabsf(s.dir_deg - lastDir_);
    if (dDir > 180.0f) dDir = 360.0f - dDir;   // 359 -> 1 deg is a 2 deg move, not 358
    if (dDir > STUCK_DIR_TOL_DEG) { vaneMoves_++; vaneStill_ = 0; }
    else if (s.speed_ms > STUCK_MIN_SPEED_MS) vaneStill_++;
    // calm + vane still is normal: leave the counter as it is
  }
  lastDir_ = s.dir_deg;
}

WindAggregate Aggregator::compute() const {
  WindAggregate a{};
  a.meanSpeed_ms = mean_;
  a.gust_ms = maxSpeed_;

  float dir = rad_to_deg(atan2f(sumSin_, sumCos_));
  a.meanDir_deg  = dir < 0 ? dir + 360.0f : dir;
  // No direction if the vane failed on most samples (speed is still sent)
  a.dirMissing = sample_count > 0 && (dirGood_ == 0 || dirBad_ > (dirGood_ + dirBad_) * SENSOR_FAULT_RATIO);
  if (a.dirMissing) a.meanDir_deg = 0.0f;

  a.stdSpeed_ms = (sample_count > 1) ? sqrtf(m2_ / (sample_count - 1)) : 0.0f;

  a.nSamples = sample_count;

  a.flags = Q_OK;
  const uint16_t attempts = sample_count + faults_;
  if (sample_count < SAMPLES_PER_BURST * MIN_SAMPLE_RATIO) a.flags |= Q_FEW_SAMPLES;   // some samples missing
  if (attempts == 0 || faults_ > attempts * SENSOR_FAULT_RATIO) a.flags |= Q_SENSOR_FAULT; // sensor failing
  if (maxSpeed_ > SPEED_MAX_MS) a.flags |= Q_OUT_OF_RANGE;
  if (vaneStill_ > STUCK_VANE_N) a.flags |= Q_STUCK;                       // wind, but the vane is frozen
  if (maxSpeed_ == 0.0f && vaneMoves_ > STUCK_CUPS_MOVES) a.flags |= Q_STUCK; // vane moves, but not one pulse

  a.hasTemp = (tGood_ > 0);
  a.meanTemp_c = a.hasTemp ? tSum_ / tGood_ : 0.0f;
  if (!a.hasTemp || tBad_ > tGood_) a.flags |= Q_TEMP_FAULT;

  return a;
}

}  // namespace uwsn
