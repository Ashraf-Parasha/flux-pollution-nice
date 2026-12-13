"""Étape 2 : séries temporelles du NO2 à Nice.

  1. cycles journalier, hebdomadaire et annuel (décomposition MSTL des mesures horaires) ;
  2. correction météo : régression du log du NO2 journalier sur la ventilation, la pluie,
     la température et le calendrier ; la tendance restante mesure l'évolution des émissions ;
  3. confinements de 2020 : expérience naturelle sur le lien trafic -> pollution ;
  4. prévision 2027-2030 (SARIMAX mensuel) et comparaison aux seuils.
Sorties : results.json (clé « series »), tables/, rapport/donnees/*.dat.
"""
import json
import os

import holidays
import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.tsa.seasonal import MSTL
from statsmodels.tsa.statespace.sarimax import SARIMAX


D, R = "donnees", "rapport/donnees"
os.makedirs(R, exist_ok=True)
os.makedirs("tables", exist_ok=True)
FERIES = holidays.France(years=range(2019, 2031))
CONF = [("2020-03-17", "2020-05-10"), ("2020-10-30", "2020-12-14")]  # confinements 1 et 2
res = {}


def dat(nom, df, **kw):
    df.to_csv(os.path.join(R, nom), sep=" ", na_rep="nan", float_format="%.6g", **kw)


# ---------- données horaires (heure locale) ----------
def horaire(nom):
    h = pd.read_csv(f"{D}/pollution_{nom}.csv.gz", index_col=0, parse_dates=True)
    return h.tz_convert("Europe/Paris")


P, A = horaire("promenade"), horaire("arson")
H = pd.DataFrame({"no2_P": P.no2, "pm25_P": P.pm25, "no2_A": A.no2, "o3_A": A.o3, "pm25_A": A.pm25})
H = H[H.index < H.index.max().normalize()]  # retire la dernière journée incomplète
res["periode"] = [str(H.index.min().date()), str(H.index.max().date())]
res["heures_valides"] = H.notna().sum().to_dict()

# moyennes journalières (au moins 18 heures mesurées sur 24)
J = H.resample("D").mean().where(H.resample("D").count() >= 18)
J.index = J.index.tz_localize(None)

# ---------- 1. cycles ----------
r = H["2023":].copy()
r["type"] = np.where(r.index.dayofweek == 6, "dim", np.where(r.index.dayofweek == 5, "sam", "sem"))
prof = r.groupby([r.index.hour, "type"]).no2_P.mean().unstack()
prof["fond"] = r[r.type == "sem"].groupby(r[r.type == "sem"].index.hour).no2_A.mean()
dat("profil_horaire.dat", prof.rename_axis("h"))
hebdo = r.groupby(r.index.dayofweek)[["no2_P", "no2_A"]].mean()
res["ratio_dimanche_semaine"] = float(hebdo.no2_P[6] / hebdo.no2_P[:5].mean())
mois = J["2021":].groupby(J["2021":].index.month)[["no2_P", "no2_A", "o3_A", "pm25_A"]].mean()
dat("profil_mensuel.dat", mois.rename_axis("m"))
res["cycles"] = {"pic_soir_h": int(prof["sem"].idxmax()), "pic_soir": float(prof["sem"].max()),
                 "creux_nuit": float(prof["sem"].min()), "ete_hiver_no2": float(mois["no2_P"][[6, 7, 8]].mean() / mois["no2_P"][[12, 1, 2]].mean())}

# MSTL sur une année complète et bien mesurée (heures manquantes interpolées)
x = H.no2_P["2025-12-01":"2026-11-22"]
x = x.tz_localize(None) if x.index.tz is None else x.tz_convert(None)
x = x.asfreq("h").interpolate(limit=6).dropna()
x = x[x.index >= x.index[0]].asfreq("h").interpolate()
m = MSTL(np.log1p(x), periods=(24, 168)).fit()
var = {k: float(np.var(v)) for k, v in
       {"jour": m.seasonal["seasonal_24"], "semaine": m.seasonal["seasonal_168"], "tendance": m.trend, "residu": m.resid}.items()}
tot = sum(var.values())
res["mstl_part_variance"] = {k: v / tot for k, v in var.items()}
semaine = pd.DataFrame({"h": np.arange(168), "s168": m.seasonal["seasonal_168"].iloc[:168].groupby(
    m.seasonal.index[:168].dayofweek * 24 + m.seasonal.index[:168].hour).mean().sort_index().values})
dat("mstl_semaine.dat", semaine, index=False)

