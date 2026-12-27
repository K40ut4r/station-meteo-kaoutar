# Station météo locale : volet A (Kaoutar)

Projet IoT, sujet 15 : *Station météo locale et prévision à court terme* (binôme Aya et Kaoutar).
Ce dépôt contient **ma moitié du projet** : boîtier 3D, firmware ESP32 et modèle de prévision. Le serveur, le PCB et la classification sont dans le dépôt d'Aya : [Aya04LA/station-meteo-aya](https://github.com/Aya04LA/station-meteo-aya).

## 👥 Un projet commun : Kaoutar et Aya

Ce projet est réalisé **à deux** par **Kaoutar** et **Aya** (ISMAGI, CI3 IA, encadrant : Pr Moussa Abdillah). La station complète a besoin **des deux dépôts** :

| Dépôt | Autrice | Contenu |
|---|---|---|
| [**K40ut4r/station-meteo-kaoutar**](https://github.com/K40ut4r/station-meteo-kaoutar) | Kaoutar ([@K40ut4r](https://github.com/K40ut4r)) | boîtier 3D, firmware ESP32 (C++), prévision T/P à 1-3 h, page « Prévisions IA » |
| [**Aya04LA/station-meteo-aya**](https://github.com/Aya04LA/station-meteo-aya) | Aya ([@Aya04LA](https://github.com/Aya04LA)) | PCB, serveur Raspberry Pi 5, collecte MQTT, Open-Meteo, IA pluie et biais, dashboard |

Fichiers communs, identiques dans les deux dépôts :
- 🛠️ **[GUIDE_MONTAGE.md](GUIDE_MONTAGE.md)** : architecture (où placer chaque appareil), câblage, montage, collecte des données, puis ordre d'exécution des codes jusqu'aux résultats.
- 🔌 **[CONTRAT_INTERFACE.md](CONTRAT_INTERFACE.md)** : brochage, topics MQTT, format JSON et CSV.

![Architecture du site](docs/montage/01_architecture_site.svg)

**Langages et matériel :** C++ sur l'ESP32 (PlatformIO, framework Arduino) ; Python 3 sur le **Raspberry Pi 5** (broker Mosquitto, apprentissage et inférence en local : Edge AI).

| Dossier | Contenu |
|---|---|
| `cad/` | Script paramétrique des pièces (`generer_pieces.py`), rendus, fiche technique |
| `impression-3d/` | STL prêts à importer dans Tinkercad et à imprimer (déjà orientés) |
| `firmware/` | Code ESP32 en **C++** (PlatformIO) : capteurs, MQTT, JSON local, veille profonde |
| `ia-prevision/` | Prévision de la T et de la P à 1-3 h en **Python** (scikit-learn, entraînée sur le Raspberry Pi 5, modèle `.pkl`) |
| `dashboard/` | Page Streamlit « Prévisions IA » (Python, sur le Raspberry Pi 5) |
| `rapport/` | Mes sections du rapport |
| `docs/montage/` | Schémas du guide de montage (site, capteurs, câblage, flux des données) |

- Tâches et planning : [TACHES.md](TACHES.md) (46 h)
- Format JSON, topics MQTT, brochage : [CONTRAT_INTERFACE.md](CONTRAT_INTERFACE.md) (commun aux deux dépôts)
- Design du boîtier : [cad/FICHE_TECHNIQUE.md](cad/FICHE_TECHNIQUE.md)

![Station](cad/apercus/01_vue_3D_assemblage.png)

## Sécurité
Le fichier `firmware/include/secrets.h` (Wi-Fi, MQTT) n'est **jamais** publié. Copier `secrets.example.h` en `secrets.h` et le remplir localement.

## État du projet (26/12/2026)

| Partie | État |
|---|---|
| Boîtier 3D (9 pièces STL) | ✅ dessiné, importé dans Tinkercad ; à imprimer |
| Firmware `src/main.cpp` | ✅ écrit, **compile** (PlatformIO, espressif32 9.0.0) ; à tester sur la carte |
| Prévision T/P à 1-3 h | ✅ entraînée sur 2 ans d'historique Open-Meteo : MAE −54 à −64 % par rapport à la persistance |
| Service Edge AI `prevision_edge.py` | ✅ testé de bout en bout avec un broker MQTT et un faux ESP32 |
| Page Streamlit « Prévisions IA » | ✅ testée dans l'application d'Aya |
| Rapport | 📝 brouillon : [rapport/rapport_kaoutar.md](rapport/rapport_kaoutar.md) |

Ce qui reste à faire sur le matériel : mesurer les composants, imprimer, câbler, étalonner, mesurer la consommation, installer la station dehors et réentraîner avec les données locales.

## Installation rapide sur le Raspberry Pi 5

```bash
mkdir -p ~/meteo && cd ~/meteo
git clone https://github.com/K40ut4r/station-meteo-kaoutar.git
git clone https://github.com/Aya04LA/station-meteo-aya.git   # serveur, collecte, dashboard
cd station-meteo-aya/serveur && bash installer_rpi5.sh && cp .env.example .env && bash installer_services.sh
cd ~/meteo/station-meteo-kaoutar/ia-prevision && python3 telecharger_historique.py && python3 entrainer_prevision.py
sudo systemctl restart meteo-prevision
```
