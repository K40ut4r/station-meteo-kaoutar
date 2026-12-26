// ==================================================
// STATION METEO LOCALE : FIRMWARE ESP32 (C++, framework Arduino)
// Projet IoT ISMAGI CI3 IA : Sujet 15 (Kaoutar et Aya)
// Volet A (Kaoutar) : taches A3 et A4 de TACHES.md
//
// Fonctionnement (mode VEILLE, par defaut) :
//   reveil -> lecture des capteurs -> Wi-Fi -> heure NTP -> MQTT
//   -> publication du JSON + topics simples (pluie en dernier)
//   -> lecture de la configuration envoyee par le Raspberry Pi
//   -> alerte pluie -> veille profonde (300 s, ou 60 s s'il pleut)
//   Le capteur de pluie (sortie DO) peut aussi reveiller l'ESP32 (ext0).
//
// Mode CONTINU (MODE_VEILLE 0 dans config.h) : l'ESP32 reste eveille,
// publie toutes les PERIODE_S secondes et sert le point d'acces local
// en lecture seule GET /api/mesures (au plus 1 requete par seconde).
//
// Formats et topics : voir CONTRAT_INTERFACE.md (sections 2, 3 et 5).
// ==================================================

#include <Arduino.h>
#include <WiFi.h>
#include <WebServer.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <Wire.h>
#include <Adafruit_BMP280.h>
#include <DHT.h>
#include <time.h>
#include "driver/rtc_io.h"
#include "esp_sleep.h"

#include "config.h"
#include "secrets.h"   // copie locale de secrets.example.h (jamais publiee)

// ==================================================
// 1. VARIABLES CONSERVEES PENDANT LA VEILLE PROFONDE (memoire RTC)
// ==================================================

RTC_DATA_ATTR uint32_t numeroMesure = 0;           // champ "seq" du JSON
RTC_DATA_ATTR uint32_t periodeS = PERIODE_S;       // modifiable par <P>/config
RTC_DATA_ATTR float seuilPluie = SEUIL_PLUIE;      // modifiable par <P>/config
RTC_DATA_ATTR bool pluiePrecedente = false;        // pour detecter le debut de la pluie

// ==================================================
// 2. CREATION DES OBJETS
// ==================================================

WiFiClient espClient;
PubSubClient client(espClient);
DHT dht(PIN_DHT, DHT_TYPE);
Adafruit_BMP280 bmp;
WebServer serveur(80);

bool bmpPresent = false;

// Structure contenant une mesure complete
struct Mesure {
  float temperature;    // DHT (deg C), NAN si erreur
  float humidite;       // DHT (%), NAN si erreur
  float pression;       // BMP280 ramenee au niveau de la mer (hPa), NAN si erreur
  float tempBmp;        // BMP280 (deg C), NAN si erreur
  int lumBrut;          // ADC 0..4095
  float lumPct;         // 0..100 %
  int pluieBrut;        // ADC 0..4095 (faible = mouille)
  float intensitePluie; // 0 (sec) .. 1 (tres mouille)
  bool pluie;
  float batterie;       // V
  int rssi;             // dBm
};

Mesure derniere;              // derniere mesure (servie par GET /api/mesures)
String dernierJson = "{}";
unsigned long dernierMesure = 0;
unsigned long derniereRequeteHttp = 0;

// ==================================================
// 3. OUTILS
// ==================================================

// Ajoute un nombre a 1 decimale dans le JSON, ou null si la valeur est invalide
void ajouterNombre(JsonDocument& doc, const char* cle, float valeur, int decimales = 1) {
  if (isnan(valeur)) {
    doc[cle] = nullptr;           // regle du contrat : null, jamais 0 ni -999
  } else {
    doc[cle] = serialized(String(valeur, decimales));
  }
}

// Heure UTC au format ISO 8601 ("2026-12-22T10:05:00Z"), chaine vide si pas d'heure
String heureIso() {
  struct tm t;
  if (!getLocalTime(&t, 100)) {
    return "";
  }
  char tampon[25];
  strftime(tampon, sizeof(tampon), "%Y-%m-%dT%H:%M:%SZ", &t);
  return String(tampon);
}

