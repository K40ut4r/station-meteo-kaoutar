# Guide de montage, de collecte et d'exécution : du matériel au projet terminé

Projet IoT ISMAGI CI3 IA, sujet 15 : *Station météo locale et prévision à court terme*.
Binôme **Kaoutar** ([K40ut4r/station-meteo-kaoutar](https://github.com/K40ut4r/station-meteo-kaoutar)) et **Aya** ([Aya04LA/station-meteo-aya](https://github.com/Aya04LA/station-meteo-aya)).
Ce guide est **identique dans les deux dépôts**. Il suit l'ordre réel du travail : vérifier le matériel, tout tester sur la table, imprimer et monter, installer dehors, collecter, puis lancer les codes qui terminent le projet.

| | |
|---|---|
| Brochage, topics MQTT, format JSON | [CONTRAT_INTERFACE.md](CONTRAT_INTERFACE.md) |
| Cotes et pièces du boîtier 3D | [cad/FICHE_TECHNIQUE.md](https://github.com/K40ut4r/station-meteo-kaoutar/blob/main/cad/FICHE_TECHNIQUE.md) (dépôt de Kaoutar) |
| Schéma électrique du PCB | [pcb/SCHEMA.md](https://github.com/Aya04LA/station-meteo-aya/blob/main/pcb/SCHEMA.md) (dépôt d'Aya) |

---

## 1. Architecture : où va chaque appareil

![Architecture du site](docs/montage/01_architecture_site.svg)

| Appareil | Où | Pourquoi |
|---|---|---|
| **Abri à lamelles** (DHT22, BMP280, LDR) | dehors, **1,5 à 2 m** au-dessus d'herbe ou de terre, **à 2 m au moins** d'un mur | norme des stations météo : l'air mesuré n'est pas chauffé par le sol, le béton ou le mur |
| **Bras** | pointe vers le **sud** | l'ombre du mât ne tombe jamais sur l'abri, la LDR ou la plaque de pluie |
| **Plaque de pluie FC-37** | sur le bras, inclinée à 30° | l'eau s'écoule : la plaque sèche après la pluie |
| **Boîtier** (ESP32, PCB, LM393, batterie) | sous le bras, contre le mât, presse-étoupes **vers le bas** | la chaleur de l'ESP32 ne fausse pas la mesure ; l'eau ne rentre pas |
| **Raspberry Pi 5** | **à l'intérieur**, près du routeur (Ethernet de préférence), alimentation officielle 27 W | ce n'est pas un appareil d'extérieur ; il doit rester allumé 24 h/24 |
| **Routeur Wi-Fi** | à **15 m au plus** de la station, **1 mur au plus** | l'ESP32 n'a qu'une petite antenne : il faut un RSSI meilleur que −75 dBm |
| **PC ou téléphone** | n'importe où sur le même réseau | dashboard : `http://IP-du-Pi:8501` |
| **Alimentation de la station** | USB 5 V par une rallonge d'extérieur (conseillé pendant la collecte), ou batterie 18650 dans le boîtier | la collecte ne doit pas s'arrêter pendant 3 jours ou plus |

> **Wi-Fi de l'école :** il isole souvent les appareils entre eux, comme le cours le signale, et il ne garde pas une station allumée la nuit. Pour la collecte, installez la station **chez l'une de vous** : jardin, terrasse, balcon dégagé. À défaut, utilisez un téléphone en partage de connexion. Le Pi et l'ESP32 doivent être sur **le même réseau**.

### Position de chaque capteur sur la station

![Placement des capteurs](docs/montage/02_placement_station.svg)

### Câblage

Un seul **câble Ethernet** (8 fils, environ 0,6 m) relie le boîtier à l'abri et à la plaque de pluie. Le code couleur ci-dessous est le même aux deux bouts.

![Câblage](docs/montage/03_cablage.svg)

| Fil Ethernet | Signal | Côté boîtier | Côté abri ou plaque |
|---|---|---|---|
| orange-blanc | 3V3 | J2.1 | jonction 3V3 → VCC du DHT22, VCC du BMP280, patte 1 de la LDR |
| orange | GND | J2.2 | jonction GND → GND du DHT22, GND du BMP280 |
| vert-blanc | SDA | J2.3 | SDA du BMP280 |
| vert | SCL | J2.4 | SCL du BMP280 |
| bleu-blanc | DHT DATA | J3.2 | DATA du DHT22 |
| bleu | LDR | J5.2 | patte 2 de la LDR |
| marron-blanc | plaque, borne 1 | entrée du module LM393 | borne 1 de la FC-37 |
| marron | plaque, borne 2 | entrée du module LM393 | borne 2 de la FC-37 |

Le module **LM393** reste dans le boîtier : il est relié à J4 par 4 fils Dupont (VCC, GND, AO, DO). Les broches J3.1, J3.3 et J5.1 restent vides, car le 3V3 et le GND sont répartis dans l'abri par la jonction (Wago 221, ou soudure et gaine thermo).
**Alimentation :** soit le câble USB directement dans l'ESP32, soit le 5 V sur J1, **jamais les deux en même temps**. Les capteurs sont tous en **3,3 V**.

---

## 2. Liste du matériel à vérifier le premier jour

| ✔ | Électronique | ✔ | Quincaillerie et outils |
|---|---|---|---|
| ☐ | ESP32 DevKit V1 + câble micro-USB **de données** | ☐ | 3 tiges M4 inox de 135 mm, écrous, rondelles, 3 écrous borgnes |
| ☐ | DHT22 (**ou DHT11** : voir l'encadré) | ☐ | vis M5 (4 × 50, 4 × 45, 4 × 20) et écrous, vis M3 et rondelles larges |
| ☐ | BMP280 (module GY-BMP280, 3,3 V) | ☐ | 2 colliers inox 70-90 mm, 10 colliers plastiques anti-UV |
| ☐ | Capteur de pluie FC-37 + module LM393 | ☐ | 2 presse-étoupes PG7, silicone neutre transparent |
| ☐ | LDR + résistances (2 × 10 kΩ, 2 × 100 kΩ, 220 Ω) | ☐ | **câble Ethernet cat5** d'environ 1 m, 2 Wago 221 ou gaine thermo |
| ☐ | Buzzer actif + LED rouge 5 mm, C 100 nF et 10 µF | ☐ | mât Ø25 à Ø60 (tube PVC, manche, poteau de clôture) |
| ☐ | Raspberry Pi 5 + alimentation 27 W + microSD ≥ 32 Go | ☐ | fer à souder, multimètre, pied à coulisse, tournevis |
| ☐ | Breadboard + fils Dupont | ☐ | bobine de **PETG blanc** (environ 0,6 kg) |

> **DHT11 au lieu du DHT22 ?** Changez `#define DHT_TYPE DHT11` dans `firmware/include/config.h`. Le DHT11 est plus grand : vérifiez au pied à coulisse qu'il tient sur le support 04 (sinon, il faut ajuster `generer_pieces.py`).
> **Câble de données :** si le PC ne voit pas l'ESP32, essayez un autre câble USB (beaucoup ne servent qu'à charger), puis installez le pilote CP210x ou CH340.

---

## 3. Étape A : tout tester sur la table (jour 1, ensemble, environ 3 h)

**Règle d'or : on ne monte rien dans le boîtier avant que la chaîne complète fonctionne sur breadboard.**

### A1. Aya : préparer le Raspberry Pi 5
1. Avec **Raspberry Pi Imager**, installez *Raspberry Pi OS (64-bit)*. Dans les réglages, choisissez le nom d'hôte `meteo-pi`, l'utilisateur et le mot de passe, le Wi-Fi, et **activez SSH**.
2. Depuis le PC : `ssh utilisateur@meteo-pi.local`, puis :
   ```bash
   mkdir -p ~/meteo && cd ~/meteo
   git clone https://github.com/Aya04LA/station-meteo-aya.git
   git clone https://github.com/K40ut4r/station-meteo-kaoutar.git
   cd station-meteo-aya/serveur
   bash installer_rpi5.sh          # Mosquitto, bibliothèques Python, Streamlit ; affiche l'IP du Pi
   cp .env.example .env            # vérifier SITE_LAT / SITE_LON (lieu de la station)
   bash installer_services.sh      # 5 services systemd + sauvegarde automatique
   ```
3. **Notez l'IP du Pi** (`hostname -I`) et donnez-la à Kaoutar. Pour qu'elle ne change pas, réservez-la dans le routeur (bail DHCP fixe).
4. Entraînez les modèles de départ, sur 2 ans d'historique Open-Meteo :
   ```bash
   cd ~/meteo/station-meteo-kaoutar/ia-prevision && python3 telecharger_historique.py && python3 entrainer_prevision.py
   cd ~/meteo/station-meteo-aya/ia-classification && python3 telecharger_historique.py && python3 entrainer_pluie.py
   sudo systemctl restart meteo-prevision meteo-inference
   ```
   ✍️ Notez le **temps d'entraînement sur le Pi** pour les rapports (il s'affiche à la fin).
5. Vérification : `systemctl status meteo-collecte meteo-openmeteo meteo-inference meteo-prevision meteo-dashboard` → les 5 services doivent être **active (running)**.

### A2. Kaoutar : ESP32 sur breadboard (en même temps)
1. Câblez sur la breadboard d'après le tableau de la section 1, avec les **mêmes couleurs** de fils. Le montage final en sera plus facile.
2. Dans `firmware/include/`, copiez `secrets.example.h` en `secrets.h`. Remplissez le Wi-Fi et `MQTT_HOST` (IP du Pi). **Ne jamais publier ce fichier** : il est déjà exclu par `.gitignore`.
3. Dans `config.h`, mettez `MODE_VEILLE 0` : mesure en continu, plus pratique pour les tests.
4. VS Code + PlatformIO : *Upload*, puis *Monitor* (115 200 bauds). Vous devez voir :
   ```
   WiFi connecte, IP : 192.168.x.x
   Heure NTP : 2027-01-..T..:..:..Z
   Connexion MQTT... Connecte !
   ===== STATION METEO =====
   Temperature : 18.4 C   Humidite : 61.0 %
   Pression    : 1016.2 hPa (BMP 19.1 C)
   ...
   Donnees publiees sur MQTT
   ```
   **Aucune valeur ne doit être `nan`.** « Erreur BMP280 » : vérifiez SDA et SCL, puis l'adresse (0x76 ou 0x77).

### A3. Ensemble : vérifier toute la chaîne
| Test | Commande ou action | Résultat attendu |
|---|---|---|
| MQTT | sur le Pi : `mosquitto_sub -h localhost -t "ismagi/ci3ia/kaoutar-aya/station/#" -v` | un message `…/mesures` à chaque cycle, puis `…/prevision/pluie` et `…/prevision/temp_press` |
| CSV | `tail -3 ~/meteo/donnees/mesures.csv` | une ligne par mesure |
| Dashboard | navigateur : `http://IP-du-Pi:8501` | page « Temps réel » remplie, station **en ligne** |
| Alerte pluie | mouiller la plaque | LED + buzzer, message `…/alerte/pluie`, bandeau rouge sur le dashboard |
| API locale | navigateur : `http://IP-de-l-ESP32/api/mesures` | le JSON de la dernière mesure (une requête par seconde au plus : 429 au-delà) |

✅ **Si les 5 tests passent, le logiciel est prêt.** Ensuite, on ne touche plus qu'au matériel.

### A4. Kaoutar : étalonnage (environ 1 h, valeurs dans `config.h`)
| Réglage | Méthode |
|---|---|
| `DECALAGE_TEMP_C`, `DECALAGE_HUM_PCT` | 30 min à côté d'un thermomètre ou d'un hygromètre de référence ; décalage = référence − mesure |
| `PLUIE_SEC_BRUT`, `PLUIE_MOUILLE_BRUT` | lire `pluie_brut` avec la plaque sèche, puis entièrement mouillée |
| `SEUIL_PLUIE` | 0,35 par défaut ; à baisser si quelques gouttes ne sont pas détectées |
| `LDR_INVERSEE` | éclairer la LDR avec une lampe : `lum_pct` doit **monter** ; sinon, mettre 1 |
| `ALTITUDE_SITE_M` | altitude du lieu de la station (carte topographique ou Google Earth) |

✍️ Recopiez ce tableau avec vos valeurs dans le rapport de Kaoutar.

---

## 4. Étape B : fabrication (jours 2 à 6, en parallèle)

### B1. Kaoutar : impression 3D
1. Mesurez au pied à coulisse le DHT, le BMP280, la plaque FC-37 et l'ESP32 et remplissez `cad/mesures_reelles.md`. Si une cote diffère de plus de 1 mm, modifiez le paramètre dans `cad/generer_pieces.py` et relancez le script.
2. Imprimez **d'abord la base 03 et une lamelle 02**, puis testez avec les tiges M4 : elles doivent s'empiler sans jeu et sans forcer.
3. Imprimez le reste en **PETG blanc** (réglages dans la fiche technique, 35 à 45 h au total).

### B2. Aya : PCB ou plaque à pastilles
1. Dessinez le PCB dans KiCad ou EasyEDA d'après `pcb/SCHEMA.md`. Si la commande n'arrive pas à temps, soudez sur une **plaque à pastilles** de 60 × 80 mm.
2. **Avant de mettre l'ESP32**, au multimètre : aucun court-circuit 3V3/GND ni VIN/GND.
3. ESP32 en place : refaites les tests A2 et A3 avec le PCB **à la place de la breadboard**.

---

## 5. Étape C : montage (jour 7, ensemble)

Suivez cet ordre : chaque étape se vérifie avant de passer à la suivante.

1. **Câble Ethernet :** coupez environ 0,8 m et dénudez 3 cm à chaque bout. Repérez les 8 fils avec le tableau de la section 1.
2. **Abri (intérieur) :**
   - Vissez le support 04 sur la base 03.
   - Fixez le DHT22 sur la face +Y et le BMP280 sur la face −Y.
   - Faites entrer le câble par le dessous de la base.
   - Faites les 2 jonctions (3V3 et GND), puis soudez ou sertissez vers les capteurs. Tenez les câbles avec des colliers dans les fentes du support.
3. **Abri (empilage) :**
   - Montez les 3 tiges M4 et empilez les 6 lamelles.
   - Collez la LDR dans le chapeau avec du silicone. Passez ses pattes dans la chambre et soudez-les au fil bleu et à la jonction 3V3.
   - Serrez les écrous borgnes **sans écraser** les lamelles.
4. **Plaque de pluie :** fixez la FC-37 sur le support 07 avec les rondelles larges. Séparez la paire marron du câble et soudez-la aux 2 bornes.
5. **Boîtier :**
   - Fixez le PCB sur ses 4 entretoises et le module LM393 à côté.
   - Faites passer le câble par le presse-étoupe gauche, puis branchez J2, J3, J5 et les fils marron sur le LM393.
   - Faites passer l'alimentation par le presse-étoupe droit.
6. **Test sur la table, station assemblée :** refaites le test A3. Les valeurs doivent être les mêmes qu'avec la breadboard.
7. **Firmware final :**
   - Mettez `MODE_VEILLE 1` dans `config.h`, puis téléversez.
   - Kaoutar mesure le courant (multimètre en série sur le 5 V) **en veille** et **pendant une mesure** pour le calcul d'autonomie du rapport.
8. **Sécurité MQTT (Aya) :**
   - Lancez `cd ~/meteo/station-meteo-aya/serveur/mosquitto && bash securiser.sh`.
   - Mettez `meteo01` et son mot de passe dans `secrets.h`, puis téléversez.
   - Mettez `serveur` et son mot de passe dans `serveur/.env`, puis `sudo systemctl restart meteo-collecte meteo-inference meteo-prevision`.
   - Vérifiez avec `mosquitto_sub` (avec `-u superviseur -P …`) que les messages arrivent toujours.
9. **Couvercle :** joint mousse ou silicone, 4 vis M3. Laissez l'évent Ø3 ouvert.
10. **Test d'étanchéité :** 10 min sous un arrosoir, puis ouvrez : le boîtier doit être sec.

---

## 6. Étape D : installation dehors

1. Choisissez l'emplacement d'après la section 1 : dégagé, sur l'herbe, à 2 m au moins des murs, loin des climatiseurs.
2. Plantez ou fixez le mât **bien vertical**. Placez le support de mât pour que l'abri soit à **1,5-2 m** du sol.
3. Serrez les 2 colliers inox. Tournez le bras vers le **sud** (boussole du téléphone).
4. Faites une **boucle de goutte** avec chaque câble sous le boîtier, puis fixez le câble au mât avec des colliers.
5. Branchez l'alimentation : rallonge d'extérieur, prise **à l'abri de la pluie**.
6. Vérifiez sur le dashboard :
   - la station est **en ligne** ;
   - **RSSI > −75 dBm** ;
   - une nouvelle mesure arrive toutes les 5 min.
   
   Si le RSSI est trop faible, rapprochez le routeur ou ajoutez un répéteur Wi-Fi.
7. 📸 Photos : vue d'ensemble, abri, boîtier ouvert, dashboard.

---

## 7. Étape E : collecte des données (au moins 3 jours, idéalement 7 ou plus)

Pendant la collecte, **tout tourne seul** : l'ESP32 mesure toutes les 5 min (toutes les minutes s'il pleut). Le Pi enregistre, interroge Open-Meteo toutes les 15 min, calcule les prévisions et sauvegarde les CSV chaque nuit.

**Chaque jour (2 min, Aya ou Kaoutar) :**
```bash
ssh utilisateur@meteo-pi.local
wc -l ~/meteo/donnees/mesures.csv          # doit augmenter d'environ 288 lignes par jour
tail -2 ~/meteo/donnees/mesures.csv        # dernière mesure de moins de 10 min
systemctl --failed                         # aucune ligne meteo-*
ls ~/meteo/sauvegardes | tail -2           # une archive par nuit
```
Si une valeur reste vide ou fausse, ou si la station est hors ligne : voyez le dépannage (section 9).
✍️ Tenez un **journal** (date, météo observée : pluie, soleil, vent, incidents). Il servira à vérifier les prévisions de pluie dans le rapport.

| Durée de collecte | Ce que l'on peut faire |
|---|---|
| 0 jour | modèles entraînés sur l'historique Open-Meteo (déjà faits à l'étape A1) |
| **3 jours (72 h)** | **correction de biais** (minimum imposé par `entrainer_biais.py`), comparaison mesure/API |
| 7 jours ou plus | évaluation `--local` plus fiable sur les vraies mesures, au moins une pluie observée si possible |

---

## 8. Étape F : lancer les codes qui terminent le projet

![Flux des données et ordre des codes](docs/montage/04_flux_donnees.svg)

Lancez ces commandes sur le Pi, **dans cet ordre**, après au moins 3 jours de collecte :

```bash
# 1. Aya : nettoyage et agrégation horaire (mesures + API alignées)
cd ~/meteo/station-meteo-aya/donnees && python3 nettoyage.py
#    → "Rapport du nettoyage : {... 'heures': N, 'heures_avec_api': M}"   (M doit être >= 72)

# 2. Aya : correction de biais API → local
cd ~/meteo/station-meteo-aya/ia-classification && python3 entrainer_biais.py
#    → tableau MAE : ecart_moyen_constant / ridge / gradient_boost + modèle retenu

# 3. Aya : classification de la pluie (réentraînée sur l'historique) + évaluation sur les mesures de la station
python3 entrainer_pluie.py --local
#    → précision, rappel, F1, AUC + bloc "MESURES LOCALES (N heures)"

# 4. Kaoutar : prévision T/P (réentraînée sur l'historique) + évaluation sur les mesures de la station
cd ~/meteo/station-meteo-kaoutar/ia-prevision && python3 entrainer_prevision.py --local
#    → MAE à +1, +2, +3 h contre la persistance, sur l'historique ET sur les mesures locales

# 5. Ensemble : relancer les services pour qu'ils chargent les nouveaux modèles
sudo systemctl restart meteo-inference meteo-prevision meteo-dashboard
```

**Où trouver les résultats pour les rapports :**

| Résultat | Fichier sur le Pi | Section du rapport |
|---|---|---|
| Métriques de prévision T/P | `~/meteo/modeles/metriques_prevision.json`, `prevision_test.png` | Kaoutar : résultats IA |
| Métriques pluie | `~/meteo/modeles/metriques_pluie.json` | Aya : classification |
| Métriques biais | `~/meteo/modeles/metriques_biais.json` | Aya : correction de biais |
| Prévisions faites en direct, puis comparées à la réalité | `~/meteo/donnees/previsions.csv`, `previsions_pluie.csv` + page « Prévisions IA » | les deux : validation sur le terrain |
| Données brutes et horaires | `~/meteo/donnees/mesures.csv`, `donnees_horaires.csv` | annexes |

Copiez les fichiers sur le PC : `scp -r utilisateur@meteo-pi.local:~/meteo/modeles ./resultats/`.
Sur le PC, dans le dossier de chaque dépôt, remplissez les parties 📝 de `rapport/rapport_kaoutar.md` et de `rapport/rapport_aya.md` avec **les vrais chiffres** : remplacez les valeurs simulées. Ajoutez les captures du dashboard et les photos.

Pour terminer, chacune **publie depuis son PC, sur son propre dépôt**, ses dernières modifications (valeurs d'étalonnage, rapports, figures) :
```bash
git add -A && git commit -m "Résultats de la collecte réelle" && git push
```
Vérifiez avant chaque `git push` que **`secrets.h` et `.env` n'apparaissent pas** dans `git status`.

---

## 9. Dépannage

| Problème | Cause probable | Solution |
|---|---|---|
| `nan` pour la température | DHT mal branché, mauvais `DHT_TYPE` | vérifier DATA (GPIO 4) et le pull-up R1 ; DHT11 ou DHT22 |
| « Erreur BMP280 » | SDA et SCL inversés, mauvaise adresse | inverser vert et vert-blanc ; SDO à GND (0x76) |
| « Echec connexion WiFi » | réseau 5 GHz, mauvais mot de passe, trop loin | l'ESP32 n'utilise que le **2,4 GHz** ; rapprocher le routeur |
| « Echec MQTT : 5 » | identifiants refusés après `securiser.sh` | `MQTT_USER` et `MQTT_PASSWORD` dans `secrets.h` |
| « Echec MQTT : -2 » | mauvaise IP du Pi, broker arrêté | `hostname -I` sur le Pi ; `systemctl status mosquitto` |
| Station « hors ligne » sur le dashboard | coupure d'alimentation ou de Wi-Fi | vérifier la rallonge ; regarder le RSSI des dernières mesures |
| Pluie détectée en permanence | plaque mal séchée, seuil trop bas | plaque à 30°, `PLUIE_MOUILLE_BRUT` à refaire, `SEUIL_PLUIE` plus haut ; ou `python3 collecte_edge.py --config 300 0.45` (sans retéléverser) |
| Température trop haute à midi | abri pas blanc, soleil sur la LDR ou le boîtier | lamelles blanches, bras vers le sud, rien au-dessus de l'abri |
| `entrainer_biais.py` : « Seulement N heures alignées » | moins de 72 h de collecte, ou Open-Meteo bloqué | attendre ; vérifier `systemctl status meteo-openmeteo` |
| Un service `meteo-*` en échec | erreur Python | `journalctl -u meteo-collecte -n 50` (même chose pour les autres services) |
| Le dashboard ne s'ouvre pas | mauvaise IP, service arrêté | `systemctl status meteo-dashboard` ; `http://IP:8501` depuis le **même** réseau |

---

## 10. Répartition du travail (rappel)

| Étape | Kaoutar | Aya |
|---|---|---|
| A : tests sur la table | ESP32, firmware, étalonnage | Raspberry Pi, services, modèles de départ |
| B : fabrication | impression 3D | PCB ou plaque à pastilles |
| C et D : montage et installation | ensemble (Kaoutar : mesure du courant) | ensemble (Aya : sécurité MQTT) |
| E : collecte | contrôle quotidien (en alternance) | contrôle quotidien (en alternance) |
| F : codes finaux | `entrainer_prevision.py --local`, rapport | `nettoyage.py`, `entrainer_biais.py`, `entrainer_pluie.py --local`, rapport |
