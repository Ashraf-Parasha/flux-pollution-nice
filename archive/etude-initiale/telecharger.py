"""Étape 1 : télécharger les données brutes, gratuites et sans inscription.

Relancer le script ne télécharge que les jours manquants : c'est la mise à jour quotidienne.

  - Pollution : archive publique OpenAQ sur Amazon S3 (AWS Open Data), qui republie les mesures
    horaires des stations AtmoSud. Nice Promenade des Anglais (station trafic, id 4085) et
    Nice Arson (fond urbain, id 4087).
  - Météo : station NOAA GHCN-Daily de Nice-aéroport (FRE00104120), températures et pluie.
  - Météo : analyses du modèle NOAA GFS sur S3 (NOAA Open Data Dissemination), au point de grille
    de Nice : vent à 10 m et hauteur de couche limite à 00 h et 12 h UTC, depuis janvier 2021.
    (Les données ouvertes ECMWF, prévues au départ, renvoyaient « SlowDown » à chaque requête.)
  - Activités : Overture Maps (S3, licence ouverte), lieux et routes dans l'emprise de Nice.
  - Comptages routiers annuels TMJA 2022-2024 (ministère des Transports) : miroir GitHub Pat0beur/Dataset.

Usage : python telecharger.py [étape ...], étapes : openaq ghcn gfs gfs_cycle overture tmja.
"""
import concurrent.futures as cf
import datetime as dt
import io
import os
import re
import sys
import time
import urllib.parse
import urllib.request

import pandas as pd

D = "donnees"
OAQ = "https://openaq-data-archive.s3.amazonaws.com"
STATIONS = {4085: "promenade", 4087: "arson"}
GFS = "https://noaa-gfs-bdp-pds.s3.amazonaws.com"
NICE = (43.70, 7.25)  # point de grille GFS le plus proche (0,25°)
EMPRISE = (7.18, 43.65, 7.33, 43.76)  # commune de Nice : lon min, lat min, lon max, lat max


def lire(url, essais=6, entetes=None):
    for k in range(essais):
        try:
            req = urllib.request.Request(url, headers=entetes or {})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:  # S3 renvoie parfois « SlowDown » : on attend et on recommence
            if getattr(e, "code", None) == 404:
                raise
            time.sleep(2 * (k + 1))
    raise RuntimeError(url)


def lister(bucket, prefixe):
    cles, jeton = [], None
    while True:
        url = f"{bucket}/?list-type=2&prefix={prefixe}" + (
            "&continuation-token=" + urllib.parse.quote(jeton) if jeton else "")
        x = lire(url).decode()
        cles += re.findall(r"<Key>([^<]+)</Key>", x)
        m = re.search(r"<NextContinuationToken>([^<]+)", x)
        if not m:
            return cles
        jeton = m.group(1)


def openaq():
    for sid, nom in STATIONS.items():
        dossier = os.path.join(D, "openaq", nom)
        os.makedirs(dossier, exist_ok=True)
        cles = [c for an in range(2019, dt.date.today().year + 1)
                for c in lister(OAQ, f"records/csv.gz/locationid={sid}/year={an}/")]
        a_faire = [c for c in cles if not os.path.exists(os.path.join(dossier, os.path.basename(c)))]
        print(f"OpenAQ {nom} : {len(cles)} jours, {len(a_faire)} à télécharger")

        def un(c):
            open(os.path.join(dossier, os.path.basename(c)), "wb").write(lire(f"{OAQ}/{c}"))
        with cf.ThreadPoolExecutor(16) as ex:
            list(ex.map(un, a_faire))
        # un seul fichier horaire par station
        morceaux = [pd.read_csv(os.path.join(dossier, f)) for f in sorted(os.listdir(dossier))]
        h = pd.concat(morceaux)[["datetime", "parameter", "value"]]
        h["datetime"] = pd.to_datetime(h["datetime"], utc=True)
        h = h.pivot_table(index="datetime", columns="parameter", values="value", aggfunc="mean")
        h.to_csv(os.path.join(D, f"pollution_{nom}.csv.gz"))


