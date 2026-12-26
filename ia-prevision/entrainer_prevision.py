# ==================================================
# A6 : ENTRAINEMENT DU MODELE DE PREVISION (sur le Raspberry Pi 5)
# Temperature et pression a +1, +2 et +3 h.
#
#  1. Modeles de reference : persistance et tendance lineaire (3 h)
#  2. Modeles scikit-learn : Ridge et gradient boosting
#  3. Choix du meilleur sur la validation, evaluation MAE/RMSE sur le test
#  4. Sauvegarde : modele_prevision.pkl (modele + normaliseur) et metriques
#
# Utilisation :
#   python3 telecharger_historique.py
#   python3 entrainer_prevision.py            # historique Open-Meteo
#   python3 entrainer_prevision.py --local    # + evaluation sur mesures.csv
# ==================================================

import argparse
import json
import pickle
import time
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.multioutput import MultiOutputRegressor
from sklearn.preprocessing import StandardScaler

import parametres as P
import preparer_donnees as D

VERSION = "v1"


# --------------------------------------------------
# Modeles de reference (predisent un ecart a la valeur actuelle)
# --------------------------------------------------

def predire_persistance(X, colonnes_y):
    """La valeur ne change pas : ecart nul."""
    return np.zeros((len(X), len(colonnes_y)))


def predire_tendance(X, colonnes_y):
    """Prolonge la pente des 3 dernieres heures."""
    sortie = np.zeros((len(X), len(colonnes_y)))
    for j, nom in enumerate(colonnes_y):
        court, h = nom.split("_h")
        pente = X[f"{court}_d3"].to_numpy() / 3.0
        sortie[:, j] = pente * int(h)
    return sortie


# --------------------------------------------------
# Metriques
# --------------------------------------------------

def metriques(Y_vrai, Y_predit):
    """MAE et RMSE pour chaque cible (T_h1 ... P_h3)."""
    resultat = {}
    erreur = Y_vrai.to_numpy() - Y_predit
    for j, nom in enumerate(Y_vrai.columns):
        resultat[nom] = {
            "MAE": round(float(np.mean(np.abs(erreur[:, j]))), 3),
            "RMSE": round(float(np.sqrt(np.mean(erreur[:, j] ** 2))), 3),
        }
    return resultat


def score_moyen(m):
    """Moyenne des MAE (degC et hPa ont des ordres de grandeur proches)."""
    return float(np.mean([v["MAE"] for v in m.values()]))


def afficher(titre, resultats):
    print(f"\n===== {titre} =====")
    cibles = list(next(iter(resultats.values())).keys())
    print(f"{'modele':<14}" + "".join(f"{c:>9}" for c in cibles) + "   (MAE)")
    for nom, m in resultats.items():
        print(f"{nom:<14}" + "".join(f"{m[c]['MAE']:>9.3f}" for c in cibles))


# --------------------------------------------------
# Entrainement
# --------------------------------------------------

