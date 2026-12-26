# Contrat d'interface : station météo (commun à Aya et Kaoutar)

> Ce fichier est **identique dans les deux dépôts**. Toute modification se décide à deux, puis est copiée dans l'autre dépôt le même jour (tâche J1).
>
> Dépôts : [K40ut4r/station-meteo-kaoutar](https://github.com/K40ut4r/station-meteo-kaoutar) (volet A) et [Aya04LA/station-meteo-aya](https://github.com/Aya04LA/station-meteo-aya) (volet B).

## 0. Plateforme et langages (architecture Edge AI du cours AIoT)

| Équipement | Rôle | Langage | Outils |
|---|---|---|---|
| **ESP32** DevKit V1 | Acquisition des capteurs, publication MQTT (*publisher*) | **C++** (framework Arduino) | PlatformIO ; bibliothèques PubSubClient, ArduinoJson, Adafruit BMP280, DHT sensor library |
| **Raspberry Pi 5** | Broker Mosquitto + collecte + apprentissage + inférence (*subscriber* et plateforme Edge AI) | **Python 3** | Raspberry Pi OS 64 bits (Bookworm), paquets `apt` : paho-mqtt, NumPy, pandas, scikit-learn, Matplotlib, requests |
| PC | Supervision | — | MQTTX, SSH, `scp` |

Règles sur le Raspberry Pi 5 :
- Bibliothèques installées avec `sudo apt install python3-...` comme dans le cours (le `pip` système est bloqué). Ce qui n'existe pas en paquet `apt` (Streamlit) va dans un environnement virtuel : `python3 -m venv --system-site-packages ~/meteo/.venv`.
- **Tout l'apprentissage et l'inférence se font sur le Raspberry Pi 5** (Edge AI). Modèles sauvegardés avec `pickle` (`modele_*.pkl`, modèle + normaliseur).
- Alimentation officielle **5 V 5 A USB-C** et ventilateur actif (*Active Cooler*) conseillés pendant l'entraînement.

## 1. Identifiants

- `station_id` : `meteo-01`
- Préfixe MQTT (format du cours) : **`ismagi/ci3ia/kaoutar-aya/station`**, noté `<P>` ci-dessous
- Horodatages : **UTC, ISO 8601** (`2026-12-22T10:05:00Z`)
- Période de mesure : **300 s** (veille profonde entre deux mesures). En cas de pluie détectée : 60 s.

## 2. Topics MQTT (broker Mosquitto sur le Raspberry Pi 5, port 1883, réseau local)

| Topic | Sens | QoS | Retain | Contenu |
|---|---|---|---|---|
| `<P>/mesures` | ESP32 → RPi | 1 | non | JSON complet des mesures (§3) : **source principale** pour la collecte |
| `<P>/temperature` | ESP32 → RPi | 0 | non | texte, ex. `14.6` |
| `<P>/humidite` | ESP32 → RPi | 0 | non | texte, ex. `71.2` |
| `<P>/pression` | ESP32 → RPi | 0 | non | texte, ex. `1012.4` (hPa, niveau de la mer) |
| `<P>/luminosite` | ESP32 → RPi | 0 | non | texte, ex. `70.2` (%) |
| `<P>/pluie` | ESP32 → RPi | 0 | non | `PLUIE` ou `PAS_DE_PLUIE`, **publié en dernier** (clôt le cycle, comme dans le cours) |
| `<P>/etat` | ESP32 → RPi | 1 | oui | `en_ligne` / `hors_ligne` (testament LWT) |
| `<P>/alerte/pluie` | ESP32 → RPi | 1 | oui | `{"ts": "...", "pluie": true, "intensite": 0.72}` |
| `<P>/config` | RPi → ESP32 | 1 | oui | `{"periode_s": 300, "seuil_pluie": 0.35}` |
| `<P>/prevision/temp_press` | RPi → dashboard | 0 | oui | prévision T et P à +1/+2/+3 h (Kaoutar, `prevision_edge.py`, §4) |
| `<P>/prevision/pluie` | RPi → dashboard | 0 | oui | probabilité de pluie à 3 h + API corrigée (Aya, `inference_edge.py`, §4) |

Les topics simples (`temperature` … `pluie`) gardent la compatibilité avec les scripts du cours (`collecte_edge.py`, `surveillance_edge.py`) et avec MQTTX (abonnement à `<P>/#`). Le JSON `<P>/mesures` évite le problème de synchronisation signalé dans le cours (un seul message par cycle, avec horodatage et numéro `seq`).

## 3. Message de mesures (ESP32 → `<P>/mesures` et `GET http://<ip-esp32>/api/mesures`)

```json
{
  "station_id": "meteo-01",
  "ts": "2026-12-22T10:05:00Z",
  "seq": 1532,
  "temp_c": 14.6,
  "hum_pct": 71.2,
  "press_hpa": 1012.4,
  "temp_bmp_c": 14.9,
  "lum_brut": 2875,
  "lum_pct": 70.2,
  "pluie_brut": 3610,
  "pluie": false,
  "batt_v": 3.94,
  "rssi_dbm": -67,
  "fw": "1.0.0"
}
```

Règles : nombres avec **1 décimale** (2 pour `batt_v`) ; `null` si un capteur est en défaut (jamais `0` ni `-999`) ; pression **ramenée au niveau de la mer** (QNH) avec l'altitude du site définie dans `config.h`.

### Fichier CSV sur le Raspberry Pi (`~/meteo/donnees/mesures.csv`)

Une ligne par message JSON reçu (écrite par `collecte_edge.py`), en-tête :
`Date_Heure,seq,Temperature,Humidite,Pression,Temp_BMP,Luminosite,Pluie_brut,Pluie,Batterie,RSSI`

- `Date_Heure` : `ts` de l'ESP32 (UTC), ou heure de réception si `ts` est `null` ou décalé de plus d'un jour.
- `Pluie` : `1` = pluie, `0` = sec. Une valeur invalide ou `null` donne une case vide.
- Doublons (même `seq`, possibles avec QoS 1) ignorés.

Autres fichiers dans `~/meteo/donnees/` : `historique_open_meteo.csv` (archive horaire, 2 ans), `api_open_meteo.csv` (prévisions de l'API de -1 h à +3 h autour de chaque requête), `donnees_horaires.csv` (mesures nettoyées + API alignées + Δp), `previsions.csv` (Kaoutar), `previsions_pluie.csv` (Aya). Modèles dans `~/meteo/modeles/`.

## 4. Messages de prévision (RPi → dashboard)

Deux topics séparés, pour que chacune publie son modèle sans écraser l'autre (messages conservés, `retain`).

`<P>/prevision/temp_press` (Kaoutar) :
```json
{
  "ts": "2026-12-22T10:05:00Z",
  "temp_c":    {"h1": 15.1, "h2": 15.8, "h3": 16.0},
  "press_hpa": {"h1": 1012.0, "h2": 1011.5, "h3": 1011.1},
  "modele": {"prevision": "gradient_boost_v1"}
}
```
`"modele": {"prevision": "persistance"}` quand le modèle ou les 24 h de mesures manquent.

`<P>/prevision/pluie` (Aya) :
```json
{
  "ts": "2026-12-22T10:05:00Z",
  "proba_pluie_3h": 0.64,
  "pluie_prevue": true,
  "dP_1h": -0.6, "dP_3h": -1.8, "tendance": "baisse",
  "api_brute_temp_c":    {"h1": 15.9, "h2": 16.5, "h3": 16.7},
  "api_corrigee_temp_c": {"h1": 15.4, "h2": 16.1, "h3": 16.3},
  "modele": {"classif": "v1", "biais": "v1"}
}
```

## 5. Brochage ESP32 DevKit V1 (uniquement l'ADC1, car l'ADC2 est inutilisable avec le Wi-Fi)

| Fonction | GPIO | Remarque |
|---|---|---|
| DHT22 (ou DHT11 du kit) data | 4 | pull-up 10 kΩ sur le PCB ; type choisi par `DHT_TYPE` dans `config.h` |
| BMP280 SDA / SCL | 21 / 22 | I²C, adresse 0x76 (0x77 si SDO à 3,3 V) |
| LDR (pont avec 10 kΩ) | 34 | ADC1_CH6, entrée seule |
| Pluie AO (LM393) | 35 | ADC1_CH7 |
| Pluie DO (LM393) | 27 | réveil `ext0` de la veille profonde |
| Alimentation du capteur de pluie | 32 | ON seulement pendant la mesure (limite l'électrolyse) |
| Mesure de la batterie (pont 100k/100k) | 33 | ADC1_CH5 |
| Buzzer | 25 | |
| LED d'alerte | 26 | résistance 220 Ω |

## 6. Interface mécanique PCB ↔ boîtier

- PCB **60 × 80 mm**, 4 trous **Ø3,2** à **53 × 73 mm** d'entraxe (3,5 mm des bords).
- Hauteur des composants ≤ **25 mm** au-dessus du PCB ; connecteurs des capteurs (JST-XH) **sur le bord bas**, du côté des presse-étoupes.
- Câbles : 1 câble 4 fils (I²C) et 1 câble 3 fils (DHT) vers l'abri, 2 fils vers la LDR, 2 fils vers la plaque de pluie.
- Le Raspberry Pi 5 reste **à l'intérieur** (il n'est pas dans le boîtier imprimé) : il communique avec l'ESP32 par Wi-Fi.

## 6 bis. Organisation sur le Raspberry Pi 5

```
~/meteo/
├── station-meteo-aya/       (git clone du dépôt d'Aya ; serveur/.env ici)
├── station-meteo-kaoutar/   (git clone du dépôt de Kaoutar)
├── donnees/                 (CSV, hors Git)
├── modeles/                 (*.pkl et métriques, hors Git)
├── sauvegardes/             (sauvegarde quotidienne des CSV)
└── .venv/                   (Streamlit)
```

`serveur/installer_rpi5.sh` puis `serveur/installer_services.sh` (dépôt d'Aya) installent tout, y compris le service de prévision de Kaoutar et sa page Streamlit.

## 7. Sécurité et quotas

- Aucun secret dans Git : `firmware/include/secrets.h` et `serveur/.env` sont dans `.gitignore`. On ne publie que les fichiers `*.example`.
- Mosquitto : `allow_anonymous true` seulement pendant les premiers essais en TP (réseau local de la salle). Ensuite : `serveur/mosquitto/securiser.sh` crée les utilisateurs `meteo01` (ESP32), `serveur` (scripts du Pi) et `superviseur` (MQTTX, lecture seule) avec `mosquitto_passwd` et active l'ACL (`serveur/mosquitto/acl.example`). Le port 1883 n'est jamais ouvert sur Internet.
- API Open-Meteo : accès public en lecture seule, **au plus 1 requête toutes les 15 min** avec cache local. Respecter la limite d'usage non commercial.
- Point d'accès JSON local de l'ESP32 : lecture seule (`GET /api/mesures`, toute autre requête reçoit 405), limité à 1 requête par seconde (sinon 429). Disponible en mode continu (`MODE_VEILLE 0`) ; en veille profonde, l'ESP32 n'est pas joignable entre deux mesures.
- Tableau de bord Streamlit : port 8501, réseau local uniquement.
