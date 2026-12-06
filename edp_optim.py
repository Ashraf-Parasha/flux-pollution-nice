"""Étape 3 : EDP d'advection-diffusion, problème inverse et optimisation des livraisons.

Coupe perpendiculaire à la Promenade des Anglais, de la mer (x < 0) vers la ville (x > 0) :
    dc/dt + u(t) dc/dx = K(t) d2c/dx2 - c/tau + q(t) 1_route(x) / (W h(t))
u : vent mer -> terre (brise), h : hauteur de couche limite (GFS), q : émissions du trafic.
Schéma d'Euler implicite (diffusion centrée, advection décentrée amont) : stable et positif
quel que soit le pas de temps ; régime périodique d'une journée moyenne.
L'équation est linéaire en q : on calcule la réponse à une heure d'émission unitaire (fonction
de Green discrète), puis
  - problème inverse : profil horaire q >= 0 qui reproduit le NO2 mesuré (moindres carrés
    positifs, lissés) ;
  - optimisation : programme linéaire qui déplace les livraisons entre créneaux pour minimiser
    l'exposition des riverains, sous contraintes de volume, de capacité et d'horaires.
"""
import json
import os

import numpy as np
import pandas as pd
from scipy.linalg import solve_banded
from scipy.optimize import linprog, nnls

D, R = "donnees", "rapport/donnees"
res = {}


def dat(nom, df, **kw):
    df.to_csv(os.path.join(R, nom), sep=" ", na_rep="nan", float_format="%.6g", **kw)


# ---------- paramètres physiques ----------
dx, L = 5.0, 1000.0
x = np.arange(-L, 2 * L + dx / 2, dx)   # de 1 km en mer à 2 km dans les terres
N = len(x)
W = 40.0                        # largeur de la chaussée et des trottoirs (m)
route = (x >= 0) & (x < W)
i_station = np.argmin(abs(x - 20))  # station au bord de la chaussée
CONFIGS = {  # bande où vivent les personnes exposées
    "promenade": (x >= W) & (x <= 500),                      # la mer d'un côté, la ville de l'autre
    "rue": ((x >= W) & (x <= W + 300)) | ((x < 0) & (x >= -300)),  # rue intérieure bordée des deux côtés
}
tau = 2 * 3600.0                # temps de vie apparent (échanges verticaux, chimie)
K0, KMIN = 30.0, 10.0           # diffusivité horizontale moyenne et plancher (m2/s)
dt = 10.0

cy = pd.read_csv(f"{D}/meteo_gfs_cycle.csv")
cy["h_loc"] = (cy.heure_utc + 1) % 24          # heure légale d'hiver (approximation)
moy = cy.groupby("h_loc")[["v", "hcl"]].mean()
res["cycle_gfs"] = {"n": int(len(cy)), **{f"v_{h:02d}h": float(moy.v[h]) for h in moy.index},
                    **{f"hcl_{h:02d}h": float(moy.hcl[h]) for h in moy.index}}
from scipy.interpolate import CubicSpline
hh_ = np.r_[moy.index.values, moy.index.values[0] + 24]
sp_u = CubicSpline(hh_, np.r_[moy.v.values, moy.v.values[0]], bc_type="periodic")
sp_h = CubicSpline(hh_, np.r_[moy.hcl.values, moy.hcl.values[0]], bc_type="periodic")
HMOY = moy.hcl.mean()


def forcage(t_h):
    t = (np.asarray(t_h) - hh_[0]) % 24 + hh_[0]
    u = sp_u(t)                                   # m/s, > 0 : de la mer vers la ville
    h = np.maximum(sp_h(t), 50.0)                 # m
    K = np.maximum(K0 * h / HMOY, KMIN)
    return u, h, K


th = np.arange(24) + 0.5
U, Hc, Kc = forcage(th)
dat("forcage.dat", pd.DataFrame({"h": th, "u": U, "hcl": Hc, "K": Kc}), index=False)
res["forcage"] = {"u_min": float(U.min()), "u_max": float(U.max()), "h_min": float(Hc.min()), "h_max": float(Hc.max()),
                  "heure_bascule_matin": float(th[np.argmax(U > 0)]), "heure_bascule_soir": float(th[12 + np.argmax(U[12:] < 0)])}


