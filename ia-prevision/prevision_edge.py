# ==================================================
# A6 : INFERENCE EDGE AI SUR LE RASPBERRY PI 5
# A chaque nouvelle mesure recue sur <P>/mesures :
#   1. lecture de l'historique local (mesures.csv, ecrit par collecte_edge.py)
#   2. moyennes horaires sur les 24 dernieres heures
#   3. prevision de la temperature et de la pression a +1, +2, +3 h
#   4. publication sur <P>/prevision/temp_press (retain) et ajout dans previsions.csv
# Sans modele ou sans 24 h de mesures, le script publie la persistance.
#
# Utilisation :
#   python3 prevision_edge.py              # service permanent (MQTT)
#   python3 prevision_edge.py --une-fois   # une prevision a partir du CSV, sans MQTT
# ==================================================

import argparse
import csv
import json
import pickle
import time
from datetime import datetime, timezone

import pandas as pd

import parametres as P
import preparer_donnees as D

INTERVALLE_MIN_S = 240        # au plus une prevision toutes les 4 min
derniere_prevision = 0.0


def charger_modele():
    if not P.MODELE_PREVISION.exists():
        print("Aucun modele : lancer entrainer_prevision.py (persistance en attendant)")
        return None
    with open(P.MODELE_PREVISION, "rb") as f:
        paquet = pickle.load(f)
    print(f"Modele charge : {paquet['nom']} {paquet['version']} ({paquet['date_entrainement']})")
    return paquet


def predire(paquet, temp_actuelle=None, press_actuelle=None):
    """Renvoie (dictionnaire de prevision, nom du modele utilise)."""
    horizons = list(P.HORIZONS) if paquet is None else paquet["horizons"]
    ecarts = {f"{c}_h{h}": 0.0 for c in ("T", "P") for h in horizons}
    nom = "persistance"

    horaire = None
    if P.CSV_MESURES.exists():
        horaire = D.charger_mesures_horaires()
        horaire = horaire[horaire.index >= horaire.index.max() - pd.Timedelta(hours=48)]

    if horaire is not None and len(horaire) > 0:
        derniere = horaire.ffill().iloc[-1]
        if temp_actuelle is None:
            temp_actuelle = derniere["Temperature"]
        if press_actuelle is None:
            press_actuelle = derniere["Pression"]

    if paquet is not None and horaire is not None:
        X = D.caracteristiques(D.completer(horaire), paquet["n_entree"])
        ligne = X.iloc[[-1]][paquet["colonnes"]]
        if ligne.notna().all(axis=1).iloc[0]:
            Y = paquet["modele"].predict(paquet["normaliseur"].transform(ligne))[0]
            ecarts = dict(zip(paquet["cibles"], Y))
            nom = f"{paquet['nom']}_{paquet['version']}"
        else:
            print("Moins de 24 h de mesures completes : persistance")

    def arrondir(base, court):
        if base is None or pd.isna(base):
            return {f"h{h}": None for h in horizons}
        return {f"h{h}": round(float(base + ecarts[f"{court}_h{h}"]), 1) for h in horizons}

    prevision = {
        "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "temp_c": arrondir(temp_actuelle, "T"),
        "press_hpa": arrondir(press_actuelle, "P"),
        "modele": {"prevision": nom},
    }
    return prevision, temp_actuelle, press_actuelle


def enregistrer(prevision, temp_actuelle, press_actuelle):
    """Historique des previsions pour la page Streamlit (comparaison prevision / reel)."""
    nouveau = not P.CSV_PREVISIONS.exists()
    with open(P.CSV_PREVISIONS, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if nouveau:
            writer.writerow(["Date_Heure", "Temperature", "Pression",
                             "Temp_h1", "Temp_h2", "Temp_h3",
                             "Press_h1", "Press_h2", "Press_h3", "Modele"])
        t, p = prevision["temp_c"], prevision["press_hpa"]
        writer.writerow([prevision["ts"], temp_actuelle, press_actuelle,
                         t["h1"], t["h2"], t["h3"], p["h1"], p["h2"], p["h3"],
                         prevision["modele"]["prevision"]])


# --------------------------------------------------
# MQTT (meme structure que les scripts du cours)
# --------------------------------------------------

def creer_client():
    import paho.mqtt.client as mqtt
    try:   # paho-mqtt 2.x (pip)
        client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION1,
                             client_id="rpi-prevision")
    except AttributeError:   # paho-mqtt 1.6 (paquet apt de Raspberry Pi OS Bookworm)
        client = mqtt.Client(client_id="rpi-prevision")
    if P.MQTT_USER:
        client.username_pw_set(P.MQTT_USER, P.MQTT_PASSWORD)
    return client


def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("Connexion MQTT reussie")
        client.subscribe(P.TOPIC_MESURES, qos=1)
        print("Abonnement au topic :", P.TOPIC_MESURES)
    else:
        print("Erreur de connexion MQTT :", rc)


def on_message(client, userdata, message):
    global derniere_prevision
    if message.retain or time.time() - derniere_prevision < INTERVALLE_MIN_S:
        return
    try:
        mesure = json.loads(message.payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return
    derniere_prevision = time.time()
    time.sleep(2)   # laisse collecte_edge.py ecrire la ligne dans mesures.csv
    prevision, t, p = predire(userdata["modele"], mesure.get("temp_c"), mesure.get("press_hpa"))
    client.publish(P.TOPIC_PREVISION, json.dumps(prevision), qos=0, retain=True)
    enregistrer(prevision, t, p)
    print("Prevision publiee :", json.dumps(prevision))


def main():
    analyse = argparse.ArgumentParser(description="Prevision Edge AI")
    analyse.add_argument("--une-fois", action="store_true", help="une prevision, sans MQTT")
    arguments = analyse.parse_args()
    P.creer_dossiers()
    paquet = charger_modele()

    if arguments.une_fois:
        prevision, _, _ = predire(paquet)
        print(json.dumps(prevision, indent=2))
        return

    client = creer_client()
    client.user_data_set({"modele": paquet})
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(P.MQTT_HOST, P.MQTT_PORT, 60)
    try:
        client.loop_forever()
    except KeyboardInterrupt:
        print("Arret de la prevision")
        client.disconnect()


if __name__ == "__main__":
    main()
