# Flux de transport, logistique et pollution de l'air à Nice

> **Projet dans le prolongement de mon stage** à l'Institut Méditerranéen du Risque, de l'Environnement et du
> Développement Durable (IMREDD), à Nice, de mai à août 2025. Les données, les calculs et les résultats
> présentés ici ont été produits après le stage, sur données ouvertes.

**Comment optimiser les flux de transport et de logistique à Nice tout en réduisant la pollution de l'air ?**
Séries temporelles · EDP d'advection-diffusion · problème inverse · optimisation linéaire · Python, statsmodels, SciPy, Manim

![NO₂ à la Promenade des Anglais, observé et prévu, et profil horaire](figures/no2_promenade.png)

<sub>Les trous de la courbe sont des interruptions de la station de mesure, laissées telles quelles.</sub>

📄 [Rapport PDF (16 pages)](rapport/rapport.pdf) · 🎬 Vidéo de vulgarisation : [français (3 min 28)](video/flux_nice_video_fr.mp4) · [anglais (3 min 14)](video/flux_nice_video_en.mp4) · 🇬🇧 [Version anglaise de ce projet](https://github.com/Ashraf-Parasha/nice-traffic-pollution)

## Du stage à l’étude sur données ouvertes

Le stage de 2025 à l’IMREDD portait sur les flux de transport. En 2026, j’ai repris la question avec des données ouvertes pour étudier un levier concret. À volume de livraisons constant, comment le choix des horaires modifie-t-il l’exposition le long de la Promenade des Anglais ?

## Résultat principal

Dans la simulation, répartir les livraisons entre **5 h et 22 h** réduit de **36,7 %** l’exposition aux émissions locales côté habitations. Sur la même période, la concentration moyenne de NO₂ au capteur routier **augmente de 8,1 %**. Ces deux indicateurs décrivent des endroits et des sources différents. Un essai sur le terrain devrait mesurer les deux avant de recommander un changement d’horaires.

## Données et sources (gratuites, sans inscription)

- **Pollution** : mesures horaires AtmoSud des stations Nice Promenade des Anglais (trafic) et Nice Arson
  (fond urbain), 2019-2026, via l'archive publique [OpenAQ sur AWS](https://registry.opendata.aws/openaq/).
- **Météo** : analyses du modèle [NOAA GFS](https://registry.opendata.aws/noaa-gfs-bdp-pds/) (vent à 10 m,
  hauteur de couche limite) et station [NOAA GHCN-Daily](https://registry.opendata.aws/noaa-ghcn/) de Nice-aéroport.
- **Trafic** : TMJA du réseau routier national 2022-2024 (ministère des Transports), via le miroir `Pat0beur/Dataset`.
- **Activités et routes** : [Overture Maps](https://overturemaps.org) (licence ouverte).

La série ne contient pas de comptage horaire local sur la Promenade. Le NO₂ sert d’indicateur indirect de la circulation. Il dépend aussi de la météo et des émissions par véhicule.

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
| NO₂ moyen à la station Promenade | 37,1 µg/m³ en 2019 et **18,3 µg/m³** sur la partie disponible de 2026, jusqu’au 22 novembre |
| Tendance après correction météo | **−10,1 % par an** (intervalle à 95 % de −11,2 à −8,9 %) |
| Trafic sur l’A8 au droit de Nice en 2024 | 83 427 véhicules par jour, en hausse de 1,9 % sur un an |
| Premier confinement de 2020 | Baisse de 57 % du NO₂, variation non significative des PM₂,₅ et hausse de 16 % de l’ozone |
| Part du trafic dans le NO₂ en bord d’axe | Hypothèse de 57 % pour les scénarios. Plusieurs activités ont ralenti en même temps pendant le confinement. |
| Projection SARIMAX pour 2030 | **12,3 µg/m³** si la tendance se poursuit, ou 10,8 µg/m³ dans le scénario combiné |
| Livraisons de 5 h à 22 h sur la Promenade | **−36,7 %** d’exposition locale côté habitations et **+8,1 %** de NO₂ au capteur |

### Vérification de la prévision

Les deux ajustements SARIMAX ont convergé en 75 et 82 itérations. Le script s’arrête si la convergence échoue. Sur les 21 mois de test disponibles en 2025 et 2026, l’erreur absolue moyenne est de 1,06 µg/m³. Seuls 16 de ces mois disposent d’une observation un an plus tôt. Sur ces **16 mois communs**, l’erreur du modèle est de **0,93 µg/m³**, contre **2,41 µg/m³** pour la prévision qui reprend la valeur de l’année précédente.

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
# Utiliser les données fournies jusqu’au 22 novembre 2026.
# Pour une nouvelle étude seulement, python telecharger.py actualise les données.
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
| `rapport/` | Rapport de 16 pages et sa source LaTeX |

---

Bilal Ashraf · Master en Ingénierie Mathématique, Université Côte d'Azur
