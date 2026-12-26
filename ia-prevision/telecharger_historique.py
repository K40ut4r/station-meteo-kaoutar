# ==================================================
# A5 : TELECHARGEMENT DE L'HISTORIQUE OPEN-METEO (lecture seule)
# Historique horaire (>= 2 ans) pour la position du site : temperature,
# humidite, pression au niveau de la mer, precipitations, nuages, vent.
# Une seule requete ; le fichier est reutilise (cache) s'il a moins de 24 h.
#
# Utilisation (sur le Raspberry Pi 5) :
#   python3 telecharger_historique.py            # 2 ans
#   python3 telecharger_historique.py --annees 3
# ==================================================

import argparse
import csv
import time
from datetime import date, timedelta

import requests

import parametres as P

URL_ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"
VARIABLES = {
    "temperature_2m": "Temperature",
    "relative_humidity_2m": "Humidite",
    "pressure_msl": "Pression",
    "precipitation": "Precipitation",
    "cloud_cover": "Nuages",
    "wind_speed_10m": "Vent",
}


def telecharger(annees=2, forcer=False):
    P.creer_dossiers()
    fichier = P.CSV_HISTORIQUE

    # Cache : pas de nouvelle requete si le fichier est recent
    if not forcer and fichier.exists() and time.time() - fichier.stat().st_mtime < 24 * 3600:
        print("Historique deja present (moins de 24 h) :", fichier)
        return fichier

    fin = date.today() - timedelta(days=2)        # l'archive a environ 2 jours de retard
    debut = fin - timedelta(days=365 * annees)
    parametres_requete = {
        "latitude": P.SITE_LAT,
        "longitude": P.SITE_LON,
        "start_date": debut.isoformat(),
        "end_date": fin.isoformat(),
        "hourly": ",".join(VARIABLES),
        "timezone": "UTC",
    }
    print(f"Requete Open-Meteo : {debut} -> {fin} ({P.SITE_LAT}, {P.SITE_LON})")

    # Nouvelle tentative avec delai croissant en cas d'erreur reseau ou de quota
    for essai in range(4):
        try:
            reponse = requests.get(URL_ARCHIVE, params=parametres_requete, timeout=60)
            if reponse.status_code == 200:
                break
            print("Reponse HTTP", reponse.status_code, ":", reponse.text[:200])
        except requests.RequestException as erreur:
            print("Erreur reseau :", erreur)
        time.sleep(10 * 2 ** essai)
    else:
        raise SystemExit("Echec du telechargement de l'historique")

    horaire = reponse.json()["hourly"]
    with open(fichier, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Date_Heure"] + list(VARIABLES.values()))
        for i, heure in enumerate(horaire["time"]):
            writer.writerow([heure + ":00Z"] + [horaire[v][i] for v in VARIABLES])
    print(f"{len(horaire['time'])} heures enregistrees dans {fichier}")
    return fichier


if __name__ == "__main__":
    analyse = argparse.ArgumentParser(description=__doc__)
    analyse.add_argument("--annees", type=int, default=2)
    analyse.add_argument("--forcer", action="store_true", help="ignorer le cache")
    arguments = analyse.parse_args()
    telecharger(arguments.annees, arguments.forcer)
