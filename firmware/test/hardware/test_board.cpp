// Test 1: the board alone (nothing else connected except the antenna, see firmware/test/README.md).
// Checks: the program runs, the serial monitor works, the supply voltage is right,
// and deep sleep wakes up again (needed by the real firmware).
#include "bringup.h"
#include <STM32LowPower.h>

static uint32_t cycle = 0;

static float supplyVoltage() {
  // The chip compares its internal 1.2 V reference with its supply: no wiring needed
  analogReadResolution(12);
  const uint32_t raw = analogRead(AVREF);
  return __LL_ADC_CALC_VREFANALOG_VOLTAGE(raw, LL_ADC_RESOLUTION_12B) / 1000.0f;
}

void setup() {
  bringupBegin("board alone");
  LowPower.begin();

  const float v = supplyVoltage();
  LOG.print(F("Supply voltage (VDD): "));
  LOG.print(v, 2);
  LOG.println(F(" V   (expected 3.2 - 3.4 V)"));
  printResult(v > 3.1f && v < 3.5f, F("supply voltage"));
  LOG.print(F("CPU clock: "));
  LOG.print(SystemCoreClock / 1000000);
  LOG.println(F(" MHz"));
#if USE_DEEP_SLEEP
  LOG.println(F("Now alternating awake / sleep. If the counter keeps going up, sleep works."));
#else
  LOG.println(F("USE_DEEP_SLEEP is 0 in config.h: sleep not tested, counter every 2 s."));
#endif
}

#if !USE_DEEP_SLEEP
void loop() {
  LOG.print(F("cycle "));
  LOG.print(++cycle);
  LOG.print(F("  millis() = "));
  LOG.println(millis());
  if (cycle == 3) printResult(true, F("board runs"));
  delay(2000);
}
#else
// Diagnostic version: cycles 1-2 use a light sleep, cycles 3+ the deep sleep (STOP2) of the
// real firmware. The LED (if the board defines LED_BUILTIN) blinks fast each time the board is
// awake, so you can tell "the board is stuck" (no blink) from "the serial line is dead" (blinks,
// no text). The serial port is restarted after each wake-up.
static void blink(int n) {
#ifdef LED_BUILTIN
  pinMode(LED_BUILTIN, OUTPUT);
  for (int i = 0; i < n; i++) { digitalWrite(LED_BUILTIN, LOW); delay(80); digitalWrite(LED_BUILTIN, HIGH); delay(80); }
#else
  (void)n;
#endif
}

void loop() {
  ++cycle;
  const bool deep = cycle >= 3;
  blink(3);                                  // awake
  LOG.print(F("cycle "));
  LOG.print(cycle);
  LOG.print(F("  awake, millis() = "));
  LOG.println(millis());
  delay(2000);
  LOG.println(deep ? F("  going to DEEP sleep (STOP2) for 5 s...") : F("  going to LIGHT sleep for 5 s..."));
  LOG.flush();
  if (deep) LowPower.deepSleep(5000);
  else      LowPower.sleep(5000);
  LOG.begin(115200);                         // restart the serial port after waking up
  delay(50);
  LOG.println(F("  ...woke up"));
  if (cycle == 2) printResult(true, F("woke up from light sleep twice"));
  if (cycle == 5) printResult(true, F("woke up from deep sleep 3 times"));
}
#endif
