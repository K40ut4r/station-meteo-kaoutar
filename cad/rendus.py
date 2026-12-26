"""Rendus PNG de l'assemblage (vue 3D, vue eclatee, plan cote). python rendus.py"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

import generer_pieces as g

OUT = os.path.join(g.ICI, "apercus")
os.makedirs(OUT, exist_ok=True)

COUL = {"abri": "#f4f4f0", "bras": "#d9dde3", "support_mat": "#c9ced6", "boitier": "#9fb4c8",
        "couvercle": "#b8c9da", "pluie": "#7fa6c9", "mat_D40_non_imprime": "#8a8a8a"}
LUM = np.array([0.4, -0.6, 0.7]); LUM /= np.linalg.norm(LUM)


def tris(m):
    me = m.to_mesh()
    v = np.asarray(me.vert_properties)[:, :3]
    return v[np.asarray(me.tri_verts)]


def dessiner(ax, pieces, titre, elev=22, azim=-58):
    tout = []
    for nom, m in pieces.items():
        t = tris(m)
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        sh = 0.45 + 0.55 * np.clip(n @ LUM, 0, 1)
        base = np.array(matplotlib.colors.to_rgb(COUL.get(nom, "#cccccc")))
        cols = np.clip(base[None, :] * sh[:, None], 0, 1)
        tout.append((t, cols))
    T = np.concatenate([a for a, _ in tout]); C = np.concatenate([b for _, b in tout])
    ax.add_collection3d(Poly3DCollection(T, facecolors=C, edgecolors="none", linewidths=0))
    p = T.reshape(-1, 3)
    mn, mx = p.min(0), p.max(0)
    c, r = (mn + mx) / 2, (mx - mn).max() / 2
    ax.set_xlim(c[0] - r, c[0] + r); ax.set_ylim(c[1] - r, c[1] + r); ax.set_zlim(c[2] - r, c[2] + r)
    ax.set_box_aspect((1, 1, 1)); ax.view_init(elev, azim); ax.set_axis_off()
    ax.set_title(titre, fontsize=13)


def main():
    pos = g.main()
    # 1. Vue 3D assemblee
    fig = plt.figure(figsize=(11, 11)); ax = fig.add_subplot(111, projection="3d")
    sans_mat = dict(pos); mat = sans_mat.pop("mat_D40_non_imprime")
    sans_mat["mat_D40_non_imprime"] = mat.trim_by_plane((0, 0, -1), -180).trim_by_plane((0, 0, 1), -260)
    dessiner(ax, sans_mat, "Station météo – abri 6 lamelles sur bras déporté (assemblage)")
    fig.savefig(os.path.join(OUT, "01_vue_3D_assemblage.png"), dpi=110, bbox_inches="tight"); plt.close(fig)

    # 2. Vue eclatee de l'abri
    L = g.lamelle(); cap, hc = g.chapeau()
    ecl = {"abri": g.base_abri(), "pluie": g.support_capteurs().translate((0, 0, 30))}
    parts = [g.base_abri()] + [L.translate((0, 0, 60 + 34 * k)) for k in range(6)]
    ecl = {"abri": g.union(parts[1:] + [cap.translate((0, 0, 60 + 34 * 6 + 10))]),
           "bras": parts[0], "pluie": g.support_capteurs().translate((0, 0, 8))}
    fig = plt.figure(figsize=(9, 11)); ax = fig.add_subplot(111, projection="3d")
    dessiner(ax, ecl, "Vue éclatée de l'abri : base + support capteurs + 6 lamelles + chapeau (LDR)", elev=18)
    fig.savefig(os.path.join(OUT, "02_vue_eclatee_abri.png"), dpi=110, bbox_inches="tight"); plt.close(fig)

    # 3. Plan cote (vue de face, projection XZ)
    fig, ax = plt.subplots(figsize=(14, 12))
    for nom, m in pos.items():
        if nom == "mat_D40_non_imprime":
            m = m.trim_by_plane((0, 0, -1), -220).trim_by_plane((0, 0, 1), -250)
        t = tris(m)[:, :, [0, 2]]
        col = COUL.get(nom, "#ccc")
        for tri in t:
            ax.fill(tri[:, 0], tri[:, 1], color=col, lw=0)
    ax.set_aspect("equal"); ax.grid(alpha=0.25)

    def cote(x0, z0, x1, z1, txt, off=(0, 0), rot=0):
        ax.annotate("", (x0, z0), (x1, z1), arrowprops=dict(arrowstyle="<->", color="#c0392b", lw=1.3))
        ax.text((x0 + x1) / 2 + off[0], (z0 + z1) / 2 + off[1], txt, color="#c0392b", fontsize=11,
                ha="center", va="center", rotation=rot, bbox=dict(fc="white", ec="none", alpha=0.85))

    cote(0, -32, 200, -32, "bras 200", (0, -8))
    cote(195, 140, 325, 140, "Ø130 chapeau", (0, 8))
    cote(200, -10, 320, -10, "Ø120 lamelles", (0, -8))
    cote(345, 0, 345, 126.5, "126,5", (12, 0), 90)
    cote(-60, 0, 260, 0, "", (0, 0))
    ax.text(100, 8, "axe abri à 306 mm de l'axe du mât (Ø40)", fontsize=10, ha="center", color="#c0392b")
    cote(60, -60, 60, -185, "125", (-12, 0), 90)
    cote(0, -195, 43.5, -195, "43,5", (0, -8))
    cote(-55, 15, -55, -165, "180", (-12, 0), 90)
    cote(278, 16, 278, 32, "pas 16", (22, 0))
    ax.text(90, 60, "support pluie\nincliné 30°", ha="center", fontsize=10)
    ax.text(260, 60, "DHT22 + BMP280\nau centre", ha="center", fontsize=9)
    ax.text(260, 132, "LDR", ha="center", fontsize=9)
    ax.text(110, -120, "boîtier ESP32 + PCB\n(intérieur 100×120×40)", ha="center", fontsize=10)
    ax.text(-20, -230, "mât", ha="center", fontsize=10)
    ax.set_title("Plan coté – vue de face (mm). Mât à gauche, abri au sud/au bout du bras", fontsize=13)
    ax.set_xlim(-110, 380); ax.set_ylim(-260, 170)
    fig.savefig(os.path.join(OUT, "03_plan_cote_face.png"), dpi=110, bbox_inches="tight"); plt.close(fig)
    print("ok", OUT)


if __name__ == "__main__":
    main()