# ---------- 2. correction météo ----------
st = pd.read_csv(f"{D}/meteo_station_nice.csv", index_col=0, parse_dates=True)
gfs = pd.read_csv(f"{D}/meteo_gfs_nice.csv", index_col=0, parse_dates=True).sort_index()
gfs["vent"] = (np.hypot(gfs.u_00, gfs.v_00) + np.hypot(gfs.u_12, gfs.v_12)) / 2
gfs["ventil"] = (np.hypot(gfs.u_00, gfs.v_00) * gfs.hcl_00 + np.hypot(gfs.u_12, gfs.v_12) * gfs.hcl_12) / 2
gfs["v_mer"] = (gfs.v_00 + gfs.v_12) / 2  # composante sud-nord : > 0 quand le vent vient de la mer
res["meteo_gfs"] = {"debut": str(gfs.index.min().date()), "fin": str(gfs.index.max().date()), "jours": len(gfs),
                    "hcl_00_moy": float(gfs.hcl_00.mean()), "hcl_12_moy": float(gfs.hcl_12.mean()),
                    "vent_00": float(np.hypot(gfs.u_00, gfs.v_00).mean()), "vent_12": float(np.hypot(gfs.u_12, gfs.v_12).mean()),
                    "v_00": float(gfs.v_00.mean()), "v_12": float(gfs.v_12.mean())}


def calendrier(idx):
    X = pd.DataFrame(index=idx)
    for k in range(6):
        X[f"j{k}"] = (idx.dayofweek == k).astype(float)  # dimanche = référence
    X["ferie"] = [float(d in FERIES) for d in idx.date]
    X["aout"] = ((idx.month == 8) & (idx.day >= 1) & (idx.day <= 20)).astype(float)
    doy = 2 * np.pi * idx.dayofyear / 365.25
    for k in (1, 2):
        X[f"c{k}"], X[f"s{k}"] = np.cos(k * doy), np.sin(k * doy)
    return X


def regression(y, meteo, debut, fin, extra=None):
    d = pd.concat([np.log(y.rename("y")), meteo], axis=1)[debut:fin].dropna()
    X = pd.concat([calendrier(d.index), d.drop(columns="y")], axis=1)
    X["an"] = (d.index - pd.Timestamp("2023-01-01")).days / 365.25
    if extra is not None:
        X = pd.concat([X, extra.reindex(d.index).fillna(0)], axis=1)
    return sm.OLS(d.y, sm.add_constant(X)).fit(cov_type="HAC", cov_kwds={"maxlags": 7}), d, X


met = pd.DataFrame({"l_ventil": np.log(gfs.ventil), "pluie": (st.PRCP > 1).astype(float), "tmax": st.TMAX})
fit, d, X = regression(J.no2_P, met, "2021-01-01", "2026-09-30")
b, se = fit.params, fit.bse
res["correction_meteo"] = {
    "n": int(fit.nobs), "r2": float(fit.rsquared),
    "elasticite_ventilation": float(b.l_ventil), "ic_ventilation": [float(b.l_ventil - 1.96 * se.l_ventil), float(b.l_ventil + 1.96 * se.l_ventil)],
    "effet_pluie": float(np.exp(b.pluie) - 1), "effet_tmax_par_degre": float(np.exp(b.tmax) - 1),
    "tendance_par_an": float(np.exp(b.an) - 1), "ic_tendance": [float(np.exp(b.an - 1.96 * se.an) - 1), float(np.exp(b.an + 1.96 * se.an) - 1)],
    "effet_ferie": float(np.exp(b.ferie) - 1), "effet_semaine_vs_dimanche": float(np.exp(b[["j0", "j1", "j2", "j3", "j4"]].mean()) - 1),
}
pd.DataFrame({"coef": b, "ecart_type": se, "p": fit.pvalues}).round(4).to_csv("tables/regression_meteo.csv")
# série « à météo constante » : on remplace la météo du jour par sa moyenne
Xm = X.copy()
for c in ["l_ventil", "pluie", "tmax"]:
    Xm[c] = X[c].mean()
dw = pd.DataFrame({"brut": np.exp(d.y), "corrige": np.exp(fit.predict(sm.add_constant(Xm, has_constant="add")) + fit.resid)})
dwm = dw.resample("MS").mean()
dwm["mois"] = (dwm.index.year + (dwm.index.month - 0.5) / 12).round(3)
dat("corrige_mensuel.dat", dwm.set_index("mois"))
nuage = pd.DataFrame({"lv": d.l_ventil, "no2": np.exp(d.y)}).sample(900, random_state=1)
dat("nuage_ventilation.dat", nuage, index=False)

# ---------- 3. confinements de 2020 ----------
conf = pd.DataFrame(index=pd.date_range("2019-01-01", "2020-12-31"))
conf["confinement1"] = 0.0
conf["confinement2"] = 0.0
for k, (a, z) in enumerate(CONF):
    conf.loc[a:z, f"confinement{k + 1}"] = 1.0
met19 = pd.DataFrame({"pluie": (st.PRCP > 1).astype(float), "tmax": st.TMAX, "amplitude": st.TMAX - st.TMIN})
res["confinement"] = {}
for v in ["no2_P", "no2_A", "pm25_P", "pm25_A", "o3_A"]:
    f, dd, _ = regression(J[v].clip(lower=0.5), met19, "2019-01-01", "2020-12-31", extra=conf)
    c = f.params.confinement1
    res["confinement"][v] = {"effet": float(np.exp(c) - 1),
                             "ic": [float(np.exp(c - 1.96 * f.bse.confinement1) - 1), float(np.exp(c + 1.96 * f.bse.confinement1) - 1)],
                             "effet_conf2": float(np.exp(f.params.confinement2) - 1)}