void bip(int nombre) {
  for (int i = 0; i < nombre; i++) {
    digitalWrite(PIN_BUZZER, HIGH);
    digitalWrite(PIN_LED, HIGH);
    delay(150);
    digitalWrite(PIN_BUZZER, LOW);
    digitalWrite(PIN_LED, LOW);
    delay(150);
  }
}

// ==================================================
// 4. LECTURE DES CAPTEURS (tache A3)
// ==================================================

Mesure lireCapteurs() {
  Mesure m;

  // ----------------------------------------------
  // A. DHT22 / DHT11 : temperature et humidite
  // ----------------------------------------------
  m.temperature = dht.readTemperature();
  m.humidite = dht.readHumidity();
  if (isnan(m.temperature) || isnan(m.humidite)) {
    delay(2100);                  // le DHT exige 2 s entre deux lectures
    m.temperature = dht.readTemperature(false, true);
    m.humidite = dht.readHumidity(true);
  }
  if (!isnan(m.temperature)) m.temperature += DECALAGE_TEMP_C;   // etalonnage
  if (!isnan(m.humidite)) m.humidite = constrain(m.humidite + DECALAGE_HUM_PCT, 0.0f, 100.0f);

  // ----------------------------------------------
  // B. BMP280 : pression et temperature
  // ----------------------------------------------
  m.pression = NAN;
  m.tempBmp = NAN;
  if (bmpPresent) {
    float pressionStation = bmp.readPressure() / 100.0f;          // Pa -> hPa
    m.tempBmp = bmp.readTemperature();
    if (pressionStation > 300.0f && pressionStation < 1100.0f) {
      // Pression ramenee au niveau de la mer (QNH) avec l'altitude du site
      m.pression = bmp.seaLevelForAltitude(ALTITUDE_SITE_M, pressionStation);
    } else {
      m.tempBmp = NAN;
    }
  }

  // ----------------------------------------------
  // C. LDR : luminosite (pont diviseur avec 10 kOhm)
  // ----------------------------------------------
  m.lumBrut = analogRead(PIN_LDR);
  m.lumPct = m.lumBrut * 100.0f / 4095.0f;
  if (LDR_INVERSEE) m.lumPct = 100.0f - m.lumPct;

  // ----------------------------------------------
  // D. Capteur de pluie : alimente seulement pendant la mesure
  // ----------------------------------------------
  rtc_gpio_hold_dis((gpio_num_t)PIN_PLUIE_VCC);
  pinMode(PIN_PLUIE_VCC, OUTPUT);
  digitalWrite(PIN_PLUIE_VCC, HIGH);
  delay(50);                                       // stabilisation du LM393
  long somme = 0;
  for (int i = 0; i < 8; i++) {                    // moyenne de 8 lectures
    somme += analogRead(PIN_PLUIE_AO);
    delay(5);
  }
  m.pluieBrut = somme / 8;
  bool sortieLogique = (digitalRead(PIN_PLUIE_DO) == LOW);   // LOW = mouille (comme dans le cours)
  digitalWrite(PIN_PLUIE_VCC, LOW);                // limite l'electrolyse de la plaque
  m.intensitePluie = constrain(
      (PLUIE_SEC_BRUT - m.pluieBrut) / (float)(PLUIE_SEC_BRUT - PLUIE_MOUILLE_BRUT), 0.0f, 1.0f);
  m.pluie = (m.intensitePluie >= seuilPluie) || sortieLogique;

  // ----------------------------------------------
  // E. Batterie : pont 100k/100k -> tension divisee par 2
  // ----------------------------------------------
  m.batterie = analogReadMilliVolts(PIN_BATT) * 2.0f / 1000.0f;
  if (m.batterie < 0.5f) m.batterie = NAN;         // pas de batterie branchee

  m.rssi = 0;
  return m;
}

// ==================================================
// 5. CONSTRUCTION DU JSON (contrat section 3)
// ==================================================

