# ==================================================
# PARAMETRES COMMUNS DES SCRIPTS DE PREVISION (Raspberry Pi 5)
# Les valeurs viennent du fichier .env (jamais publie) ou des variables
# d'environnement. Ordre de recherche du fichier .env :
#   1. variable METEO_ENV
#   2. ~/meteo/station-meteo-aya/serveur/.env (fichier du serveur d'Aya)
#   3. .env a cote de ce script
# ==================================================

import os
from pathlib import Path


def lire_env(chemin):
    """Lit un fichier .env (lignes CLE=valeur) et renvoie un dictionnaire."""
    valeurs = {}
    if not chemin or not Path(chemin).is_file():
        return valeurs
    for ligne in Path(chemin).read_text(encoding="utf-8").splitlines():
        ligne = ligne.strip()
        if not ligne or ligne.startswith("#") or "=" not in ligne:
            continue
        cle, valeur = ligne.split("=", 1)
        valeurs[cle.strip()] = valeur.strip().strip('"').strip("'")
    return valeurs


_DOSSIER_SCRIPT = Path(__file__).resolve().parent
_FICHIERS = [os.environ.get("METEO_ENV"),
             Path.home() / "meteo" / "station-meteo-aya" / "serveur" / ".env",
             _DOSSIER_SCRIPT / ".env"]
_ENV = {}
for _f in _FICHIERS:
    if _f and Path(_f).is_file():
        _ENV = lire_env(_f)
        break


def valeur(cle, defaut=""):
    """Variable d'environnement, sinon valeur du .env, sinon valeur par defaut."""
    return os.environ.get(cle, _ENV.get(cle, defaut))


# Dossiers (identiques a ceux du serveur d'Aya)
DOSSIER = Path(valeur("METEO_DIR", str(Path.home() / "meteo")))
DOSSIER_DONNEES = DOSSIER / "donnees"
DOSSIER_MODELES = DOSSIER / "modeles"
CSV_MESURES = Path(valeur("CSV_MESURES", str(DOSSIER_DONNEES / "mesures.csv")))
CSV_HISTORIQUE = DOSSIER_DONNEES / "historique_open_meteo.csv"
CSV_PREVISIONS = DOSSIER_DONNEES / "previsions.csv"
MODELE_PREVISION = DOSSIER_MODELES / "modele_prevision.pkl"
METRIQUES_PREVISION = DOSSIER_MODELES / "metriques_prevision.json"

# MQTT (broker Mosquitto du Raspberry Pi 5)
MQTT_HOST = valeur("MQTT_HOST", "localhost")
MQTT_PORT = int(valeur("MQTT_PORT", "1883"))
MQTT_USER = valeur("MQTT_USER", "")
MQTT_PASSWORD = valeur("MQTT_PASSWORD", "")
PREFIXE = valeur("MQTT_PREFIXE", "ismagi/ci3ia/kaoutar-aya/station")
TOPIC_MESURES = PREFIXE + "/mesures"
TOPIC_PREVISION = PREFIXE + "/prevision/temp_press"

# Position du site (pour l'historique Open-Meteo)
SITE_LAT = float(valeur("SITE_LAT", "34.0209"))
SITE_LON = float(valeur("SITE_LON", "-6.8416"))

# Fenetres du modele
N_ENTREE = 24            # heures d'historique en entree
HORIZONS = (1, 2, 3)     # heures de prevision


def creer_dossiers():
    DOSSIER_DONNEES.mkdir(parents=True, exist_ok=True)
    DOSSIER_MODELES.mkdir(parents=True, exist_ok=True)
