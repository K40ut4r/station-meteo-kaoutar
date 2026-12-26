# Rapport : volet A (Kaoutar)

Station météo locale et prévision à court terme (Sujet 15). Projet IoT ISMAGI, CI3 IA, avec Aya (volet B).

> **Brouillon à compléter.** Les sections marquées 📝 attendent vos mesures réelles : cotes au pied à coulisse, consommation, photos et résultats sur les données de la station. Les résultats de la prévision (§3.4) sont réels : ils viennent de l'historique Open-Meteo de Rabat (24/12/2024 au 24/12/2026). Ils ont été calculés sur PC ; relancez `entrainer_prevision.py` sur le Raspberry Pi 5 pour obtenir les chiffres finaux.

## 1. Boîtier imprimé en 3D (A1, A2)

### 1.1 Choix du concept
Nous avons comparé trois concepts. Nous avons retenu l'**abri multi-plaques** (type Stevenson), déporté sur un bras de 200 mm, avec un boîtier électronique séparé :
- Les lamelles en assiette inversée bloquent le soleil direct et la pluie, et l'air circule entre elles. Sans cela, la température mesurée au soleil peut être fausse de plusieurs degrés.
- L'électronique (ESP32, régulateur, batterie) chauffe : elle est placée **hors de l'abri**, dans un boîtier sous le bras, contre le mât.
- Le capteur de pluie est incliné à 30° pour que l'eau s'écoule. La LDR est sous un dôme dans le chapeau.

![Assemblage](../cad/apercus/01_vue_3D_assemblage.png)

### 1.2 Pièces et cotes
| Pièce | Dimensions (mm) | Quantité |
|---|---|---|
| 01 Chapeau + LDR | 130 × 130 × 13,7 | 1 |
| 02 Lamelle | 120 × 120 × 16 | 6 |
| 03 Base de l'abri | 160 × 120 × 16 | 1 |
| 04 Support des capteurs | 34 × 14 × 74 | 1 |
| 05 Bras | 200 × 76 × 55 | 1 |
| 06 Support de mât | 180 × 76 × 40 | 1 |
| 07 Support de pluie (30°) | 90 × 62,6 × 48,5 | 1 |
| 08 Boîtier électronique | 125 × 105 × 43,5 | 1 |
| 09 Couvercle | 125 × 105 × 9 | 1 |

Les cotes viennent du script paramétrique `cad/generer_pieces.py`. Le plan coté est dans `cad/apercus/03_plan_cote_face.png`.

📝 Ajouter le tableau `cad/mesures_reelles.md` rempli et les ajustements faits.

### 1.3 Impression
PETG blanc (il résiste aux UV et à la chaleur mieux que le PLA, et le blanc réfléchit le soleil). Couches de 0,2 mm, remplissage 20 %, 3 périmètres, aucun support : chaque pièce est orientée pour l'impression.
📝 Durée et masse de chaque pièce, photos de l'impression et du montage à blanc.

## 2. Firmware ESP32 en C++ (A3, A4)

### 2.1 Architecture
Le code est dans `firmware/src/main.cpp` (PlatformIO, framework Arduino). Il reprend la structure du TP3 du cours (`connecterWiFi`, `assurerConnexion`, `surMessage`, publication sur `ismagi/ci3ia/<prénom>/station/...`) et l'étend :