def green(jours=2):
    """Réponse à 24 sources horaires unitaires (1 mg/m/s), résolues ensemble (24 seconds membres).
    Renvoie G[h, j] à la station (µg/m3) et le champ moyen horaire GX[j, h, x]."""
    c = np.zeros((N, 24))
    pas = int(3600 / dt)
    GX = np.zeros((24, 24, N))
    src = route[:, None] * 1e-3 * 1e6  # 1 mg/m/s ; concentrations en µg/m3
    for j in range(jours):
        for hh in range(24):
            for k in range(pas):
                u, h, K = forcage(hh + (k + 0.5) / pas)
                a, nu, r = K * dt / dx**2, u * dt / dx, dt / tau
                # Euler implicite, diffusion centrée, advection décentrée amont : matrice M (positive)
                rhs = c.copy()
                rhs[:, hh] += dt * src[:, 0] / (W * h)
                ab = np.empty((3, N))
                ab[1] = 1 + 2 * a + r + abs(nu)
                ab[0] = -a - max(-nu, 0.0)   # coefficient de c[i+1]
                ab[2] = -a - max(nu, 0.0)    # coefficient de c[i-1]
                ab[1, 0] = ab[1, -1] = 1.0
                ab[0, 1] = ab[2, -2] = 0.0
                rhs[0] = rhs[-1] = 0.0  # Dirichlet : le fond est ajouté à part
                c = solve_banded((1, 1), ab, rhs)
                if j == jours - 1:
                    GX[:, hh, :] += c.T / pas
    return GX[:, :, i_station].T, GX


res["schema"] = {"dx_m": dx, "dt_s": dt, "peclet_max": float(abs(U).max() * dx / Kc.min()),
                 "courant_max": float(abs(U).max() * dt / dx), "diffusion_max": float(Kc.max() * dt / dx**2),
                 "diffusion_numerique_max": float(abs(U).max() * dx / 2)}
G, GX = green()
np.save("tables/green.npy", G)

# Vérification : solution analytique d'une source continue sans vent ni perte de forme
# (régime permanent de diffusion pure avec perte : c ~ exp(-|x|/sqrt(K tau)))
lk = np.sqrt(K0 * tau)
res["schema"]["longueur_amortissement_m"] = float(lk)

# ---------- problème inverse ----------
prof = pd.read_csv(f"{R}/profil_horaire.dat", sep=" ", index_col=0)
obs = prof["sem"].values  # NO2 moyen des jours de semaine à la Promenade, par heure locale
Dm = np.eye(24) - np.roll(np.eye(24), 1, axis=1)  # différences (cyclique) pour lisser q


def inverser(G, lam):
    Aug = np.vstack([np.hstack([G, np.ones((24, 1))]), np.hstack([lam * Dm * G.mean(), np.zeros((24, 1))])])
    sol, _ = nnls(Aug, np.concatenate([obs, np.zeros(24)]))
    return sol[:24], sol[24]


courbe = []
for lam in (0.1, 0.3, 1, 3, 10, 30):
    qq, ff = inverser(G, lam)
    f_ = G @ qq + ff
    courbe.append({"lam": lam, "r2": float(1 - np.sum((f_ - obs) ** 2) / np.sum((obs - obs.mean()) ** 2)),
                   "rugosite": float(np.sum((Dm @ qq) ** 2) / np.sum(qq ** 2))})
res["courbe_L"] = courbe
lam = 10.0  # coude de la courbe en L : un léger écart contre un profil lisse
q, fond = inverser(G, lam)
fit = G @ q + fond
res["inverse"] = {"lambda": lam, "fond": float(fond), "rmse": float(np.sqrt(np.mean((fit - obs) ** 2))),
                  "r2": float(1 - np.sum((fit - obs) ** 2) / np.sum((obs - obs.mean()) ** 2)),
                  "part_trafic_station": float((G @ q).mean() / obs.mean()),
                  "q_mg_m_s": [float(v) for v in q], "pic_q_h": int(np.argmax(q)),
                  "q_jour_sur_nuit": float(q[7:20].mean() / np.r_[q[:5], q[22:]].mean())}
