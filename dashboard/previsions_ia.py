# ==================================================
# A7 : PAGE STREAMLIT « PREVISIONS IA » (Raspberry Pi 5)
#  - courbes prevision / reel a +1, +2 et +3 h
#  - metriques MAE / RMSE de l'entrainement et comparaison avec la persistance
#  - erreur reelle mesuree en direct sur la station
#
# Seule : streamlit run previsions_ia.py
# Dans l'application commune d'Aya : copier ce fichier dans
# station-meteo-aya/dashboard/pages/ (il est ajoute automatiquement au menu).
# ==================================================

import json
import os
from pathlib import Path

import pandas as pd
import streamlit as st

DOSSIER = Path(os.environ.get("METEO_DIR", Path.home() / "meteo"))
CSV_MESURES = Path(os.environ.get("CSV_MESURES", DOSSIER / "donnees" / "mesures.csv"))
CSV_PREVISIONS = DOSSIER / "donnees" / "previsions.csv"
METRIQUES = DOSSIER / "modeles" / "metriques_prevision.json"
FIGURE = DOSSIER / "modeles" / "prevision_test.png"

GRANDEURS = {
    "Temperature (degC)": ("Temperature", "Temp", "T"),
    "Pression (hPa)": ("Pression", "Press", "P"),
}


@st.cache_data(ttl=60)
def lire_csv(chemin):
    if not Path(chemin).exists():
        return None
    df = pd.read_csv(chemin)
    df["Date_Heure"] = pd.to_datetime(df["Date_Heure"], utc=True)
    return df.set_index("Date_Heure").sort_index()


def comparer(previsions, mesures, colonne_reelle, prefixe, h):
    """Aligne la prevision faite a t pour t+h avec la mesure reelle la plus proche de t+h."""
    prevue = previsions[[f"{prefixe}_h{h}"]].dropna().copy()
    prevue.index = prevue.index + pd.Timedelta(hours=h)
    reel = mesures[[colonne_reelle]].dropna()
    if prevue.empty or reel.empty:
        return pd.DataFrame()
    alignee = pd.merge_asof(prevue.sort_index(), reel.sort_index(), left_index=True,
                            right_index=True, direction="nearest",
                            tolerance=pd.Timedelta(minutes=10))
    alignee = alignee.dropna()
    alignee.columns = ["prevision", "reel"]
    return alignee


st.title("Prévisions IA")
st.caption("Modèle entraîné et exécuté sur le Raspberry Pi 5 (Edge AI). "
           "Température et pression à +1, +2 et +3 h.")

mesures = lire_csv(CSV_MESURES)
previsions = lire_csv(CSV_PREVISIONS)

# --------------------------------------------------
# 1. Derniere prevision
# --------------------------------------------------
if previsions is not None and len(previsions) > 0:
    derniere = previsions.iloc[-1]
    st.subheader(f"Dernière prévision ({derniere.name:%d/%m %H:%M} UTC, modèle {derniere['Modele']})")
    colonnes = st.columns(3)
    for i, h in enumerate((1, 2, 3)):
        t, p = derniere[f"Temp_h{h}"], derniere[f"Press_h{h}"]
        colonnes[i].metric(f"+{h} h", f"{t:.1f} °C" if pd.notna(t) else "—",
                           f"{t - derniere['Temperature']:+.1f} °C"
                           if pd.notna(t) and pd.notna(derniere["Temperature"]) else None)
        colonnes[i].metric(f"Pression +{h} h", f"{p:.1f} hPa" if pd.notna(p) else "—",
                           f"{p - derniere['Pression']:+.1f} hPa"
                           if pd.notna(p) and pd.notna(derniere["Pression"]) else None)
else:
    st.info("Aucune prévision pour l'instant : lancer `prevision_edge.py` sur le Raspberry Pi.")

# --------------------------------------------------
# 2. Prevision vs reel
# --------------------------------------------------
st.subheader("Prévision comparée à la mesure réelle")
choix = st.radio("Grandeur", list(GRANDEURS), horizontal=True)
horizon = st.select_slider("Horizon", options=[1, 2, 3], value=1, format_func=lambda h: f"+{h} h")
colonne_reelle, prefixe, court = GRANDEURS[choix]

if previsions is not None and mesures is not None:
    alignee = comparer(previsions, mesures, colonne_reelle, prefixe, horizon)
    if len(alignee) > 0:
        st.line_chart(alignee, height=320)
        erreur = alignee["prevision"] - alignee["reel"]
        c1, c2, c3 = st.columns(3)
        c1.metric("MAE en direct", f"{erreur.abs().mean():.2f}")
        c2.metric("RMSE en direct", f"{(erreur ** 2).mean() ** 0.5:.2f}")
        c3.metric("Prévisions vérifiées", len(alignee))
    else:
        st.info(f"Pas encore de prévision à +{horizon} h vérifiable par une mesure.")
else:
    st.info("Il faut mesures.csv (collecte) et previsions.csv (prévision).")

# --------------------------------------------------
# 3. Metriques de l'entrainement
# --------------------------------------------------
st.subheader("Évaluation du modèle (jeu de test, historique Open-Meteo)")
if METRIQUES.exists():
    rapport = json.loads(METRIQUES.read_text(encoding="utf-8"))
    st.write(f"Modèle **{rapport['modele']}** ({rapport['version']}), entraîné le "
             f"{rapport['date_entrainement']} sur {rapport['taille']['train']} fenêtres horaires.")
    lignes = []
    for nom_modele, cibles in rapport["test"].items():
        for cible, m in cibles.items():
            if cible.startswith(court + "_"):
                lignes.append({"modèle": nom_modele, "horizon": "+" + cible.split("_h")[1] + " h",
                               "MAE": m["MAE"], "RMSE": m["RMSE"]})
    tableau = pd.DataFrame(lignes).pivot(index="horizon", columns="modèle", values=["MAE", "RMSE"])
    st.dataframe(tableau, use_container_width=True)
    gain = {k: v for k, v in rapport["gain_vs_persistance_pct"].items() if k.startswith(court + "_")}
    st.write("Gain de MAE par rapport à la persistance : " +
             ", ".join(f"+{k.split('_h')[1]} h : **{v:+.1f} %**" for k, v in gain.items()))
    if "local" in rapport:
        st.write("Évaluation sur les mesures de la station :")
        st.json(rapport["local"], expanded=False)
    if FIGURE.exists():
        st.image(str(FIGURE), caption="7 derniers jours du jeu de test")
else:
    st.info("Pas encore de métriques : lancer `entrainer_prevision.py`.")
