// Test 2 - Arduino Uno R3 + DS18B20 (boitier TO-92, sans module).
//
// Bibliotheques a installer (Outils > Gerer les bibliotheques) :
//   - "OneWire" (Paul Stoffregen)
//   - "DallasTemperature" (Miles Burton)
//
// Cablage (DS18B20 face plate vers soi, pattes en bas) :
//   patte gauche  (GND)  -> GND de la Uno
//   patte milieu  (DATA) -> pin D2 de la Uno
//   patte droite  (VDD)  -> 5V de la Uno
//   resistance 4,7 kOhm entre DATA (D2) et 5V   <- obligatoire (pull-up)
//
// Moniteur serie : 9600 bauds. Une mesure toutes les 2 s, avec min / max.
// Verif : temperature de la piece (~20-25 C), monte quand on pince le capteur
// entre deux doigts, redescend ensuite.
//   -127 C  -> capteur non vu (cablage, pull-up manquante, pattes inversees)
//     85 C  -> valeur de demarrage : souvent alimentation instable / mauvais contact

#include <OneWire.h>
#include <DallasTemperature.h>

const int ONE_WIRE_PIN = 2;

OneWire oneWire(ONE_WIRE_PIN);
DallasTemperature capteurs(&oneWire);
DeviceAddress adresse;

float tMin = 1000, tMax = -1000;
unsigned long lectures = 0, echecs = 0;
bool trouve = false;

void afficherAdresse(const DeviceAddress a) {
  for (int i = 0; i < 8; i++) {
    if (a[i] < 16) Serial.print('0');
    Serial.print(a[i], HEX);
  }
}

void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
  Serial.begin(9600);
  while (!Serial) { } 
  Serial.println(F("=== Test 2 : DS18B20 ==="));

  capteurs.begin();
  int n = capteurs.getDeviceCount();
  Serial.print(F("Capteurs trouves sur D2 : "));
  Serial.println(n);

  if (n > 0 && capteurs.getAddress(adresse, 0)) {
    trouve = true;
    Serial.print(F("Adresse : "));
    afficherAdresse(adresse);
    Serial.println();
    capteurs.setResolution(adresse, 12);      // 0,0625 C, ~750 ms par mesure
  } else {
    Serial.println(F("-> Aucun capteur : verifier GND / DATA / VDD et la 4,7k"));
  }
  Serial.println(F("\n  temp (C)    min      max    echecs"));
}

void loop() {
  lectures++;
  capteurs.requestTemperatures();             // attend la fin de la conversion
  float t = capteurs.getTempCByIndex(0);

  if (t == DEVICE_DISCONNECTED_C || t == 85.0) {
    echecs++;
    Serial.print(F("  lecture ratee ("));
    Serial.print(t, 0);
    Serial.print(F(" C)"));
  } else {
    tMin = min(tMin, t);
    tMax = max(tMax, t);
    Serial.print(F("  "));
    Serial.print(t, 2);
    Serial.print(F("     "));
    Serial.print(tMin, 2);
    Serial.print(F("    "));
    Serial.print(tMax, 2);
  }
  Serial.print(F("    "));
  Serial.print(echecs);
  Serial.print('/');
  Serial.println(lectures);

  digitalWrite(LED_BUILTIN, !digitalRead(LED_BUILTIN));  // la LED montre que ca tourne
  delay(2000);
}
