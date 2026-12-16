# Optimisation des flux de transport et de la qualité de l’air à Nice

## Stage à l’IMREDD — 2025

**Mai–août 2025 · Nice**
Pendant mon stage, j’ai cartographié les déplacements, étudié les variations saisonnières du trafic et modélisé les liens entre transport et pollution. La première partie du [rapport PDF](rapport/rapport.pdf) présente ces missions.

## Étude personnelle de 2026

**Comment optimiser les flux de transport à Nice pour améliorer la qualité de l’air ?**

J’ai ensuite repris cette question à l’échelle des 51 communes de la métropole. J’ai croisé les déplacements domicile-travail, les observations d’AtmoSud et la météo pour étudier un levier concret, les horaires de livraison.

Dans un scénario de 100 livraisons fictives, j’en décale 30 de deux heures au plus. Les horaires choisis avec les vents de 2024 réduisent de 14,1 % l’indice simulé côté habitations avec les vents de 2025. Seul un essai sur le terrain permettrait de mesurer l’effet sur le NO₂.

[Vidéo Manim de 1 min 55](video/flux_nice_video_fr.mp4) · [Sous-titres](video/flux_nice_video_fr.fr.vtt) · [LaTeX](rapport/rapport.tex) · [Python](analyse.py) · [Données et sources](SOURCES.md) · [English edition](https://github.com/Ashraf-Parasha/nice-traffic-pollution)

Les [sources du film](film/README.md) utilisent les résultats de cette édition. La [première étude](archive/etude-initiale/) est conservée séparément.

## Reproduire les résultats

Depuis la racine du dépôt, utiliser les extraits fournis dans le dossier `data`. Avec Python 3.12 dans un environnement virtuel, exécuter les commandes suivantes.

    python -m pip install -r requirements.txt
    python analyse.py
    python figures.py
    python verifier.py

Les trois scripts fonctionnent hors ligne une fois les bibliothèques installées. Les résultats publiés sont déjà inclus. Le premier programme recalcule les statistiques, prévoit le NO₂, résout l’équation de dispersion par son noyau gaussien puis affecte les 100 livraisons par programmation linéaire en nombres entiers. Le deuxième génère les figures vectorielles. Le troisième vérifie les contraintes et les résultats du rapport.

* resultats.json contient les parts en pourcentages, les 33 scénarios et les indicateurs. La clé 2_30 correspond à un décalage d’au plus deux heures, avec au plus 30 livraisons décalées. Les variations sont signées en pourcentage. L’indice porte sur un traceur, pas sur une concentration réelle de NO₂.
* affectation.csv contient la matrice des décisions. Les lignes sont les heures initiales et les colonnes les heures retenues.
* previsions.csv contient les prévisions à une heure et les valeurs observées en 2025, en µg/m³. Les horodatages sont en UTC.
* SOURCES.md décrit les données et le script optionnel extraire.py.

## Compiler les documents

Les figures sont déjà fournies dans rapport/figures. Ouvrir rapport/rapport.tex dans un projet LaTeX avec le fichier rapport-ash.sty et le dossier figures, ou lancer deux fois pdflatex rapport.tex dans rapport/. Utiliser pdfLaTeX avec les modules de TeX Live pour le français, Latin Modern, TikZ, pgfplots et tcolorbox. Les nombres du texte sont ceux de cette édition et doivent être revus en cas de changement de données.
