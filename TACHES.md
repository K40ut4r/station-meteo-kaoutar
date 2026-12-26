# Tâches de Kaoutar (volet A : mécanique, firmware ESP32 en C++, prévision IA en Python) : 46 h

`<P>` = préfixe MQTT `ismagi/ci3ia/kaoutar-aya/station` (voir CONTRAT_INTERFACE.md).

Les cases se cochent directement sur GitHub. Chaque bloc peut aussi devenir une *Issue* (titre = ligne en gras).

> **État au 26/12/2026 :** tout le code de ce volet est écrit et testé sur PC (voir « État du projet » dans le README). Les cases restent à cocher après les essais sur le vrai matériel.

## A1. Boîtier 3D : 7 h (J3 → J5)
- [ ] **Mesurer les composants réels** au pied à coulisse (DHT22, BMP280, FC-37, LDR, ESP32) et noter les cotes dans `cad/mesures_reelles.md` (1 h)
- [ ] Importer `impression-3d/*.stl` dans Tinkercad, vérifier les cotes par rapport aux mesures et ajuster les paramètres de `cad/generer_pieces.py` si besoin (2 h)
- [ ] Vérifier avec Aya les cotes du PCB (60 × 80, trous 53 × 73) et l'emplacement des connecteurs (0,5 h)
- [ ] Imprimer une pièce test (base + 1 lamelle) et vérifier l'empilement sur les tiges M4 (2 h)
- [ ] Captures d'écran Tinkercad, vue éclatée et plan coté pour le rapport (1,5 h)

## A2. Fabrication : 5 h (J5 → J6)
- [ ] Trancher les fichiers en PETG blanc, 0,2 mm, 20 % de remplissage (0,5 h)
- [ ] Lancer les impressions et surveiller les premières couches (6 lamelles, chapeau, base, bras, support de mât, support de pluie, boîtier, couvercle) (2,5 h)
- [ ] Ébavurer, repercer les trous M3/M4/M5, monter les écrous et faire un essai de montage à blanc (2 h)

## A3. Firmware C++ : lecture des capteurs et étalonnage : 6 h (J2)
- [ ] Projet PlatformIO (`firmware/platformio.ini`) + prototype sur breadboard avec le brochage du `CONTRAT_INTERFACE.md` (1,5 h)
- [ ] Lecture du DHT22 (ou DHT11 du kit), du BMP280 (pression ramenée au niveau de la mer), de la LDR, de la pluie AO/DO et de la batterie (2 h)
- [ ] Étalonnage : décalage du DHT22 par rapport à un thermomètre de référence, conversion de la LDR en %, seuil de pluie sec/mouillé (2 h)
- [ ] Gestion des erreurs capteur (`null` dans le JSON) (0,5 h)

## A4. Firmware C++ : communication et autonomie : 6 h (J4, J7)
- [ ] Wi-Fi et MQTT vers le broker du Raspberry Pi 5 : JSON sur `<P>/mesures` + topics simples (pluie publiée en dernier), QoS 1, LWT sur `<P>/etat` ; vérification avec MQTTX (2 h)
- [ ] Point d'accès JSON local `GET /api/mesures` avec limitation à 1 requête/s (1 h)
- [ ] Veille profonde de 300 s, réveil sur `ext0` (pluie DO), mesure de la consommation (2 h)
- [ ] Alerte pluie : buzzer et LED, publication sur `<P>/alerte/pluie` (1 h)

## A5. Données pour la prévision (Python) : 4 h (J6 → J9)
- [ ] Télécharger l'historique Open-Meteo (≥ 2 ans, horaire) pour la position du site : T 2 m et pression (1 h)
- [ ] Rééchantillonner à 1 h, interpoler les petits trous, créer les fenêtres (24 h en entrée → 1, 2 et 3 h en sortie) (2 h)
- [ ] Découpage chronologique train/val/test (sans mélange aléatoire) (1 h)

## A6. IA (Python, sur le Raspberry Pi 5) : prévision de la température et de la pression à 1-3 h : 8 h (J9)
- [ ] Modèle de référence : persistance et tendance linéaire (1 h)
- [ ] Modèle principal scikit-learn (Ridge ou gradient boosting) sur les retards et l'heure, **entraîné sur le Raspberry Pi 5**, sauvegardé en `modele_prevision.pkl` avec son normaliseur (4 h)
- [ ] Évaluation MAE et RMSE par horizon (1, 2, 3 h), comparaison avec la persistance (1,5 h)
- [ ] Script `prevision_edge.py` sur le Pi : chargement du `.pkl`, inférence à chaque nouvelle mesure, publication sur `<P>/prevision/temp_press` (1,5 h)

## A7. Streamlit (Python, sur le Raspberry Pi 5) : page « Prévisions IA » : 5 h (J9 → J10)
- [ ] Courbes prévision vs réel à 1, 2 et 3 h (2 h)
- [ ] Tableau des métriques MAE/RMSE et comparaison avec la persistance (1,5 h)
- [ ] Intégration dans l'application commune d'Aya (navigation, style) (1,5 h)

## A8. Rapport : 5 h (J10)
- [ ] Section boîtier 3D : comparaison des 3 concepts, choix, cotes, impression (2 h)
- [ ] Section firmware : architecture, veille profonde, consommation (1,5 h)
- [ ] Section modèle de prévision : données, méthode, résultats (1,5 h)

**Total : 7 + 5 + 6 + 6 + 4 + 8 + 5 + 5 = 46 h**

---

## Tâches communes (avec Aya, comptées pour les deux)
- [ ] **J1** : cahier des charges, format JSON, topics MQTT (`CONTRAT_INTERFACE.md`), création des dépôts
- [ ] **J8** : montage final dans le boîtier, installation dehors, début de la collecte de données
- [ ] **J10** : intégration du dashboard, résultats, rapport final, répétition de la soutenance

## Planning
| Jour | Kaoutar |
|---|---|
| J1 | **Ensemble** : cahier des charges, JSON, MQTT, dépôts Git |
| J2 | Prototype sur breadboard + lecture des capteurs (A3) |
| J3 | Mesure des composants + vérification du design 3D dans Tinkercad (A1) |
| J4 | Firmware : MQTT et JSON local (A4) |
| J5 | Pièce test validée → lancement des impressions (A1, A2) |
| J6 | Impression, ajustements + téléchargement de l'historique Open-Meteo (A2, A5) |
| J7 | Veille profonde + alerte pluie (A4) |
| J8 | **Ensemble** : montage final, installation dehors, collecte |
| J9 | Modèle de prévision + page Streamlit (A6, A7) |
| J10 | **Ensemble** : intégration, rapport, répétition |