def ghcn():
    url = "https://noaa-ghcn-pds.s3.amazonaws.com/csv/by_station/FRE00104120.csv"
    g = pd.read_csv(io.BytesIO(lire(url)), header=None, usecols=[1, 2, 3], names=["date", "el", "v"],
                    dtype={"date": str})
    g = g[g.el.isin(["TMAX", "TMIN", "PRCP"]) & (g.date >= "20190101")]
    g = g.pivot_table(index="date", columns="el", values="v") / 10  # dixièmes de °C et de mm
    g.index = pd.to_datetime(g.index)
    g.to_csv(os.path.join(D, "meteo_station_nice.csv"))
    print("GHCN Nice :", g.index.min().date(), "->", g.index.max().date())


def gfs():
    """Vent à 10 m, hauteur de couche limite (00 h et 12 h UTC) et température à 2 m (12 h UTC),
    analyses du modèle NOAA GFS au point de grille de Nice, lues par requêtes partielles (HTTP Range)."""
    chemin = os.path.join(D, "meteo_gfs_nice.csv")
    fait = pd.read_csv(chemin, index_col=0, parse_dates=True) if os.path.exists(chemin) else None
    jours = pd.date_range("2021-01-01", dt.date.today() - dt.timedelta(days=1))
    if fait is not None:
        jours = jours[~jours.isin(fait.index)]
    print(f"GFS : {len(jours)} jours à lire")
    voulus = {"UGRD:10 m above ground": "u", "VGRD:10 m above ground": "v",
              "HPBL:surface": "hcl", "TMP:2 m above ground": "t2m"}

    def un(j):
        val = {}
        for h in ("00", "12"):
            base = f"{GFS}/gfs.{j:%Y%m%d}/{h}/atmos/gfs.t{h}z.pgrb2.0p25.f000"
            try:
                idx = lire(base + ".idx").decode().splitlines()
            except Exception:
                return None
            debuts = [int(l.split(":")[1]) for l in idx]
            for i, l in enumerate(idx):
                cle = ":".join(l.split(":")[3:5])
                if cle in voulus and not (cle.startswith("TMP") and h == "00"):
                    o, fin = debuts[i], debuts[i + 1] - 1
                    g = lire(base, entetes={"Range": f"bytes={o}-{fin}"})
                    val[f"{voulus[cle]}_{h}"] = point(g)
        return (j, val) if len(val) == 7 else None

    lignes = []
    with cf.ThreadPoolExecutor(16) as ex:
        for k, r in enumerate(ex.map(un, jours)):
            if r:
                lignes.append({"date": r[0], **r[1]})
            if k % 200 == 0:
                print("  ", k, "jours")
    if lignes:
        n = pd.DataFrame(lignes).set_index("date")
        n["t2m_12"] -= 273.15
        fait = n if fait is None else pd.concat([fait, n]).sort_index()
        fait.to_csv(chemin)


def gfs_cycle():
    """Cycle journalier moyen : vent et couche limite aux quatre analyses (00, 06, 12, 18 h UTC)
    sur la dernière année complète, pour décrire la brise de mer et de terre."""
    jours = pd.date_range("2025-12-01", "2026-11-30")
    voulus = {"UGRD:10 m above ground": "u", "VGRD:10 m above ground": "v", "HPBL:surface": "hcl"}

    def un(args):
        j, h = args
        base = f"{GFS}/gfs.{j:%Y%m%d}/{h}/atmos/gfs.t{h}z.pgrb2.0p25.f000"
        try:
            idx = lire(base + ".idx").decode().splitlines()
        except Exception:
            return None
        debuts = [int(l.split(":")[1]) for l in idx]
        val = {"date": j, "heure_utc": int(h)}
        for i, l in enumerate(idx):
            cle = ":".join(l.split(":")[3:5])
            if cle in voulus:
                g = lire(base, entetes={"Range": f"bytes={debuts[i]}-{debuts[i + 1] - 1}"})
                val[voulus[cle]] = point(g)
        return val if len(val) == 5 else None

    with cf.ThreadPoolExecutor(16) as ex:
        lignes = [r for r in ex.map(un, [(j, h) for j in jours for h in ("00", "06", "12", "18")]) if r]
    pd.DataFrame(lignes).to_csv(os.path.join(D, "meteo_gfs_cycle.csv"), index=False)
    print("GFS cycle journalier :", len(lignes), "analyses")