dat("inverse.dat", pd.DataFrame({"h": np.arange(24), "obs": obs, "fit": fit, "q": q / q.max()}), index=False)
champ = np.einsum("j,jhx->hx", q, GX)
dat("coupe.dat", pd.DataFrame({"x": x, "h04": champ[4] + fond, "h14": champ[14] + fond, "h19": champ[19] + fond})[::4], index=False)
with open(os.path.join(R, "carte_hx.dat"), "w") as f:  # format pgfplots « surf » : blocs séparés par une ligne vide
    sel = (x >= -400) & (x <= 800)
    for hh in range(25):
        for xx, cc in zip(x[sel][::4], champ[hh % 24, sel][::4] + fond):
            f.write(f"{hh} {xx:.0f} {cc:.3f}\n")
        f.write("\n")

# Exposition des personnes par unité d'émission émise à chaque heure (moyenne sur la bande et sur 24 h)
EXPO = {k: GX[:, :, m].mean(axis=2).mean(axis=1) for k, m in CONFIGS.items()}
expo = EXPO["promenade"]
res["expo_relative"] = {k: [float(v) for v in e / e.mean()] for k, e in EXPO.items()}
dat("expo_unitaire.dat", pd.DataFrame({"h": np.arange(24), **{k: e / e.mean() for k, e in EXPO.items()}}), index=False)

# ---------- activités (Overture) : volume de livraisons ----------
lieux = pd.read_csv(f"{D}/overture_lieux_nice.csv")
livres = lieux[lieux.secteur.isin(["food_and_drink", "shopping", "lodging", "health_care", "beauty_and_spa",
                                   "services_and_business", "lifestyle_services"]) & (lieux.confidence >= 0.5)]