ser = J[["no2_P", "no2_A", "pm25_A", "o3_A"]]["2019-12-01":"2020-07-31"].rolling(7, min_periods=4).mean()
ref = J[["no2_P", "no2_A"]]["2019-01-01":"2019-12-31"]
ref.index = ref.index + pd.DateOffset(years=1)
ser["no2_P_2019"] = ref.no2_P.rolling(7, min_periods=4).mean().reindex(ser.index)
ser["jour"] = (ser.index - pd.Timestamp("2020-01-01")).days
dat("confinement.dat", ser.set_index("jour"))

# ---------- 4. prévision 2027-2030 ----------
M = J.no2_P.resample("MS").mean().where(J.no2_P.resample("MS").count() >= 12)
M = M["2019-01":"2026-10"]
ex = pd.DataFrame(index=M.index)
ex["t"] = (M.index.year - 2023) + (M.index.month - 1) / 12
jours_conf = pd.Series(0.0, index=pd.date_range("2019-01-01", "2026-12-31"))
for a, z in CONF:
    jours_conf[a:z] = 1.0
ex["conf"] = jours_conf.resample("MS").mean().reindex(M.index)
mod = SARIMAX(np.log(M), exog=ex, order=(1, 0, 0), seasonal_order=(1, 0, 0, 12), trend="c",
              missing="drop").fit(disp=False, maxiter=750)
if not mod.mle_retvals["converged"]:
    raise RuntimeError("SARIMAX did not converge")
futur = pd.date_range("2026-11-01", "2030-12-01", freq="MS")
exf = pd.DataFrame({"t": (futur.year - 2023) + (futur.month - 1) / 12, "conf": 0.0}, index=futur)
pr = mod.get_forecast(len(futur), exog=exf)
moy, ic = pr.predicted_mean, pr.conf_int(alpha=0.05)
# moyenne d'une loi log-normale : exp(mu + s^2/2)
s2 = pr.var_pred_mean
prev = pd.DataFrame({"moy": np.exp(moy + s2 / 2), "bas": np.exp(ic.iloc[:, 0]), "haut": np.exp(ic.iloc[:, 1])}, index=futur)
obs = pd.DataFrame({"obs": M})
for t in (obs, prev):
    t["mois"] = (t.index.year + (t.index.month - 0.5) / 12).round(3)
dat("prevision_obs.dat", obs.set_index("mois"))
dat("prevision.dat", prev.set_index("mois"))
annuel = prev.resample("YE").mean()
res["prevision"] = {
    "pente_par_an": float(np.exp(mod.params["t"]) - 1), "phi": float(mod.params["ar.L1"]), "Phi": float(mod.params["ar.S.L12"]),
    "effet_conf": float(np.exp(mod.params["conf"]) - 1), "aic": float(mod.aic),
    "annuel": {str(k.year): [float(v.moy), float(v.bas), float(v.haut)] for k, v in annuel.iterrows()},
    "observe_annuel": {str(k.year): float(v) for k, v in J.no2_P.resample("YE").mean().items()},
}
# validation hors échantillon : apprentissage jusqu'à fin 2024, test 2025-2026
app = M[:"2024-12"]
m2 = SARIMAX(np.log(app), exog=ex.loc[app.index], order=(1, 0, 0), seasonal_order=(1, 0, 0, 12), trend="c",
             missing="drop").fit(disp=False, maxiter=750)
if not m2.mle_retvals["converged"]:
    raise RuntimeError("SARIMAX did not converge")
test = M["2025-01":].dropna()
p2 = m2.get_forecast(len(pd.date_range("2025-01-01", M.index[-1], freq="MS")),
                     exog=ex.loc["2025-01":]).predicted_mean
p2.index = pd.date_range("2025-01-01", M.index[-1], freq="MS")
err = np.exp(p2.reindex(test.index)) - test
naif = M.shift(12).reindex(test.index) - test  # « comme l'an dernier »
res["prevision"]["validation"] = {"mois_test": int(len(test)), "mae_sarimax": float(err.abs().mean()),
                                  "mae_naif_12": float(naif.abs().mean()), "biais": float(err.mean())}
# Compare each predictor on exactly the same observed months.
available = err.notna() & naif.notna()
res["prevision"]["validation"].update({
    "shared_months": int(available.sum()),
    "mae_sarimax_shared": float(err[available].abs().mean()),
    "mae_seasonal_shared": float(naif[available].abs().mean()),
    "iterations_final": int(mod.mle_retvals["iterations"]),
    "iterations_training": int(m2.mle_retvals["iterations"]),
})

# jours au-dessus du seuil journalier OMS (25 µg/m3) par an
dep = (J.no2_P > 25).groupby(J.index.year).sum() / J.no2_P.notna().groupby(J.index.year).sum()
res["part_jours_sup_oms_25"] = {str(k): float(v) for k, v in dep.items()}

with open("results.json") if os.path.exists("results.json") else open(os.devnull) as f:
    tout = json.load(f) if os.path.exists("results.json") else {}
tout["series"] = res
json.dump(tout, open("results.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(res, indent=1, ensure_ascii=False))
