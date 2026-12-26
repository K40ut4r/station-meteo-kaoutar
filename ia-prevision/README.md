# ia-prevision (Python, Raspberry Pi 5)

Prévision de la température et de la pression à **+1, +2 et +3 h** (tâches A5 et A6). L'entraînement et l'inférence se font sur le Raspberry Pi 5 (Edge AI).

| Script | Rôle |
|---|---|
| `parametres.py` | chemins (`~/meteo/donnees`, `~/meteo/modeles`), MQTT, position du site ; lit `~/meteo/station-meteo-aya/serveur/.env` |
| `telecharger_historique.py` | archive horaire Open-Meteo sur 2 ans, en lecture seule, 1 requête, cache de 24 h |
| `preparer_donnees.py` | grille horaire, fenêtres de 24 h → écarts à +1/+2/+3 h, découpage chronologique |
| `entrainer_prevision.py` | persistance, tendance, Ridge, gradient boosting → `modele_prevision.pkl` + `metriques_prevision.json` + figure |
| `prevision_edge.py` | service : à chaque mesure MQTT, publie `<P>/prevision/temp_press` et écrit `previsions.csv` |
| `meteo-prevision.service` | service systemd (installé par `installer_services.sh` du dépôt d'Aya) |

## Utilisation sur le Pi

```bash
cd ~/meteo/station-meteo-kaoutar/ia-prevision
python3 telecharger_historique.py
python3 entrainer_prevision.py          # environ 5 s sur PC ; à mesurer sur le Pi 5
python3 prevision_edge.py --une-fois    # test sans MQTT
python3 entrainer_prevision.py --local  # après quelques jours de collecte
```

Résultats sur le jeu de test (Rabat, du 06/09/2026 au 24/12/2026) : MAE de la température **0,32 / 0,53 / 0,69 °C** à +1/+2/+3 h, contre 0,69 / 1,30 / 1,88 °C pour la persistance. Le détail est dans `rapport/rapport_kaoutar.md`.

Bibliothèques : celles installées par `apt` sur le Pi (pandas 1.5, scikit-learn 1.2, paho-mqtt 1.6), aussi compatibles avec les versions récentes.