String construireJson(const Mesure& m, const String& ts) {
  JsonDocument doc;
  doc["station_id"] = STATION_ID;
  if (ts.length() > 0) doc["ts"] = ts; else doc["ts"] = nullptr;
  doc["seq"] = numeroMesure;
  ajouterNombre(doc, "temp_c", m.temperature);
  ajouterNombre(doc, "hum_pct", m.humidite);
  ajouterNombre(doc, "press_hpa", m.pression);
  ajouterNombre(doc, "temp_bmp_c", m.tempBmp);
  doc["lum_brut"] = m.lumBrut;
  ajouterNombre(doc, "lum_pct", m.lumPct);
  doc["pluie_brut"] = m.pluieBrut;
  doc["pluie"] = m.pluie;
  ajouterNombre(doc, "batt_v", m.batterie, 2);
  if (m.rssi != 0) doc["rssi_dbm"] = m.rssi; else doc["rssi_dbm"] = nullptr;
  doc["fw"] = VERSION_FW;
  String sortie;
  serializeJson(doc, sortie);
  return sortie;
}

void afficherMesure(const Mesure& m) {
  Serial.println("\n===== STATION METEO =====");
  Serial.printf("Temperature : %.1f C   Humidite : %.1f %%\n", m.temperature, m.humidite);
  Serial.printf("Pression    : %.1f hPa (BMP %.1f C)\n", m.pression, m.tempBmp);
  Serial.printf("Luminosite  : %.1f %% (brut %d)\n", m.lumPct, m.lumBrut);
  Serial.printf("Pluie       : %s (brut %d, intensite %.2f)\n",
                m.pluie ? "PLUIE" : "PAS_DE_PLUIE", m.pluieBrut, m.intensitePluie);
  Serial.printf("Batterie    : %.2f V\n", m.batterie);
}

// ==================================================
// 6. RECEPTION DE LA CONFIGURATION (<P>/config, envoyee par le Raspberry Pi)
// ==================================================

void surMessage(char* topic, byte* payload, unsigned int longueur) {
  if (String(topic) != TOPIC_CONFIG) return;
  JsonDocument doc;
  if (deserializeJson(doc, payload, longueur)) {
    Serial.println("Configuration invalide : ignoree");
    return;
  }
  // Valeurs bornees pour qu'un message errone ne bloque pas la station
  if (doc["periode_s"].is<int>()) {
    periodeS = constrain((int)doc["periode_s"], 30, 3600);
  }
  if (doc["seuil_pluie"].is<float>()) {
    seuilPluie = constrain((float)doc["seuil_pluie"], 0.05f, 0.95f);
  }
  Serial.printf("Configuration recue : periode %u s, seuil pluie %.2f\n",
                (unsigned)periodeS, seuilPluie);
}

// ==================================================
// 7. CONNEXIONS WI-FI, HEURE ET MQTT (tache A4)
// ==================================================

bool connecterWiFi() {
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.print("Connexion WiFi");
  unsigned long debut = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - debut < 15000) {
    delay(250);
    Serial.print(".");
  }
  Serial.println();
  if (WiFi.status() == WL_CONNECTED) {
    Serial.print("WiFi connecte, IP : ");
    Serial.println(WiFi.localIP());
    return true;
  }
  Serial.println("Echec connexion WiFi");
  return false;
}

void synchroniserHeure() {
  configTime(0, 0, SERVEUR_NTP_1, SERVEUR_NTP_2);   // UTC
  struct tm t;
  if (getLocalTime(&t, 5000)) {
    Serial.println("Heure NTP : " + heureIso());
  } else {
    Serial.println("Heure NTP indisponible : ts = null, le Raspberry Pi utilisera son heure");
  }
}

bool connecterMqtt() {
  client.setServer(MQTT_HOST, MQTT_PORT);
  client.setCallback(surMessage);
  client.setBufferSize(512);
  String idClient = String(STATION_ID) + "-" + String((uint32_t)ESP.getEfuseMac(), HEX);
  const char* utilisateur = strlen(MQTT_USER) > 0 ? MQTT_USER : nullptr;
  const char* motDePasse = strlen(MQTT_USER) > 0 ? MQTT_PASSWORD : nullptr;

  for (int essai = 0; essai < 3; essai++) {
    Serial.print("Connexion MQTT... ");
    // Testament (LWT) : "hors_ligne" publie par le broker si la connexion est perdue
    if (client.connect(idClient.c_str(), utilisateur, motDePasse,
                       TOPIC_ETAT, 1, true, "hors_ligne")) {
      Serial.println("Connecte !");
      client.publish(TOPIC_ETAT, "en_ligne", true);
      client.subscribe(TOPIC_CONFIG, 1);
      return true;
    }
    Serial.print("Echec MQTT : ");
    Serial.println(client.state());
    delay(1000);
  }
  return false;
}

