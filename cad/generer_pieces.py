"""
Station meteo locale - generateur parametrique des pieces imprimables (STL, mm).
Concept retenu : abri anti-rayonnement multi-plaques (6 lamelles) sur bras deporte,
electronique dans un boitier separe sous le bras (architecture B, "modulaire separee").

Usage :  pip install manifold3d numpy   puis   python generer_pieces.py
Sortie : ../impression-3d/*.stl  (orientes pour l'impression, a poser tels quels dans Tinkercad)
Toutes les cotes sont en millimetres et regroupees dans la section PARAMETRES.
"""
import json
import math
import os
import struct

import numpy as np
import manifold3d as mf

M = mf.Manifold
CS = mf.CrossSection
ICI = os.path.dirname(os.path.abspath(__file__))
SORTIE = os.path.normpath(os.path.join(ICI, "..", "impression-3d"))

# ----------------------------------------------------------------------------
# PARAMETRES (mm)
# ----------------------------------------------------------------------------
P = dict(
    # --- Abri anti-rayonnement (lamelles) ---
    R_EXT=60.0,        # rayon exterieur des lamelles (D 120)
    R_INT=32.0,        # rayon de l'ouverture centrale (D 64) = chambre des capteurs
    EP_BORD=2.0,       # epaisseur de la lamelle au bord exterieur
    EP_CENTRE=8.0,     # epaisseur au bord interieur (pente du dessus ~12 deg)
    PAS=16.0,          # pas vertical entre lamelles (ecart 14 mm au bord, 8 mm au centre)
    N_LAMELLES=6,
    R_TIGE=46.0,       # rayon de positionnement des 3 tiges filetees M4
    D_TIGE=4.4,        # trou de passage M4
    D_ENTRETOISE=10.0, # entretoises integrees
    # --- Chapeau ---
    R_CHAPEAU=65.0, EP_CHAPEAU_BORD=3.0, PENTE_CHAPEAU=10.0,  # deg
    D_LDR=5.2,         # trou photoresistance 5 mm
    # --- Base de l'abri ---
    EP_BASE=5.0, L_PATTE=65.0, LARG_PATTE=30.0,
    # --- Bras (profil en T) ---
    L_BRAS=200.0, LARG_SEMELLE=30.0, EP_SEMELLE=5.0, EP_AME=6.0, H_AME=20.0,
    D_M5=5.3,
    # --- Support de mat (selle en V) ---
    MAT_L=76.0, MAT_P=40.0, MAT_H=180.0, V_PROF=22.0,
    TUNNEL_H=14.0, TUNNEL_P=5.0,
    Y_VIS=29.0,        # entraxe vis M5 = 58 mm
    ECROU_M5=4.85,     # rayon circonscrit logement d'ecrou M5 (8 sur plats + jeu)
    # --- Boitier electronique ---
    BOITE_INT_L=100.0, BOITE_INT_H=120.0, BOITE_INT_P=40.0,
    PAROI=2.5, FOND=3.5,
    PCB_L=60.0, PCB_H=80.0, PCB_ENTRAXE_L=53.0, PCB_ENTRAXE_H=73.0, H_ENTRETOISE_PCB=10.0,
    D_PRESSE_ETOUPE=12.5,  # PG7
    # --- Support capteur de pluie (FC-37 / YL-83 : 54 x 40 mm) ---
    PLUIE_INCLIN=30.0, PLUIE_L=54.0, PLUIE_LARG=40.0,
)

SEG = 128  # facettes pour les grands cercles


# ----------------------------------------------------------------------------
# Primitives
# ----------------------------------------------------------------------------
def boite(x0, y0, z0, x1, y1, z1):
    return M.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def cyl_z(x, y, z0, z1, d, seg=48):
    return M.cylinder(z1 - z0, d / 2, d / 2, seg).translate((x, y, z0))


def cyl_x(y, z, x0, x1, d, seg=48):
    return M.cylinder(x1 - x0, d / 2, d / 2, seg).rotate((0, 90, 0)).translate((x0, y, z))


def cyl_y(x, z, y0, y1, d, seg=48):
    return M.cylinder(y1 - y0, d / 2, d / 2, seg).rotate((-90, 0, 0)).translate((x, y0, z))


def revolution(profil_rz, seg=SEG):
    return M.revolve(CS([profil_rz]), seg)


def union(lst):
    out = lst[0]
    for m in lst[1:]:
        out = out + m
    return out


