// Test 3 - Arduino Uno R3 + reed switch (interrupteur a aimant).
//
// Cablage (le reed switch n'a pas de sens, 2 pattes) :
//   une patte -> pin D2 de la Uno
//   l'autre   -> GND de la Uno
//   pas de resistance : on utilise la pull-up interne de la Uno (INPUT_PULLUP)
//
// Fonctionnement :
//   aimant loin   -> contact ouvert -> D2 lit HIGH -> LED eteinte
//   aimant proche -> contact ferme  -> D2 lit LOW  -> LED "L" (pin 13) allumee
// Le Moniteur serie (9600 bauds) affiche chaque detection, le nombre total
// et le temps depuis la detection precedente.
//
// Verif : 1 aimant qui passe = 1 detection (pas 2 ou 3 : sinon augmenter ANTI_REBOND_MS).

const int REED_PIN = 2;
const int LED_PIN  = LED_BUILTIN;              // = 13
const unsigned long ANTI_REBOND_MS = 5;        // ignore les rebonds du contact

bool fermePrecedent = false;
unsigned long dernierChangement = 0;
unsigned long derniereDetection = 0;
unsigned long nbDetections = 0;

void setup() {
  pinMode(REED_PIN, INPUT_PULLUP);
  pinMode(LED_PIN, OUTPUT);
  Serial.begin(9600);
  Serial.println(F("=== Test 3 : reed switch ==="));
  Serial.println(F("Approche un aimant du reed switch..."));
}

void loop() {
  bool ferme = (digitalRead(REED_PIN) == LOW); // LOW = contact ferme = aimant proche

  // La LED suit directement l'etat du capteur
  digitalWrite(LED_PIN, ferme ? HIGH : LOW);

  // Nouvelle detection = passage de ouvert a ferme, en ignorant les rebonds
  if (ferme != fermePrecedent && millis() - dernierChangement > ANTI_REBOND_MS) {
    dernierChangement = millis();
    fermePrecedent = ferme;

    if (ferme) {
      nbDetections++;
      Serial.print(F("Aimant detecte ! total = "));
      Serial.print(nbDetections);
      if (nbDetections > 1) {
        Serial.print(F("   (depuis la precedente : "));
        Serial.print(millis() - derniereDetection);
        Serial.print(F(" ms)"));
      }
      Serial.println();
      derniereDetection = millis();
    }
  }
}