| Étape | Détail |
|---|---|
| Lecture | DHT22/DHT11 (2 essais si `nan`), BMP280 en mode forcé, pression ramenée au niveau de la mer, LDR (%), pluie AO (moyenne de 8 lectures) + DO, batterie (pont 100 k/100 k) |
| Étalonnage | décalages `DECALAGE_TEMP_C` et `DECALAGE_HUM_PCT`, seuils sec/mouillé `PLUIE_SEC_BRUT` et `PLUIE_MOUILLE_BRUT` dans `config.h` |
| Erreurs | capteur absent ou valeur invalide → `null` dans le JSON (jamais 0 ni -999) |
| Heure | NTP en UTC à chaque réveil ; sans NTP, `ts = null` et le Pi met l'heure de réception |
| MQTT | JSON complet sur `<P>/mesures`, puis topics simples, avec **pluie en dernier** (clôt le cycle, comme dans le cours) ; testament `hors_ligne` sur `<P>/etat` |
| Configuration | abonnement à `<P>/config` (retain) : période et seuil de pluie modifiables depuis le Pi, valeurs bornées |
| Alerte | début et fin de pluie : 3 bips + LED, publication sur `<P>/alerte/pluie` |
| Veille | veille profonde de 300 s (60 s s'il pleut), réveil aussi par la sortie DO du capteur de pluie (`ext0`) |
| JSON local | mode continu : `GET /api/mesures`, en lecture seule (sinon 405), 1 requête/s au plus (sinon 429) |

### 2.2 Choix pour la sécurité
- Le Wi-Fi et le mot de passe MQTT sont dans `secrets.h`, **ignoré par Git**. Seul `secrets.example.h` est publié.
- Le broker est sur le réseau local (Mosquitto sur le Pi) : rien n'est exposé sur Internet.
- L'ESP32 n'accepte que deux paramètres bornés sur `<P>/config` (30-3600 s, seuil 0,05-0,95). Un message faux ne peut pas le bloquer.

### 2.3 Autonomie
Pendant la veille, seul le capteur de pluie reste alimenté (par GPIO 32, maintenue à l'état haut), pour pouvoir réveiller l'ESP32. Il est coupé dès qu'il pleut pour limiter l'électrolyse de la plaque.
📝 Mesurer le courant en veille et pendant un cycle (multimètre en série), puis calculer l'autonomie :
`autonomie (h) = capacité (mAh) / (I_veille + I_actif × t_actif / 300)`.

## 3. Prévision de la température et de la pression à 1-3 h (A5, A6)

### 3.1 Données
- **Pré-entraînement** : archive horaire Open-Meteo (`telecharger_historique.py`), 2 ans pour Rabat (34,02 N, 6,84 O), soit 17 544 heures. Une seule requête, mise en cache 24 h.
- **Données de la station** : `mesures.csv` (collecte d'Aya), en moyennes horaires.

### 3.2 Préparation (`preparer_donnees.py`)
- Grille horaire régulière ; les trous de 3 h au plus sont interpolés.
- Entrées pour chaque heure *t* : T(t) et P(t), les écarts T(t) − T(t−k) et P(t) − P(t−k) pour k = 1 à 23 h, et l'heure et le jour de l'année codés en sinus et cosinus. Soit 52 variables.
- Sorties : **écarts** T(t+h) − T(t) et P(t+h) − P(t) pour h = 1, 2 et 3 h. Le modèle prédit un écart et non une valeur absolue : il reste donc juste sur les mesures de la station même si le capteur a un biais par rapport à l'API.
- Découpage **chronologique** 70 / 15 / 15 (sans mélange, pour ne pas apprendre avec le futur).

### 3.3 Modèles
| Modèle | Rôle |
|---|---|
| Persistance | référence : « il fera comme maintenant » |
| Tendance 3 h | référence : on prolonge la pente des 3 dernières heures |
| Ridge | régression linéaire régularisée, avec normalisation |
| Gradient boosting | `HistGradientBoostingRegressor`, un modèle par sortie |

Le meilleur modèle sur la validation est sauvegardé avec son normaliseur dans `modele_prevision.pkl` (pickle, comme dans le cours).

### 3.4 Résultats (jeu de test : 06/09/2026 au 24/12/2026, 2 628 heures)

MAE (RMSE entre parenthèses), en °C pour T et en hPa pour P :

| Horizon | Persistance | Tendance 3 h | **Gradient boosting** | Gain |
|---|---|---|---|---|
| T +1 h | 0,69 (0,97) | 0,61 (0,90) | **0,32 (0,48)** | −54 % |
| T +2 h | 1,30 (1,79) | 1,29 (1,88) | **0,53 (0,76)** | −59 % |
| T +3 h | 1,88 (2,50) | 2,05 (2,95) | **0,69 (0,95)** | −64 % |
| P +1 h | 0,33 (0,42) | 0,33 (0,43) | **0,18 (0,25)** | −45 % |
| P +2 h | 0,61 (0,75) | 0,70 (0,88) | **0,29 (0,39)** | −52 % |
| P +3 h | 0,84 (1,03) | 1,14 (1,39) | **0,39 (0,53)** | −54 % |

Le gradient boosting divise l'erreur de la persistance par 2 à 3. La simple tendance n'aide qu'à +1 h et devient pire que la persistance à +3 h, car elle prolonge une pente qui s'inverse (le cycle jour/nuit). Le modèle, lui, apprend ce cycle grâce à l'heure codée en sinus et cosinus.

![Prévision sur le jeu de test](figures/prevision_test.png)

📝 Évaluation sur les mesures de la station (`entrainer_prevision.py --local`) après quelques jours de collecte. Comparer aussi la MAE en direct affichée sur la page Streamlit.

### 3.5 Déploiement Edge AI (`prevision_edge.py`)
- Service systemd sur le Raspberry Pi 5, abonné à `<P>/mesures`.
- À chaque mesure (au plus toutes les 4 min), le script calcule les moyennes horaires des 48 dernières heures, prédit, publie sur `<P>/prevision/temp_press` (retain) et ajoute une ligne à `previsions.csv`.
- Sans modèle ou sans 24 h de mesures, il publie la **persistance** et l'indique dans le champ `modele`.
- Entraînement sur PC : environ 5 s pour le gradient boosting. 📝 Mesurer le temps sur le Pi 5.

## 4. Page Streamlit « Prévisions IA » (A7)
Le fichier est `dashboard/previsions_ia.py`. Il est intégré automatiquement dans l'application d'Aya par `installer_services.sh`. La page montre :
- la dernière prévision à +1, +2 et +3 h et l'écart avec la valeur actuelle ;
- la courbe prévision/réel : chaque prévision faite à *t* est comparée à la mesure réelle de *t + h*, avec la MAE et la RMSE en direct ;
- le tableau MAE/RMSE du jeu de test et le gain par rapport à la persistance.

## 5. Conclusion
📝 Bilan : ce qui marche, les limites (pas de rayonnement solaire mesuré, une seule station, pré-entraînement sur des données de modèle et non de capteur), et les améliorations possibles (réentraînement mensuel sur les données locales, mémoire tampon des mesures quand le Wi-Fi est coupé).
