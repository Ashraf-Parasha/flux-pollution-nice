"""Figure d'en-tête du README : NO2 à la station Promenade des Anglais, observé puis prévu jusqu'en 2030,
et profil horaire selon le jour de la semaine. Lit les fichiers écrits par series.py dans rapport/donnees/."""
import numpy as np
import matplotlib.pyplot as plt

FOND, TEXTE, GRILLE = "#0b1a33", "#e6ecf5", "#2a3b5c"
CYAN, ROSE, ORANGE, VERT = "#4fc3f7", "#e0559b", "#f0a33c", "#3cc49a"

obs = np.genfromtxt("rapport/donnees/prevision_obs.dat", names=True)
prev = np.genfromtxt("rapport/donnees/prevision.dat", names=True)
prof = np.genfromtxt("rapport/donnees/profil_horaire.dat", names=True)

plt.rcParams.update({"font.size": 11, "text.color": TEXTE, "axes.labelcolor": TEXTE,
                     "xtick.color": TEXTE, "ytick.color": TEXTE, "axes.edgecolor": GRILLE})
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.6), gridspec_kw={"width_ratios": [1.6, 1]})
fig.patch.set_facecolor(FOND)
for a in (a1, a2):
    a.set_facecolor(FOND)
    a.grid(color=GRILLE, lw=0.6)
    for s in ("top", "right"):
        a.spines[s].set_visible(False)

a1.plot(obs["mois"], obs["obs"], color=CYAN, lw=1.8, label="NO₂ mensuel observé")
a1.fill_between(prev["mois"], prev["bas"], prev["haut"], color=ROSE, alpha=0.25, lw=0, label="intervalle à 95 %")
a1.plot(prev["mois"], prev["moy"], color=ROSE, lw=2.2, label="prévision SARIMAX")
a1.axvspan(2020.21, 2020.37, color=ORANGE, alpha=0.25, lw=0)
a1.annotate("confinement\n2020 : −57 %", xy=(2020.29, 12), xytext=(2020.9, 6), color=ORANGE, fontsize=10,
            arrowprops=dict(arrowstyle="->", color=ORANGE))
a1.set_ylim(0, None)
a1.set_ylabel("NO₂ (µg/m³)")
a1.set_title("NO₂ à la Promenade des Anglais, 2019-2030", color=TEXTE, loc="left")
a1.legend(frameon=False, loc="upper right")

for col, lab, coul in (("sem", "semaine", CYAN), ("sam", "samedi", ORANGE), ("dim", "dimanche", VERT)):
    a2.plot(prof["h"], prof[col], color=coul, lw=2, label=lab)
a2.set_xticks(range(0, 25, 6))
a2.set_xlabel("heure")
a2.set_ylabel("NO₂ moyen (µg/m³)")
a2.set_title("Le rythme du trafic dans l'air", color=TEXTE, loc="left")
a2.legend(frameon=False, loc="upper left")

fig.tight_layout()
fig.savefig("figures/no2_promenade.png", dpi=150, facecolor=FOND)