def point(grib):
    import eccodes
    h = eccodes.codes_new_from_message(grib)
    try:
        return eccodes.codes_grib_find_nearest(h, NICE[0], NICE[1])[0]["value"]
    finally:
        eccodes.codes_release(h)


def overture():
    """Lieux (commerces, restaurants, entrepôts...) et routes dans l'emprise de Nice.
    Lecture filtrée des fichiers Parquet : seuls les blocs qui touchent l'emprise sont lus."""
    import pyarrow.compute as pc
    import pyarrow.dataset as ds
    import pyarrow.fs as pafs
    import shapely
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    fs = pafs.S3FileSystem(anonymous=True, region="us-west-2", proxy_options=proxy)
    x = lire("https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com/?list-type=2&prefix=release/&delimiter=/").decode()
    rel = sorted(re.findall(r"<Prefix>release/([^<]+)/</Prefix>", x))[-1]
    bb = pc.field("bbox", "xmin") > EMPRISE[0]
    bb &= (pc.field("bbox", "xmax") < EMPRISE[2]) & (pc.field("bbox", "ymin") > EMPRISE[1])
    bb &= pc.field("bbox", "ymax") < EMPRISE[3]

    def lire_theme(theme, colonnes):
        d = ds.dataset(f"overturemaps-us-west-2/release/{rel}/theme={theme}/", filesystem=fs, format="parquet")
        return d.to_table(columns=colonnes, filter=bb).to_pandas()

    p = lire_theme("places/type=place", ["id", "names", "basic_category", "taxonomy", "confidence", "geometry"])
    g = shapely.from_wkb(p.pop("geometry"))
    p["nom"] = p.pop("names").map(lambda n: n["primary"] if n else None)
    p["secteur"] = p.pop("taxonomy").map(lambda t: t["hierarchy"][0] if t and t["hierarchy"] is not None else None)
    p["lon"], p["lat"] = shapely.get_x(g), shapely.get_y(g)
    p.to_csv(os.path.join(D, "overture_lieux_nice.csv"), index=False)

    r = lire_theme("transportation/type=segment", ["id", "subtype", "class", "geometry"])
    r = r[r.subtype == "road"].drop(columns="subtype")
    r["wkt"] = shapely.to_wkt(shapely.from_wkb(r.pop("geometry")), rounding_precision=5)
    r.to_csv(os.path.join(D, "overture_routes_nice.csv"), index=False)
    print(f"Overture {rel} : {len(p)} lieux, {len(r)} tronçons de route")


def tmja():
    """Trafic moyen journalier annuel du réseau national (A8 et A500 autour de Nice), 2022-2024."""
    morceaux = []
    for an in (2022, 2023, 2024):
        url = f"https://raw.githubusercontent.com/Pat0beur/Dataset/HEAD/traffic/donnees/TMJA_{an}.csv"
        t = pd.read_csv(io.BytesIO(lire(url)), sep=";", decimal=",")
        t = t[t.depPrD.astype(str).isin(["6", "06"]) & t.xD.between(1030000, 1060000) & t.yD.between(6280000, 6305000)]
        morceaux.append(t.assign(fichier=an)[["fichier", "route", "prD", "xD", "yD", "anneeMesureTrafic", "TMJA", "ratio_PL"]])
    pd.concat(morceaux).to_csv(os.path.join(D, "tmja_nice.csv"), index=False)
    print("TMJA : A8 et A500 autour de Nice enregistrés")


if __name__ == "__main__":
    os.makedirs(D, exist_ok=True)
    etapes = sys.argv[1:] or ["openaq", "ghcn", "gfs", "gfs_cycle", "overture", "tmja"]
    for e in etapes:
        globals()[e]()
