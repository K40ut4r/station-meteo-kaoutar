// Configuration conforme à CONTRAT_INTERFACE.md (ne pas modifier sans l'accord d'Aya)
// Firmware ESP32 en C++ (framework Arduino, PlatformIO)
#pragma once
#define STATION_ID       "meteo-01"
#define PREFIXE          "ismagi/ci3ia/kaoutar-aya/station"   // format du cours
#define TOPIC_MESURES    PREFIXE "/mesures"      // JSON complet (source principale)
#define TOPIC_TEMP       PREFIXE "/temperature"
#define TOPIC_HUM        PREFIXE "/humidite"
#define TOPIC_PRESS      PREFIXE "/pression"
#define TOPIC_LUM        PREFIXE "/luminosite"
#define TOPIC_PLUIE      PREFIXE "/pluie"        // publié en dernier : clôt le cycle
#define TOPIC_ETAT       PREFIXE "/etat"         // LWT
#define TOPIC_ALERTE     PREFIXE "/alerte/pluie"
#define TOPIC_CONFIG     PREFIXE "/config"
#define PERIODE_S        300
#define PERIODE_PLUIE_S  60
#define ALTITUDE_SITE_M  0.0     // altitude du site en m (à renseigner) : pression ramenée au niveau de la mer
#define VERSION_FW       "1.0.0"

// Fonctionnement
#define MODE_VEILLE      1       // 1 = veille profonde entre deux mesures ; 0 = mode continu + GET /api/mesures
#define REVEIL_PAR_PLUIE 1       // 1 = la sortie DO du capteur de pluie réveille l'ESP32 (ext0)
#define SERVEUR_NTP_1    "pool.ntp.org"
#define SERVEUR_NTP_2    "time.google.com"

// Étalonnage (tâche A3) : à ajuster après comparaison avec un thermomètre de référence
#define DECALAGE_TEMP_C    0.0f  // ajouté à la température du DHT
#define DECALAGE_HUM_PCT   0.0f  // ajouté à l'humidité du DHT
#define LDR_INVERSEE       0     // 1 si la LDR est câblée côté GND (plus de lumière = tension plus faible)
#define PLUIE_SEC_BRUT     4095  // valeur ADC de la plaque sèche (à mesurer)
#define PLUIE_MOUILLE_BRUT 1500  // valeur ADC de la plaque mouillée (à mesurer)
#define SEUIL_PLUIE        0.35f // intensité (0..1) à partir de laquelle on considère qu'il pleut

// Capteur d'humidité : DHT22 conseillé ; DHT11 si c'est celui du kit
#define DHT_TYPE         DHT22

// Brochage ESP32 DevKit V1 (ADC1 uniquement)
#define PIN_DHT          4
#define PIN_SDA          21
#define PIN_SCL          22
#define BMP280_ADDR      0x76
#define PIN_LDR          34
#define PIN_PLUIE_AO     35
#define PIN_PLUIE_DO     27   // réveil ext0
#define PIN_PLUIE_VCC    32
#define PIN_BATT         33
#define PIN_BUZZER       25
#define PIN_LED          26
