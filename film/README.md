# Film Manim, 1 min 55 s

Les commandes suivantes partent du dossier qui contient analyse.py et resultats.json. Installer Manim Community 0.22.1, FFmpeg et les polices Lato et TeX Gyre Pagella. Les sous-titres contiennent deux lignes par séquence, d’abord le français puis l’anglais. La barre verticale marque un saut de ligne.

    mkdir -p preview/en
    LANG_CODE=fr manim --media_dir film-fr -r 1280,720 --fps 24 film/metro.py Metro
    LANG_CODE=en manim --media_dir film-en -r 1280,720 --fps 24 film/metro.py Metro
    python film/montage.py

Le montage dépose les vidéos, miniatures et pistes WebVTT dans preview/ et preview/en/. La scène s’appuie sur les chiffres de resultats.json. Le paysage est une illustration. Mettre à jour le texte des sous-titres si les données changent.

Musique de fond — Erik Satie, Gymnopédie nº 1, Robin Alciatore au piano, Musopen. [Enregistrement du domaine public sur Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Erik_Satie_-_gymnopedies_-_la_1_ere._lent_et_douloureux.ogg). Extrait de 115 s avec adaptation du niveau et fondus.