def pos_tiges():
    return [(P["R_TIGE"] * math.cos(math.radians(a)), P["R_TIGE"] * math.sin(math.radians(a)))
            for a in (0, 120, 240)]


# ----------------------------------------------------------------------------
# Pieces (repere "en service" : Z vers le haut, X le long du bras, mat a X<0)
# ----------------------------------------------------------------------------
def lamelle():
    """Lamelle conique a dessous plat (imprimable sans support) + 3 entretoises."""
    r1, r2 = P["R_INT"], P["R_EXT"]
    corps = revolution([(r1, 0), (r2, 0), (r2, P["EP_BORD"]), (r1, P["EP_CENTRE"])])
    ent = union([cyl_z(x, y, 0, P["PAS"], P["D_ENTRETOISE"]) for x, y in pos_tiges()])
    trous = union([cyl_z(x, y, -1, P["PAS"] + 1, P["D_TIGE"], 24) for x, y in pos_tiges()])
    return corps + ent - trous


def chapeau():
    """Toit plein, dessus conique, trou central pour la LDR (fenetre de lumiere)."""
    R = P["R_CHAPEAU"]
    h_c = P["EP_CHAPEAU_BORD"] + R * math.tan(math.radians(P["PENTE_CHAPEAU"]))
    corps = revolution([(0, 0), (R, 0), (R, P["EP_CHAPEAU_BORD"]), (0, h_c)])
    c = corps
    for x, y in pos_tiges():
        c = c - cyl_z(x, y, -1, h_c + 1, P["D_TIGE"], 24)
        c = c - cyl_z(x, y, 5.5, h_c + 1, 11, 32)          # lamage pour ecrou borgne
    c = c - cyl_z(0, 0, -1, h_c + 1, P["D_LDR"], 32)         # LDR
    c = c - cyl_z(0, 0, h_c - 1.5, h_c + 1, 9, 32)            # cuvette pour silicone transparent
    return c, h_c


def base_abri():
    """Anneau de base + traverse porte-capteurs + patte de fixation sur le bras."""
    e = P["EP_BASE"]
    anneau = revolution([(P["R_INT"], 0), (P["R_EXT"], 0), (P["R_EXT"], e), (P["R_INT"], e)])
    traverse = boite(-P["R_INT"] - 2, -7, 0, P["R_INT"] + 2, 7, e)
    patte = boite(-P["R_EXT"] - 40, -P["LARG_PATTE"] / 2, 0, -35, P["LARG_PATTE"] / 2, e)
    nervures = union([boite(-P["R_EXT"] - 40, s * 11 - 2, e, -40, s * 11 + 2, e + 5) for s in (-1, 1)])
    ent = union([cyl_z(x, y, 0, P["PAS"], P["D_ENTRETOISE"]) for x, y in pos_tiges()])
    b = anneau + traverse + patte + nervures + ent
    b = b - union([cyl_z(x, y, -1, P["PAS"] + 1, P["D_TIGE"], 24) for x, y in pos_tiges()])
    b = b - union([cyl_z(x, 0, -1, e + 6, P["D_M5"], 32) for x in (-90, -70)])   # 2 x M5 vers bras
    b = b - union([cyl_z(x, 0, -1, e + 1, 2.8, 24) for x in (-10, 10)])           # 2 x M3 support capteurs
    return b


def support_capteurs():
    """Platine verticale : DHT22 sur une face, BMP280 sur l'autre, au milieu de la chambre."""
    pied = boite(-17, -7, 0, 17, 7, 4)
    plaque = boite(-17, -2, 4, 17, 2, 74)
    renfort = union([boite(-17, -7, 4, -13, 7, 12), boite(13, -7, 4, 17, 7, 12)])
    s = pied + plaque + renfort
    s = s - union([cyl_z(x, 0, -1, 13, 3.4, 24) for x in (-10, 10)])
    for z in (66, 44):                                     # trous M3 (DHT22 / BMP280)
        s = s - cyl_y(0, z, -5, 5, 3.2, 24)
    for z in (34, 56):                                     # fentes pour colliers 2.5 mm
        for x in (-13, 13):
            s = s - boite(x - 1, -5, z - 2, x + 1, 5, z + 2)
    return s


