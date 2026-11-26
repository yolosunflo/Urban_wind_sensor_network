// Test 1 - Arduino Uno R3 : verifier que la carte marche.
// - la LED integree (pin 13, marquee "L") clignote toutes les 0,5 s
// - le Moniteur serie (9600 bauds) affiche un compteur et le temps ecoule
// Si la LED clignote ET le compteur s'affiche : carte, cable USB et upload OK.

const int LED_PIN = LED_BUILTIN;   // = 13 sur la Uno
unsigned long compteur = 0;

void setup() {
  pinMode(LED_PIN, OUTPUT);
  Serial.begin(9600);
  while (!Serial) { }              // inutile sur la Uno, sans danger
  Serial.println(F("=== Test 1 : Arduino Uno OK ==="));
}

void loop() {
  digitalWrite(LED_PIN, HIGH);
  delay(500);
  digitalWrite(LED_PIN, LOW);
  delay(500);

  compteur++;
  Serial.print(F("Boucle #"));
  Serial.print(compteur);
  Serial.print(F("   temps = "));
  Serial.print(millis() / 1000.0, 1);
  Serial.println(F(" s"));
}
