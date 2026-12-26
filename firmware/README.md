# firmware (C++, ESP32)

Firmware de la station en **C++** (framework Arduino), compilé avec PlatformIO (extension VS Code). Il compile sans erreur avec `espressif32@9.0.0` : RAM 16 %, flash 82 %.

| Fichier | Rôle |
|---|---|
| `platformio.ini` | carte `esp32dev`, bibliothèques PubSubClient, ArduinoJson 7, Adafruit BMP280, DHT sensor library |
| `include/config.h` | brochage, topics (`ismagi/ci3ia/kaoutar-aya/station`), mode de fonctionnement, étalonnage |
| `include/secrets.example.h` | modèle : copier en `include/secrets.h` (**ignoré par Git**) et y mettre le Wi-Fi et l'IP du Pi |
| `src/main.cpp` | programme : capteurs → JSON → MQTT → alerte pluie → veille profonde |

## Démarrage

1. `copy include\secrets.example.h include\secrets.h`, puis remplir `WIFI_SSID`, `WIFI_PASSWORD` et `MQTT_HOST` (IP du Pi donnée par `hostname -I`).
2. Pour les premiers essais sur breadboard, mettre `#define MODE_VEILLE 0` dans `config.h` : l'ESP32 reste éveillé, affiche les mesures sur le moniteur série et répond sur `http://<ip-esp32>/api/mesures`.
3. Compiler et téléverser : `pio run -t upload`, puis `pio device monitor`.
4. Vérifier la réception sur le Raspberry Pi 5 :
   `mosquitto_sub -h localhost -t "ismagi/ci3ia/kaoutar-aya/station/#" -v`
5. En service dehors : `MODE_VEILLE 1` (veille profonde de 300 s, réveil immédiat si la plaque de pluie est mouillée).

> **Windows : chemin trop long.** PlatformIO échoue si le dossier du projet a un chemin très long (`WinError 206`). Placez le dépôt dans un dossier court, par exemple `C:\iot\station-meteo-kaoutar`.

## Avec l'Arduino IDE (comme en TP)

Créer un dossier `station_meteo/` contenant `main.cpp` renommé `station_meteo.ino`, `config.h` et `secrets.h`. Installer les bibliothèques **PubSubClient**, **ArduinoJson**, **Adafruit BMP280 Library**, **DHT sensor library** et **Adafruit Unified Sensor**, puis choisir la carte « ESP32 Dev Module ».

## Étalonnage (A3)

| Réglage (`config.h`) | Comment le mesurer |
|---|---|
| `DECALAGE_TEMP_C`, `DECALAGE_HUM_PCT` | 30 min à côté d'un thermomètre de référence, puis écart moyen |
| `PLUIE_SEC_BRUT`, `PLUIE_MOUILLE_BRUT` | valeur `pluie_brut` affichée avec la plaque sèche, puis mouillée |
| `SEUIL_PLUIE` | intensité (0 à 1) à partir de laquelle on considère qu'il pleut ; modifiable à distance : `python3 collecte_edge.py --config 300 0.35` |
| `LDR_INVERSEE` | 1 si la luminosité baisse quand on éclaire la LDR |
| `ALTITUDE_SITE_M` | altitude du site, pour ramener la pression au niveau de la mer |