# côte approchée : point routier le plus au sud par tranche de longitude
routes = pd.read_csv(f"{D}/overture_routes_nice.csv")
pts = routes.wkt.str.extract(r"\(\(?([\d.]+) ([\d.]+)").astype(float)
pts.columns = ["lon", "lat"]
pts = pts[(pts.lon > 7.20) & (pts.lon < 7.32)]
pts["b"] = (pts.lon * 200).round()
cote = pts.groupby("b").lat.min()
lat_cote = (lieux.lon * 200).round().map(cote)
lieux["dist_mer_m"] = (lieux.lat - lat_cote) * 111_000
res["overture"] = {
    "lieux": int(len(lieux)), "lieux_livres": int(len(livres)),
    "par_secteur": lieux.secteur.value_counts().head(10).to_dict(),
    "part_livres_a_moins_500m_mer": float((lieux.loc[livres.index, "dist_mer_m"].between(-100, 500)).mean()),
    "routes_km_par_classe": (routes.assign(km=1).groupby("class").km.count()).to_dict(),
}
sect = lieux.secteur.value_counts().head(8)
dat("secteurs.dat", pd.DataFrame({"secteur": sect.index.str.replace("_", " "), "n": sect.values}), index=False)
hb = livres.assign(bx=(livres.lon - 7.18) // 0.004, by=(livres.lat - 43.65) // 0.003).groupby(["bx", "by"]).size()
dat("densite.dat", hb.reset_index().assign(lon=lambda d: 7.18 + 0.004 * (d.bx + .5), lat=lambda d: 43.65 + 0.003 * (d.by + .5))[["lon", "lat", 0]].rename(columns={0: "n"}), index=False)

# ---------- optimisation des créneaux de livraison ----------
PHI = 0.30          # part des livraisons dans les émissions de NOx du trafic local (hypothèse, testée 0,2-0,4)
ouvert = np.zeros(24, bool)
ouvert[6:20] = True  # aujourd'hui : livraisons pendant les heures d'ouverture
base_f = np.where(ouvert, q, 0.0)
cap = q.max()        # capacité : aucune heure ne dépasse le pic actuel du trafic total
PART_MAX = 0.15      # au plus 15 % des livraisons dans une même heure (aires de livraison)


def optimiser(expo, heures, phi=PHI):
    """min sum_j expo_j y_j  s.c. sum y = Y, 0 <= y_j <= min(cap - p0_j, PART_MAX Y), y_j = 0 hors créneaux."""
    Y = phi * q.sum()
    f0 = base_f / base_f.sum() * Y
    p0 = q - f0
    hi = np.where(heures, np.minimum(np.maximum(cap - p0, 0), PART_MAX * Y), 0.0)
    r = linprog(expo, A_eq=np.ones((1, 24)), b_eq=[Y], bounds=list(zip(np.zeros(24), hi)), method="highs")
    return r, f0, p0, Y


plages = {"jour_6_20": (6, 20), "elargi_5_22": (5, 22), "nuit_0_24": (0, 24)}
res["optimisation"] = {"phi": PHI, "part_max": PART_MAX}
for cfg, e in EXPO.items():
    scen = {}
    for nom, (a_, z_) in plages.items():
        hrs = np.zeros(24, bool)
        hrs[a_:z_] = True
        r, f0, p0, Y = optimiser(e, hrs)
        y = r.x
        tot = p0 + y
        st0, st1 = G @ q + fond, G @ tot + fond
        scen[nom] = {"gain_expo": float(1 - (e @ tot) / (e @ q)),
                     "gain_no2_station_moy": float(1 - st1.mean() / st0.mean()),
                     "heures": [int(h) for h in np.where(y > 1e-9)[0]],
                     "prix_ombre_volume": float(r.eqlin.marginals[0])}
        dat(f"optim_{cfg}_{nom}.dat", pd.DataFrame({"h": np.arange(24), "avant": f0 / Y, "apres": y / Y}), index=False)
    hrs = np.zeros(24, bool)
    hrs[5:22] = True
    scen["sensibilite_phi_elargi"] = {}
    for p in (0.2, 0.3, 0.4):
        r, f0, p0, Y = optimiser(e, hrs, p)
        scen["sensibilite_phi_elargi"][str(p)] = float(1 - e @ (p0 + r.x) / (e @ q))
    res["optimisation"][cfg] = scen
# besoin en aires de livraison : livraisons par heure au pic, avec 20 min d'arrêt
liv_jour = len(livres) * 0.5  # hypothèse : une livraison tous les deux jours par établissement
res["infrastructure"] = {"livraisons_jour": float(liv_jour)}
for nom, prof_l in {"actuel": base_f / base_f.sum()}.items():
    res["infrastructure"][nom] = float(prof_l.max() * liv_jour * 20 / 60)
for cfg in EXPO:
    d_ = pd.read_csv(f"{R}/optim_{cfg}_elargi_5_22.dat", sep=" ")
    res["infrastructure"][f"{cfg}_elargi"] = float(d_.apres.max() * liv_jour * 20 / 60)

# ---------- sensibilité à K0 et tau ----------
res["sensibilite"] = {}
for nomp, (k0, ta) in {"K15": (15.0, 7200.0), "K60": (60.0, 7200.0), "tau1h": (30.0, 3600.0), "tau4h": (30.0, 14400.0)}.items():
    K0, tau = k0, ta
    Gk, GXk = green()
    qk, fk = inverser(Gk, lam)
    ek = GXk[:, :, CONFIGS["promenade"]].mean(axis=2).mean(axis=1)
    hrs = np.zeros(24, bool)
    hrs[5:22] = True
    r, f0, p0, Y = optimiser(ek, hrs)
    res["sensibilite"][nomp] = {"part_trafic": float((Gk @ qk).mean() / obs.mean()),
                                "gain_expo_elargi": float(1 - ek @ (p0 + r.x) / (ek @ (p0 + f0)))}
K0, tau = 30.0, 7200.0

tout = json.load(open("results.json")) if os.path.exists("results.json") else {}
tout["edp_optimisation"] = res
json.dump(tout, open("results.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in res.items() if k not in ("expo_relative",)}, indent=1, ensure_ascii=False)[:6000])