def bras():
    L, ls, es = P["L_BRAS"], P["LARG_SEMELLE"], P["EP_SEMELLE"]
    w = P["MAT_L"] / 2
    semelle = boite(0, -ls / 2, -es, L, ls / 2, 0)
    ame = boite(0, -P["EP_AME"] / 2, -es - P["H_AME"], L, P["EP_AME"] / 2, -es)
    platine = boite(0, -w, -55, 6, w, 0)
    gousset = M.batch_hull([boite(6, -3, -55, 7, 3, -25), boite(6, -3, -26, 45, 3, -25)])
    g2 = []
    for y0 in (-15, 13):   # goussets lateraux sous la semelle
        g2.append(M.batch_hull([boite(6, y0, -40, 7, y0 + 2, 0), boite(6, y0, -1, 30, y0 + 2, 0)]))
    g2 = union(g2)
    b = semelle + ame + platine + gousset + g2
    for y in (-P["Y_VIS"], P["Y_VIS"]):
        for z in (-10, -45):
            b = b - cyl_x(y, z, -1, 8, P["D_M5"], 32)
    b = b - union([cyl_z(x, 0, -30, 1, P["D_M5"], 32) for x in (52, 128, 170, 190)])
    for x in (25, 150):                                    # fentes colliers pour les cables
        for y in (-9, 9):
            b = b - boite(x - 2.5, y - 1, -es - 1, x + 2.5, y + 1, 1)
    return b


def support_mat():
    """Selle en V (mats D 25 a 60 mm), 2 tunnels pour colliers inox, 8 vis M5 avec ecrous noyes."""
    w, p, h = P["MAT_L"] / 2, P["MAT_P"], P["MAT_H"]
    s = boite(-p, -w, -165, 0, w, 15)
    apex = -p + P["V_PROF"]
    v = M.extrude(CS([[(-p - 1, -P["V_PROF"] - 1), (apex, 0), (-p - 1, P["V_PROF"] + 1)]]), h + 2)
    s = s - v.translate((0, 0, -166))
    for zc in (-30, -110):
        s = s - boite(-14, -w - 1, zc - P["TUNNEL_H"] / 2, -14 + P["TUNNEL_P"], w + 1, zc + P["TUNNEL_H"] / 2)
    for y in (-P["Y_VIS"], P["Y_VIS"]):
        for z in (-10, -45, -80, -140):
            s = s - cyl_x(y, z, -p - 1, 1, P["D_M5"], 32)
            s = s - M.cylinder(6, P["ECROU_M5"], P["ECROU_M5"], 6).rotate((0, 90, 0)).translate((-p - 1, y, z))
    return s


def boitier():
    L, H, Pr = P["BOITE_INT_L"], P["BOITE_INT_H"], P["BOITE_INT_P"]
    e, f = P["PAROI"], P["FOND"]
    ext = boite(0, -L / 2 - e, -H - 2 * e, f + Pr, L / 2 + e, 0)
    intr = boite(f, -L / 2, -H - e, f + Pr + 1, L / 2, -e)
    b = ext - intr
    # colonnes d'angle pour les vis M3 du couvercle
    yz = []
    for sy in (-1, 1):
        for zc in (-e - 4, -H - e + 4):
            y0 = sy * (L / 2 - 4)
            col = boite(f - 0.1, y0 - 4, zc - 4, f + Pr, y0 + 4, zc + 4)
            b = b + (col ^ boite(f - 0.1, -L / 2, -H - e, f + Pr, L / 2, -e))
            yz.append((y0, zc))
    for y0, zc in yz:
        b = b - cyl_x(y0, zc, f + Pr - 14, f + Pr + 1, 2.6, 24)
    # entretoises PCB (PCB 60 x 80, trous a 53 x 73)
    pcb_y, pcb_z = -11.5, -48.0 - e   # centre du PCB
    for dy in (-P["PCB_ENTRAXE_L"] / 2, P["PCB_ENTRAXE_L"] / 2):
        for dz in (-P["PCB_ENTRAXE_H"] / 2, P["PCB_ENTRAXE_H"] / 2):
            b = b + cyl_x(pcb_y + dy, pcb_z + dz, f - 0.1, f + P["H_ENTRETOISE_PCB"], 7, 32)
            b = b - cyl_x(pcb_y + dy, pcb_z + dz, f + 1, f + P["H_ENTRETOISE_PCB"] + 1, 2.6, 24)
    # 4 vis M5 vers le support de mat (boitier en z [-125,0] -> mat en z [-185,-60] : +60 decalage)
    for y in (-P["Y_VIS"], P["Y_VIS"]):
        for z in (-80 + 60, -140 + 60):
            b = b - cyl_x(y, z, -1, f + 1, P["D_M5"], 32)
    # face inferieure : 2 presse-etoupes PG7 + event anti-condensation
    zb = -H - 2 * e
    for y in (-25, 25):
        b = b - M.cylinder(e + 2, P["D_PRESSE_ETOUPE"] / 2, P["D_PRESSE_ETOUPE"] / 2, 48).translate((f + Pr / 2, y, zb - 1))
    b = b - M.cylinder(e + 2, 1.5, 1.5, 24).translate((f + 6, 0, zb - 1))
    return b