// ==================================================
// 8. PUBLICATION D'UN CYCLE DE MESURE
// ==================================================

void publierMesure(const Mesure& m, const String& json) {
  // A. JSON complet : source principale de la collecte (QoS 0 avec PubSubClient,
  //    le broker garde la QoS 1 de l'abonne)
  client.publish(TOPIC_MESURES, json.c_str());

  // B. Topics simples (compatibles avec MQTTX et les scripts du cours)
  if (!isnan(m.temperature)) client.publish(TOPIC_TEMP, String(m.temperature, 1).c_str());
  if (!isnan(m.humidite)) client.publish(TOPIC_HUM, String(m.humidite, 1).c_str());
  if (!isnan(m.pression)) client.publish(TOPIC_PRESS, String(m.pression, 1).c_str());
  client.publish(TOPIC_LUM, String(m.lumPct, 1).c_str());

  // C. Pluie en dernier : clot le cycle
  client.publish(TOPIC_PLUIE, m.pluie ? "PLUIE" : "PAS_DE_PLUIE");
  Serial.println("Donnees publiees sur MQTT");
}

// Alerte pluie : au debut et a la fin d'un episode de pluie
void gererAlerte(const Mesure& m, const String& ts, bool mqttOk) {
  if (m.pluie == pluiePrecedente) return;
  pluiePrecedente = m.pluie;
  if (m.pluie) bip(3);
  if (!mqttOk) return;
  JsonDocument doc;
  if (ts.length() > 0) doc["ts"] = ts; else doc["ts"] = nullptr;
  doc["pluie"] = m.pluie;
  doc["intensite"] = serialized(String(m.intensitePluie, 2));
  String sortie;
  serializeJson(doc, sortie);
  client.publish(TOPIC_ALERTE, sortie.c_str(), true);
  Serial.println("Alerte pluie publiee : " + sortie);
}

// Laisse le temps au broker d'envoyer la configuration conservee (retain)
void ecouterMqtt(unsigned long duree) {
  unsigned long debut = millis();
  while (millis() - debut < duree) {
    client.loop();
    delay(10);
  }
}

Mesure cycleDeMesure() {
  numeroMesure++;
  Mesure m = lireCapteurs();
  m.rssi = (WiFi.status() == WL_CONNECTED) ? WiFi.RSSI() : 0;
  String ts = heureIso();
  dernierJson = construireJson(m, ts);
  derniere = m;
  afficherMesure(m);
  Serial.println(dernierJson);

  bool mqttOk = client.connected() || (WiFi.status() == WL_CONNECTED && connecterMqtt());
  if (mqttOk) {
    publierMesure(m, dernierJson);
    ecouterMqtt(500);
  }
  gererAlerte(m, ts, mqttOk);
  return m;
}

// ==================================================
// 9. VEILLE PROFONDE
// ==================================================

void dormir(const Mesure& m) {
  uint32_t duree = m.pluie ? PERIODE_PLUIE_S : periodeS;
  if (client.connected()) {
    ecouterMqtt(100);
    client.disconnect();          // deconnexion propre : pas de LWT pendant la veille
  }
  WiFi.disconnect(true);
  WiFi.mode(WIFI_OFF);

  esp_sleep_enable_timer_wakeup((uint64_t)duree * 1000000ULL);
  if (!m.pluie && REVEIL_PAR_PLUIE) {
    // Le LM393 reste alimente pendant la veille pour que DO puisse reveiller l'ESP32.
    // Pendant la pluie, il est coupe (le reveil a 60 s suffit).
    digitalWrite(PIN_PLUIE_VCC, HIGH);
    rtc_gpio_hold_en((gpio_num_t)PIN_PLUIE_VCC);
    esp_sleep_enable_ext0_wakeup((gpio_num_t)PIN_PLUIE_DO, 0);   // 0 = mouille
  }
  Serial.printf("Veille profonde pendant %u s\n", (unsigned)duree);
  Serial.flush();
  esp_deep_sleep_start();
}

