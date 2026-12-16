"""Étape 4 : avenir des flux et conséquences sur la pollution en 2030, et figure d'Overture.

Combine la prévision tendancielle (series.py), la part du trafic (confinement et EDP) et les gains
de l'optimisation (edp_optim.py). Hypothèses écrites en clair ci-dessous.
"""
import json

import matplotlib
import numpy as np
import pandas as pd
import shapely

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

r = json.load(open("results.json"))
S, E = r["series"], r["edp_optimisation"]
D, RD = "donnees", "rapport/donnees"

# ---------- flux : comptages TMJA de l'A8 au droit de Nice ----------
t = pd.read_csv(f"{D}/tmja_nice.csv")
a8 = t[(t.route == "A0008") & t.prD.isin([186, 190, 200])]
tab = a8.pivot_table(index="prD", columns="fichier", values="TMJA")
pl = a8.pivot_table(index="prD", columns="fichier", values="ratio_PL")
crois = float((tab[2024] / tab[2023]).mean() - 1)  # deux années mesurées hors confinement
flux = {"tmja_2024": {str(k): float(v) for k, v in tab[2024].items()},
        "ratio_pl_2024": {str(k): float(v) for k, v in pl[2024].items()},
        "croissance_2023_2024": crois}
an = np.arange(2024, 2031)
vol = (1 + crois) ** (an - 2024)
no2_obs = S["prevision"]["observe_annuel"]
pente = S["prevision"]["pente_par_an"]
facteur = (1 + pente) / (1 + crois) - 1  # baisse des émissions par véhicule implicite
flux["facteur_emission_par_vehicule_par_an"] = facteur
flux["volume_2030_vs_2024"] = float(vol[-1] - 1)

# ---------- scénarios 2030 ----------
base = S["prevision"]["annuel"]["2030"][0]
s_min = -S["confinement"]["no2_P"]["effet"]          # part minimale du trafic dans le NO2 (confinement)
phi = E["optimisation"]["phi"]
scen = {
    "tendanciel": 0.0,
    "report_modal_10pc_voitures": 0.10 * (1 - phi),  # -10 % de voitures : -7 % des émissions du trafic
    "fret_propre_moitie": 0.5 * phi,                  # moitié des livraisons en électrique ou GNV
}
scen["combine"] = 1 - (1 - scen["report_modal_10pc_voitures"]) * (1 - scen["fret_propre_moitie"])
out = {}
for k, baisse_emis in scen.items():
    v = base * (1 - s_min * baisse_emis)
    out[k] = {"baisse_emissions": baisse_emis, "no2_2030": v, "vs_oms_10": v - 10}
gain_l = E["optimisation"]["promenade"]["elargi_5_22"]["gain_expo"]
gain_r = E["optimisation"]["rue"]["elargi_5_22"]["gain_expo"]
r["scenarios_2030"] = {"part_trafic_min": s_min, "no2_tendanciel": base, "flux": flux, "scenarios": out,
                       "gain_exposition_livraisons": {"promenade": gain_l, "rue": gain_r}}
pd.DataFrame({"an": an, "volume": 100 * vol,
              "no2": [no2_obs.get(str(a), np.nan) if a <= 2026 else S["prevision"]["annuel"][str(a)][0] for a in an]}
             ).to_csv(f"{RD}/flux_no2.dat", sep=" ", index=False, float_format="%.4g")
json.dump(r, open("results.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(r["scenarios_2030"], indent=1, ensure_ascii=False))

# ---------- figure : activités et routes de Nice (Overture) ----------
lieux = pd.read_csv(f"{D}/overture_lieux_nice.csv")
routes = pd.read_csv(f"{D}/overture_routes_nice.csv")
fig, ax = plt.subplots(figsize=(7.2, 5.4), dpi=200)
styles = {"motorway": ("#9C3D6B", 1.6), "trunk": ("#9C3D6B", 1.3), "primary": ("#D9822B", 1.0),
          "secondary": ("#D9822B", 0.6), "tertiary": ("#7A808C", 0.4)}
for cl, (c, w) in styles.items():
    g = shapely.from_wkt(routes.loc[routes["class"] == cl, "wkt"].values)
    for ligne in g:
        xy = np.asarray(ligne.coords)
        ax.plot(xy[:, 0], xy[:, 1], color=c, lw=w, alpha=0.9, zorder=2)
liv = lieux[lieux.secteur.isin(["food_and_drink", "shopping", "lodging"]) & (lieux.confidence >= 0.5)]
hb = ax.hexbin(liv.lon, liv.lat, gridsize=55, cmap="Blues", mincnt=3, bins="log", zorder=1, linewidths=0)
cb = fig.colorbar(hb, ax=ax, shrink=0.75, pad=0.02)
cb.set_label("Commerces, restaurants et hôtels par hexagone", fontsize=8)
cb.ax.tick_params(labelsize=7)
for nom, (lo, la), txt in [("Station Promenade", (7.2421, 43.6893), (7.252, 43.672)),
                           ("Station Arson", (7.2863, 43.7021), (7.295, 43.725))]:
    ax.plot(lo, la, "o", color="#2E8B6E", mec="white", ms=6, zorder=4)
    ax.annotate(nom, (lo, la), txt, fontsize=7, zorder=5, arrowprops=dict(arrowstyle="-", lw=0.6),
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))
ax.set_xlim(7.19, 7.32)
ax.set_ylim(43.655, 43.76)
ax.set_aspect(1 / np.cos(np.radians(43.7)))
ax.tick_params(labelsize=7)
ax.set_xlabel("Longitude", fontsize=8)
ax.set_ylabel("Latitude", fontsize=8)
from matplotlib.lines import Line2D  # noqa: E402
ax.legend([Line2D([], [], color="#9C3D6B", lw=1.6), Line2D([], [], color="#D9822B", lw=1.0),
           Line2D([], [], color="#7A808C", lw=0.6), Line2D([], [], marker="o", color="#2E8B6E", lw=0)],
          ["Autoroute A8 et voies rapides", "Routes principales et secondaires", "Routes tertiaires",
           "Stations de mesure AtmoSud"], fontsize=7, loc="lower right", framealpha=0.95)
fig.tight_layout()
fig.savefig("figures/carte_activites.pdf")
fig.savefig("figures/carte_activites.png")
print("figure enregistrée")