def couvercle():
    L, H, Pr = P["BOITE_INT_L"], P["BOITE_INT_H"], P["BOITE_INT_P"]
    e, f = P["PAROI"], P["FOND"]
    x0 = f + Pr
    plaque = boite(x0, -L / 2 - e, -H - 2 * e, x0 + 3, L / 2 + e, 0)
    j = 0.3
    lev_ext = boite(x0 - 6, -L / 2 + j, -H - e + j, x0 + 0.1, L / 2 - j, -e - j)
    lev_int = boite(x0 - 7, -L / 2 + j + 1.6, -H - e + j + 1.6, x0 + 0.2, L / 2 - j - 1.6, -e - j - 1.6)
    levre = lev_ext - lev_int
    for sy in (-1, 1):
        for zc in (-e - 4, -H - e + 4):
            y0 = sy * (L / 2 - 4)
            levre = levre - boite(x0 - 8, y0 - 4.6, zc - 4.6, x0 + 0.2, y0 + 4.6, zc + 4.6)
    c = plaque + levre
    for sy in (-1, 1):
        for zc in (-e - 4, -H - e + 4):
            c = c - cyl_x(sy * (L / 2 - 4), zc, x0 - 1, x0 + 4, 3.4, 24)
    c = c - cyl_x(30, -15, x0 - 1, x0 + 4, 5.2, 32)                       # LED 5 mm
    for dy, dz in [(0, 0)] + [(5 * math.cos(math.radians(a)), 5 * math.sin(math.radians(a))) for a in range(0, 360, 60)]:
        c = c - cyl_x(30 + dy, -35 + dz, x0 - 1, x0 + 4, 2.0, 16)          # grille buzzer
    return c


def support_pluie():
    """Berceau incline a 30 deg pour la plaque FC-37, fixe par 2 vis M5 sur le bras."""
    a = P["PLUIE_INCLIN"]
    base = boite(-45, -15, 0, 45, 15, 6)
    base_c = boite(-25, -30, 0, 25, 30, 6)
    plaque = boite(-25, -35, 0, 25, 35, 4)
    lift = 35 * math.sin(math.radians(a)) + 10

    def T(m):
        return m.rotate((-a, 0, 0)).translate((0, 0, lift))

    corps = M.batch_hull([T(plaque), base_c]) + base
    hl, hw = P["PLUIE_L"] / 2 + 0.6, P["PLUIE_LARG"] / 2 + 0.6
    coupes = boite(-hw, -hl, 2, hw, hl, 5)                     # logement de la plaque (2 mm)
    coupes = coupes + boite(-7, -36, 2, 7, -hl + 0.1, 5)      # sortie des broches (cote haut)
    coupes = coupes + boite(-10, hl - 0.1, 2, 10, 36, 5)      # evacuation de l'eau (cote bas)
    for x in (-17, 17):
        for y in (-30.5, 30.5):
            coupes = coupes + cyl_z(x, y, -10, 5, 2.6, 24)    # vis M3 + rondelle large de maintien
    corps = corps - T(coupes)
    corps = corps - union([cyl_z(x, 0, -1, 7, P["D_M5"], 32) for x in (-38, 38)])
    return corps


# ----------------------------------------------------------------------------
# Export STL binaire
# ----------------------------------------------------------------------------
def vers_sol(m):
    """Pose la piece sur Z=0 et la centre en X/Y (comme le plan de travail Tinkercad)."""
    (x0, y0, z0, x1, y1, z1) = m.bounding_box()
    return m.translate((-(x0 + x1) / 2, -(y0 + y1) / 2, -z0))


def ecrire_stl(m, chemin, nom):
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3]
    t = np.asarray(mesh.tri_verts)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    n = np.cross(b - a, c - a)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    with open(chemin, "wb") as fh:
        fh.write(nom.encode("ascii")[:80].ljust(80, b" "))
        fh.write(struct.pack("<I", len(t)))
        data = np.zeros(len(t), dtype=[("n", "<f4", 3), ("a", "<f4", 3), ("b", "<f4", 3), ("c", "<f4", 3), ("x", "<u2")])
        data["n"], data["a"], data["b"], data["c"] = n, a, b, c
        fh.write(data.tobytes())
    return len(t)