// ==================================================
// 10. POINT D'ACCES LOCAL GET /api/mesures (mode continu)
// ==================================================

void repondreMesures() {
  if (millis() - derniereRequeteHttp < 1000) {
    serveur.send(429, "application/json", "{\"erreur\":\"1 requete par seconde au maximum\"}");
    return;
  }
  derniereRequeteHttp = millis();
  serveur.send(200, "application/json", dernierJson);
}

void refuser() {
  serveur.send(405, "application/json", "{\"erreur\":\"lecture seule : GET /api/mesures\"}");
}

// ==================================================
// 11. INITIALISATION
// ==================================================

void setup() {
  Serial.begin(115200);
  delay(100);

  esp_sleep_wakeup_cause_t cause = esp_sleep_get_wakeup_cause();
  if (cause == ESP_SLEEP_WAKEUP_EXT0) Serial.println("\nReveil : pluie detectee (ext0)");
  else if (cause == ESP_SLEEP_WAKEUP_TIMER) Serial.println("\nReveil : minuterie");
  else Serial.println("\nDemarrage de la station " STATION_ID " (fw " VERSION_FW ")");

  // Actionneurs
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);
  digitalWrite(PIN_LED, LOW);
  digitalWrite(PIN_BUZZER, LOW);

  // Entrees analogiques (ADC1 uniquement : compatible avec le Wi-Fi)
  analogReadResolution(12);
  analogSetPinAttenuation(PIN_LDR, ADC_11db);
  analogSetPinAttenuation(PIN_PLUIE_AO, ADC_11db);
  analogSetPinAttenuation(PIN_BATT, ADC_11db);
  pinMode(PIN_PLUIE_DO, INPUT);

  // Capteurs
  dht.begin();
  Wire.begin(PIN_SDA, PIN_SCL);
  bmpPresent = bmp.begin(BMP280_ADDR) || bmp.begin(BMP280_ADDR == 0x76 ? 0x77 : 0x76);
  if (bmpPresent) {
    bmp.setSampling(Adafruit_BMP280::MODE_FORCED, Adafruit_BMP280::SAMPLING_X2,
                    Adafruit_BMP280::SAMPLING_X16, Adafruit_BMP280::FILTER_OFF,
                    Adafruit_BMP280::STANDBY_MS_1);
  } else {
    Serial.println("Erreur BMP280 : verifier le cablage I2C (pression = null)");
  }
  delay(1000);   // le DHT a besoin d'environ 1 s apres le demarrage

  // Reseau
  bool wifiOk = connecterWiFi();
  if (wifiOk) {
    synchroniserHeure();
    connecterMqtt();
  }

#if MODE_VEILLE
  if (bmpPresent) bmp.takeForcedMeasurement();
  Mesure m = cycleDeMesure();
  dormir(m);                      // ne revient jamais : prochain cycle au reveil
#else
  serveur.on("/api/mesures", HTTP_GET, repondreMesures);
  serveur.onNotFound(refuser);
  serveur.begin();
  Serial.println("Point d'acces local : http://" + WiFi.localIP().toString() + "/api/mesures");
  dernierMesure = millis() - periodeS * 1000UL;   // premiere mesure immediate
#endif
}

// ==================================================
// 12. BOUCLE PRINCIPALE (utilisee seulement en mode continu)
// ==================================================

void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    connecterWiFi();
  } else if (!client.connected()) {
    static unsigned long dernierEssai = 0;
    if (millis() - dernierEssai > 5000) {
      dernierEssai = millis();
      connecterMqtt();
    }
  } else {
    client.loop();
  }
  serveur.handleClient();

  uint32_t periode = derniere.pluie ? PERIODE_PLUIE_S : periodeS;
  if (millis() - dernierMesure >= periode * 1000UL) {
    dernierMesure = millis();
    if (bmpPresent) bmp.takeForcedMeasurement();
    cycleDeMesure();
  }
}
