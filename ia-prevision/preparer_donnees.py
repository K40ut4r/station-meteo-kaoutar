# ==================================================
# A5 : PREPARATION DES DONNEES POUR LA PREVISION
#  - reechantillonnage a 1 h, interpolation des petits trous (<= 3 h)
#  - fenetres : 24 h en entree -> ecart a +1, +2 et +3 h en sortie
#  - decoupage chronologique train / validation / test (sans melange)
#
# Le modele predit l'ECART par rapport a la valeur actuelle
# (T(t+h) - T(t)). Ainsi, un modele appris sur l'historique Open-Meteo
# reste utilisable sur les mesures locales, meme si le capteur a un biais.
# ==================================================

import numpy as np
import pandas as pd

import parametres as P

VARIABLES = ["Temperature", "Pression"]


def charger_historique(chemin=P.CSV_HISTORIQUE):
    """Historique Open-Meteo (telecharger_historique.py) indexe par l'heure UTC."""
    df = pd.read_csv(chemin)
    df["Date_Heure"] = pd.to_datetime(df["Date_Heure"], utc=True)
    return df.set_index("Date_Heure").sort_index()


def charger_mesures_horaires(chemin=P.CSV_MESURES):
    """Mesures locales (mesures.csv ecrit par collecte_edge.py) moyennees par heure."""
    df = pd.read_csv(chemin)
    df["Date_Heure"] = pd.to_datetime(df["Date_Heure"], utc=True)
    df = df.set_index("Date_Heure").sort_index()
    df = df[VARIABLES].apply(pd.to_numeric, errors="coerce")
    return df.resample("1h").mean()


def completer(df, max_trou=3):
    """Grille horaire reguliere ; les trous de max_trou heures au plus sont interpoles."""
    df = df[VARIABLES].asfreq("1h")
    return df.interpolate(method="time", limit=max_trou, limit_area="inside")


def caracteristiques(df, n_entree=P.N_ENTREE):
    """Variables d'entree pour chaque heure t (une ligne par heure)."""
    X = pd.DataFrame(index=df.index)
    for var, court in (("Temperature", "T"), ("Pression", "P")):
        X[f"{court}_0"] = df[var]
        for k in range(1, n_entree):
            # Ecart entre la valeur actuelle et la valeur d'il y a k heures
            X[f"{court}_d{k}"] = df[var] - df[var].shift(k)
    heure = df.index.hour + df.index.minute / 60
    jour = df.index.day_of_year
    X["heure_sin"] = np.sin(2 * np.pi * heure / 24)
    X["heure_cos"] = np.cos(2 * np.pi * heure / 24)
    X["jour_sin"] = np.sin(2 * np.pi * jour / 365.25)
    X["jour_cos"] = np.cos(2 * np.pi * jour / 365.25)
    return X


def cibles(df, horizons=P.HORIZONS):
    """Ecarts a predire : valeur a t+h moins valeur a t."""
    Y = pd.DataFrame(index=df.index)
    for var, court in (("Temperature", "T"), ("Pression", "P")):
        for h in horizons:
            Y[f"{court}_h{h}"] = df[var].shift(-h) - df[var]
    return Y


def construire_fenetres(df, n_entree=P.N_ENTREE, horizons=P.HORIZONS):
    """Renvoie X et Y sans lignes incompletes."""
    df = completer(df)
    X = caracteristiques(df, n_entree)
    Y = cibles(df, horizons)
    valide = X.notna().all(axis=1) & Y.notna().all(axis=1)
    return X[valide], Y[valide]


def decouper_chrono(X, Y, part_train=0.70, part_val=0.15):
    """Decoupage chronologique : le passe pour apprendre, le futur pour evaluer."""
    n = len(X)
    i1, i2 = int(n * part_train), int(n * (part_train + part_val))
    return (X.iloc[:i1], Y.iloc[:i1]), (X.iloc[i1:i2], Y.iloc[i1:i2]), (X.iloc[i2:], Y.iloc[i2:])


if __name__ == "__main__":
    historique = charger_historique()
    X, Y = construire_fenetres(historique)
    (Xa, Ya), (Xv, Yv), (Xt, Yt) = decouper_chrono(X, Y)
    print(f"{len(historique)} heures -> {len(X)} fenetres, {X.shape[1]} variables d'entree")
    print(f"train {len(Xa)} | validation {len(Xv)} | test {len(Xt)}")
    print(f"periode de test : {Xt.index[0]} -> {Xt.index[-1]}")
