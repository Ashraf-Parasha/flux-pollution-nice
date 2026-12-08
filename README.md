# Flux de transport, logistique et pollution de l'air à Nice

> **Projet dans le prolongement de mon stage** à l'Institut Méditerranéen du Risque, de l'Environnement et du
> Développement Durable (IMREDD), à Nice, de mai à août 2025. Les données, les calculs et les résultats
> présentés ici ont été produits après le stage, sur données ouvertes.

**Comment optimiser les flux de transport et de logistique à Nice tout en réduisant la pollution de l'air ?**
Séries temporelles · EDP d'advection-diffusion · problème inverse · optimisation linéaire · Python, statsmodels, SciPy, Manim

![NO₂ à la Promenade des Anglais, observé et prévu, et profil horaire](figures/no2_promenade.png)

<sub>Les trous de la courbe sont des interruptions de la station de mesure, laissées telles quelles.</sub>

📄 [Rapport PDF (15 pages)](rapport/rapport.pdf) · 🎬 Vidéo de vulgarisation : [français (3 min 28)](video/flux_nice_video_fr.mp4) · [anglais (3 min 14)](video/flux_nice_video_en.mp4) · 🇬🇧 [Version anglaise de ce projet](https://github.com/Ashraf-Parasha/nice-traffic-pollution)

## Problématique

Problématique de mon stage à l'IMREDD (Nice, mai à août 2025), reprise ici sur données ouvertes. Le trafic de l'A8 augmente,
les livraisons en ville aussi, et la Promenade des Anglais longe la mer avec une brise qui change de sens
dans la journée. **Peut-on mesurer la part du trafic dans la pollution, prévoir son évolution, et réduire
l'exposition des riverains sans retirer de véhicules ?**

## Réponse en une ligne

Le NO₂ de la Promenade a été **divisé par deux depuis 2019** (37,1 → 18,3 µg/m³), environ −10 % par an à
météo égale, malgré un trafic en hausse. Le confinement de 2020 montre que le trafic pèse **au moins 57 %**
du NO₂ en bord d'axe. Et simplement **déplacer les livraisons vers les heures où l'air se disperse le mieux**
réduit l'exposition des riverains de **37 %** sur la Promenade, sans retirer un seul véhicule.

## Données et sources (gratuites, sans inscription)

- **Pollution** : mesures horaires AtmoSud des stations Nice Promenade des Anglais (trafic) et Nice Arson
  (fond urbain), 2019-2026, via l'archive publique [OpenAQ sur AWS](https://registry.opendata.aws/openaq/).
- **Météo** : analyses du modèle [NOAA GFS](https://registry.opendata.aws/noaa-gfs-bdp-pds/) (vent à 10 m,
  hauteur de couche limite) et station [NOAA GHCN-Daily](https://registry.opendata.aws/noaa-ghcn/) de Nice-aéroport.
- **Trafic** : TMJA du réseau routier national 2022-2024 (ministère des Transports), via le miroir `Pat0beur/Dataset`.
- **Activités et routes** : [Overture Maps](https://overturemaps.org) (licence ouverte).

Aucun comptage horaire du trafic niçois n'étant publié en accès libre, le trafic est lu à travers le NO₂.

## Méthode

1. **Séries temporelles** (`series.py`) : décomposition MSTL (cycles de 24 h et 168 h), régression
   log-linéaire de correction météo (ventilation, pluie, température, calendrier, erreurs de Newey-West),
   effet des confinements, prévision SARIMAX(1,0,0)×(1,0,0)₁₂ jusqu'en 2030.
2. **EDP** (`edp_optim.py`) : advection-diffusion 1D en travers de la Promenade, forcée par la brise et la
   couche limite, schéma d'Euler implicite décentré (M-matrice, positivité garantie) ; fonction de Green
   discrète ; **problème inverse** par moindres carrés positifs régularisés pour retrouver le profil horaire des émissions (R² 0,91).
3. **Optimisation** (`edp_optim.py`) : programme linéaire (HiGHS) qui répartit les livraisons entre créneaux
   horaires pour minimiser l'exposition, sous contraintes de volume, de capacité et d'horaires autorisés.
4. **Scénarios** (`scenarios.py`) : flux de l'A8, NO₂ 2030 selon les leviers, carte des activités.

## Résultats

| Indicateur | Valeur |
|---|---|
| NO₂ annuel, station Promenade des Anglais | 37,1 µg/m³ (2019) → **18,3 µg/m³** (2026) |
| Tendance à météo constante | **−10,1 % par an** (IC 95 % : −8,9 à −11,2 %) |
| Trafic de l'A8 au droit de Nice (TMJA 2024) | 83 427 véhicules/jour, +1,9 % sur un an |
| Effet du 1er confinement de 2020 | NO₂ −57 %, PM2,5 non significatif, ozone +16 % |
| Part du trafic dans le NO₂ en bord d'axe | au moins 57 % |
| Prévision SARIMAX 2030 | 11,9 µg/m³ (IC 95 % : 9,1 à 15,3) ; MAE 1,0 contre 2,4 pour la prévision naïve |
| Livraisons aux heures optimales (même volume) | exposition **−37 %** (Promenade), −12 % (rue intérieure) |

![Activités et réseau routier de Nice](figures/carte_activites.png)

## Limites

- Le trafic n'est pas mesuré directement mais lu à travers le NO₂.
- L'EDP est unidimensionnelle (coupe en travers de la Promenade).
- La part des livraisons dans les émissions (30 %) est une hypothèse, testée entre 20 et 40 %.
- La prévision prolonge une tendance qui finira par s'aplatir.

Détails dans la partie 6 du rapport.

## Reproduire

```bash
pip install -r requirements.txt
python telecharger.py   # données -> donnees/ (relancer = mise à jour des jours manquants)
python series.py        # séries temporelles -> results.json, tables/, rapport/donnees/
python edp_optim.py     # EDP, problème inverse, optimisation (environ 1 min)
python scenarios.py     # scénarios 2030, figures/carte_activites.pdf
python figure_readme.py # figure de ce README
cd rapport && pdflatex rapport.tex && pdflatex rapport.tex
```

Vidéo (facultatif, Manim) :

```bash
cd video
LANGUE=fr manim -r 1920,1080 --fps 30 -o flux_nice_fr scene_flux_nice.py Video
LANGUE=en manim -r 1920,1080 --fps 30 -o flux_nice_en scene_flux_nice.py Video
python musique.py <durée en s>   # nappe sonore synthétisée en NumPy, libre de droits
```

## Structure du dépôt

| Fichier | Rôle |
|---|---|
| `telecharger.py` | Téléchargement des mesures OpenAQ, de la météo GFS et GHCN, d'Overture Maps |
| `series.py` | MSTL, correction météo, confinements, SARIMAX |
| `edp_optim.py` | EDP d'advection-diffusion, problème inverse, programme linéaire des livraisons |
| `scenarios.py` | Scénarios 2030 et carte des activités |
| `donnees/` | Données préparées (pollution, météo, trafic, lieux et routes) |
| `video/` | Vidéo de vulgarisation bilingue, sa scène et sa musique |
| `rapport/` | Rapport de 15 pages et sa source LaTeX |

---

Bilal Ashraf · Master en Ingénierie Mathématique, Université Côte d'Azur