def entrainer(evaluer_local=False):
    P.creer_dossiers()
    historique = D.charger_historique()
    X, Y = D.construire_fenetres(historique)
    (Xa, Ya), (Xv, Yv), (Xt, Yt) = D.decouper_chrono(X, Y)
    print(f"Fenetres : train {len(Xa)}, validation {len(Xv)}, test {len(Xt)}, "
          f"{X.shape[1]} variables d'entree")

    # Normalisation (apprise sur le train uniquement)
    normaliseur = StandardScaler().fit(Xa)
    Xa_n, Xv_n, Xt_n = (normaliseur.transform(x) for x in (Xa, Xv, Xt))

    candidats = {
        "ridge": Ridge(alpha=1.0),
        "gradient_boost": MultiOutputRegressor(
            HistGradientBoostingRegressor(max_iter=200, learning_rate=0.08,
                                          max_leaf_nodes=31, random_state=42)),
    }

    validation = {
        "persistance": metriques(Yv, predire_persistance(Xv, Yv.columns)),
        "tendance_3h": metriques(Yv, predire_tendance(Xv, Yv.columns)),
    }
    durees = {}
    for nom, modele in candidats.items():
        debut = time.time()
        modele.fit(Xa_n, Ya.to_numpy())
        durees[nom] = round(time.time() - debut, 1)
        validation[nom] = metriques(Yv, modele.predict(Xv_n))
        print(f"{nom} entraine en {durees[nom]} s")
    afficher("VALIDATION", validation)

    meilleur = min(candidats, key=lambda n: score_moyen(validation[n]))
    modele = candidats[meilleur]
    print(f"\nModele retenu : {meilleur}")

    test = {
        "persistance": metriques(Yt, predire_persistance(Xt, Yt.columns)),
        "tendance_3h": metriques(Yt, predire_tendance(Xt, Yt.columns)),
        meilleur: metriques(Yt, modele.predict(Xt_n)),
    }
    afficher("TEST (historique Open-Meteo)", test)
    gain = {c: round(100 * (1 - test[meilleur][c]["MAE"] / test["persistance"][c]["MAE"]), 1)
            for c in Yt.columns if test["persistance"][c]["MAE"] > 0}
    print("Gain de MAE par rapport a la persistance (%) :", gain)

    rapport = {
        "version": VERSION,
        "modele": meilleur,
        "date_entrainement": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "periode_historique": [str(historique.index[0]), str(historique.index[-1])],
        "taille": {"train": len(Xa), "validation": len(Xv), "test": len(Xt)},
        "duree_entrainement_s": durees,
        "validation": validation,
        "test": test,
        "gain_vs_persistance_pct": gain,
    }

    # Evaluation sur les mesures reelles de la station (si assez de donnees)
    if evaluer_local and P.CSV_MESURES.exists():
        locales = D.charger_mesures_horaires()
        Xl, Yl = D.construire_fenetres(locales)
        if len(Xl) >= 24:
            local = {
                "persistance": metriques(Yl, predire_persistance(Xl, Yl.columns)),
                meilleur: metriques(Yl, modele.predict(normaliseur.transform(Xl))),
            }
            afficher(f"MESURES LOCALES ({len(Xl)} fenetres)", local)
            rapport["local"] = local
        else:
            print(f"Mesures locales insuffisantes ({len(Xl)} fenetres, 24 au minimum)")

    # Sauvegarde du modele et de son normaliseur (pickle, comme dans le cours)
    paquet = {
        "version": VERSION,
        "nom": meilleur,
        "modele": modele,
        "normaliseur": normaliseur,
        "colonnes": list(X.columns),
        "cibles": list(Y.columns),
        "n_entree": P.N_ENTREE,
        "horizons": list(P.HORIZONS),
        "date_entrainement": rapport["date_entrainement"],
    }
    with open(P.MODELE_PREVISION, "wb") as f:
        pickle.dump(paquet, f)
    P.METRIQUES_PREVISION.write_text(json.dumps(rapport, indent=2, ensure_ascii=False),
                                     encoding="utf-8")
    print(f"\nModele sauvegarde : {P.MODELE_PREVISION}")
    print(f"Metriques : {P.METRIQUES_PREVISION}")

    tracer_test(Xt, Yt, modele.predict(Xt_n), meilleur)
    return paquet


def tracer_test(Xt, Yt, Y_predit, nom):
    """Figure pour le rapport : 7 derniers jours du test, temperature a +1 h et +3 h."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return
    n = min(24 * 7, len(Xt))
    t0 = Xt["T_0"].to_numpy()[-n:]
    index = Xt.index[-n:]
    figure, axes = plt.subplots(2, 1, figsize=(10, 6), sharex=True)
    for axe, h in zip(axes, (1, 3)):
        j = list(Yt.columns).index(f"T_h{h}")
        axe.plot(index + pd.Timedelta(hours=h), t0 + Yt.to_numpy()[-n:, j], label="reel")
        axe.plot(index + pd.Timedelta(hours=h), t0 + Y_predit[-n:, j], label=f"{nom}")
        axe.plot(index + pd.Timedelta(hours=h), t0, label="persistance", alpha=0.5)
        axe.set_ylabel(f"T a +{h} h (degC)")
        axe.legend(loc="upper right")
    axes[0].set_title("Prevision de la temperature (jeu de test)")
    figure.tight_layout()
    chemin = P.DOSSIER_MODELES / "prevision_test.png"
    figure.savefig(chemin, dpi=110)
    print(f"Figure : {chemin}")


if __name__ == "__main__":
    analyse = argparse.ArgumentParser(description="Entrainement du modele de prevision")
    analyse.add_argument("--local", action="store_true",
                         help="evaluer aussi le modele sur mesures.csv")
    entrainer(analyse.parse_args().local)