def main():
    os.makedirs(SORTIE, exist_ok=True)
    cap, h_cap = chapeau()
    L = lamelle()
    B = base_abri()
    S = support_capteurs()
    A = bras()
    SM = support_mat()
    BX = boitier()
    CV = couvercle()
    PL = support_pluie()

    # --- Orientation d'impression (face plane sur le plateau, sans support) ---
    impression = {
        "01_chapeau_LDR": (cap, 1),
        "02_lamelle_x6": (L, 6),
        "03_base_abri": (B, 1),
        "04_support_capteurs": (S, 1),
        "05_bras_200mm": (A.rotate((180, 0, 0)), 1),
        "06_support_mat": (SM.rotate((0, 90, 0)), 1),
        "07_support_pluie": (PL, 1),
        "08_boitier": (BX.rotate((0, -90, 0)), 1),
        "09_couvercle": (CV.rotate((0, 90, 0)), 1),
    }
    rapport = {}
    for nom, (m, qte) in impression.items():
        m = vers_sol(m)
        st = str(m.status())
        x0, y0, z0, x1, y1, z1 = m.bounding_box()
        ntri = ecrire_stl(m, os.path.join(SORTIE, nom + ".stl"), nom)
        rapport[nom] = dict(quantite=qte, encombrement_mm=[round(x1 - x0, 1), round(y1 - y0, 1), round(z1 - z0, 1)],
                            volume_cm3=round(m.volume() / 1000, 1), corps=len(m.decompose()),
                            triangles=ntri, etat=st, genre=m.genus())

    # --- Assemblage visuel (NE PAS IMPRIMER) : position en service ---
    XC = 260.0  # centre de l'abri sur le bras
    abri = [B] + [L.translate((0, 0, P["PAS"] * k)) for k in range(1, P["N_LAMELLES"] + 1)]
    abri.append(cap.translate((0, 0, P["PAS"] * (P["N_LAMELLES"] + 1))))
    abri.append(S.translate((0, 0, P["EP_BASE"])))
    abri = [m.translate((XC, 0, 0)) for m in abri]
    mat_x = -P["MAT_P"] + P["V_PROF"] - 20 * math.sqrt(2)  # axe d'un mat D40 dans le V
    mat = M.cylinder(500, 20, 20, 64).translate((mat_x, 0, -320))
    pieces_pos = {
        "abri": union(abri),
        "bras": A,
        "support_mat": SM,
        "boitier": BX.translate((0, 0, -60)),
        "couvercle": CV.translate((0, 0, -60)),
        "pluie": PL.translate((90, 0, 0)),
        "mat_D40_non_imprime": mat,
    }
    asm = union(list(pieces_pos.values()))
    ecrire_stl(asm, os.path.join(SORTIE, "00_assemblage_VISUEL.stl"), "assemblage")

    # chevauchements (interferences) entre pieces en service
    noms = [k for k in pieces_pos if k != "mat_D40_non_imprime"]
    inter = {}
    for i in range(len(noms)):
        for j in range(i + 1, len(noms)):
            v = (pieces_pos[noms[i]] ^ pieces_pos[noms[j]]).volume()
            if v > 0.5:
                inter[f"{noms[i]} x {noms[j]}"] = round(v, 1)
    # le mat ne doit toucher que la selle (contact lineique, volume ~0)
    for k in noms:
        v = (pieces_pos[k] ^ mat).volume()
        if v > 0.5:
            inter[f"{k} x mat"] = round(v, 1)
    x0, y0, z0, x1, y1, z1 = asm.bounding_box()
    rapport["_assemblage"] = dict(encombrement_mm=[round(x1 - x0), round(y1 - y0), round(z1 - z0)],
                                  hauteur_abri_mm=round(P["PAS"] * (P["N_LAMELLES"] + 1) + h_cap, 1),
                                  interferences_mm3=inter)
    with open(os.path.join(SORTIE, "rapport_pieces.json"), "w", encoding="utf-8") as fh:
        json.dump(dict(parametres=P, pieces=rapport), fh, indent=2, ensure_ascii=False)
    print(json.dumps(rapport, indent=1, ensure_ascii=False))
    return pieces_pos


if __name__ == "__main__":
    main()
