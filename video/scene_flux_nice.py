"""
Vidéo de vulgarisation (environ 4 min 30) du projet « flux de transport et pollution à Nice ».
Fond bleu nuit, sous-titres incrustés, pas de voix off. Deux langues, même animation.

Rendu (depuis ce dossier, après les scripts d'analyse) :
    LANGUE=fr manim -r 1920,1080 --fps 30 -o flux_nice_fr scene_flux_nice.py Video
    LANGUE=en manim -r 1920,1080 --fps 30 -o flux_nice_en scene_flux_nice.py Video
puis la nappe sonore : python musique.py <durée> et l'assemblage ffmpeg (voir README).
"""
import json
import os
import re
import textwrap

import numpy as np
import pandas as pd
from manim import *

L = os.environ.get("LANGUE", "fr")
NUIT, OR, BLANC = "#0B1A33", "#FFD23F", "#FFFFFF"
BLEU, ORANGE, VERT, PRUNE, GRIS, CYAN = "#4FA3E0", "#F0A04B", "#3CC497", "#E0559B", "#A8AEB8", "#5CE1E6"
MER, SABLE, ROUTE = "#123E6B", "#C9B37E", "#3A3F4A"
FONT = "DejaVu Sans"
D = "../rapport/donnees/"
R = json.load(open("../results.json"))
S, E, SC = R["series"], R["edp_optimisation"], R["scenarios_2030"]

PROF = pd.read_csv(D + "profil_horaire.dat", sep=" ")
CONF = pd.read_csv(D + "confinement.dat", sep=" ")
OBS = pd.read_csv(D + "prevision_obs.dat", sep=" ")
PRE = pd.read_csv(D + "prevision.dat", sep=" ")
EXPO = pd.read_csv(D + "expo_unitaire.dat", sep=" ")
OPT = pd.read_csv(D + "optim_promenade_elargi_5_22.dat", sep=" ")
CARTE = pd.read_csv(D + "carte_hx.dat", sep=" ", header=None, names=["h", "x", "c"])
FORC = pd.read_csv(D + "forcage.dat", sep=" ")


def tr(fr, en):
    return fr if L == "fr" else en


def n(x, d=0):
    s = f"{x:,.{d}f}"
    return s.replace(",", "\u202f").replace(".", ",") if L == "fr" else s


def pc(x):
    return f"{n(x)}\u00a0%" if L == "fr" else f"{n(x)}%"


def T_(txt, size=26, color=BLANC, **kw):
    return Text(txt, font=FONT, font_size=size, color=color, **kw)


def carte_texte(lignes, size=24, stroke=GRIS):
    g = VGroup(*[T_(l, size, c) for l, c in lignes]).arrange(DOWN, aligned_edge=LEFT, buff=0.16)
    box = RoundedRectangle(corner_radius=0.12, width=g.width + 0.6, height=g.height + 0.45,
                           fill_color="#000000", fill_opacity=0.4, stroke_color=stroke, stroke_width=1.5)
    return VGroup(box, g)


class Video(Scene):
    # ------------------------------------------------------------ outils
    def say(self, fr, en, *anims, rt=None, extra=0.0):
        """Sous-titre de deux lignes au plus ; durée de lecture d'environ 16 caractères par seconde."""
        txt = tr(fr, en)
        duree = max(3.0, len(txt) / 16) + extra
        if getattr(self, "_sub", None) is not None:
            self.remove(self._sub)
        txt = re.sub(r"(\d) (\d{3})", "\\1\u00a0\\2", txt)
        lignes = textwrap.wrap(txt, 70)
        assert len(lignes) <= 2, txt
        text = VGroup(*[T_(l, 25) for l in lignes]).arrange(DOWN, buff=0.1)
        box = RoundedRectangle(corner_radius=0.12, width=text.width + 0.6, height=text.height + 0.32,
                               fill_color="#000000", fill_opacity=0.62, stroke_width=0)
        self._sub = VGroup(box, text).to_edge(DOWN, buff=0.25)
        self.add(self._sub)
        if anims:
            r = rt or min(duree * 0.7, 3.0)
            self.play(*anims, run_time=r)
            duree -= r
        if duree > 0:
            self.wait(duree)

    def chapitre(self, k, fr, en):
        self.vider()
        c = T_(f"{k} · {tr(fr, en)}", 24, OR).to_corner(UL, buff=0.35)
        anims = [FadeIn(c)]
        if getattr(self, "_chap", None) is not None:
            anims.append(FadeOut(self._chap))
        self.play(*anims, run_time=0.6)
        self._chap = c

    def vider(self):
        garde = {getattr(self, "_chap", None), getattr(self, "_sub", None)}
        objets = [m for m in self.mobjects if m not in garde]
        if objets:
            self.play(*[FadeOut(m) for m in objets], run_time=0.6)

    def construct(self):
        self.camera.background_color = NUIT
        self.intro()
        self.rythme()
        self.tendance()
        self.confinement()
        self.prevision()
        self.physique()
        self.livraisons()
        self.conclusion()

    # ------------------------------------------------------------ décor : coupe de la Promenade
    def decor(self, y0=-1.2):
        mer = Rectangle(width=5.2, height=0.5, fill_color=MER, fill_opacity=1, stroke_width=0).move_to([-4.5, y0 - 0.25, 0])
        vagues = VGroup(*[FunctionGraph(lambda x, k=k: y0 - 0.12 + 0.04 * np.sin(6 * x + k), x_range=[-7.1, -1.9],
                                        color="#2C6FA8", stroke_width=2) for k in range(2)])
        plage = Rectangle(width=0.3, height=0.5, fill_color=SABLE, fill_opacity=1, stroke_width=0).move_to([-1.75, y0 - 0.25, 0])
        route = Rectangle(width=0.9, height=0.5, fill_color=ROUTE, fill_opacity=1, stroke_width=0).move_to([-1.15, y0 - 0.25, 0])
        sol = Rectangle(width=6.5, height=0.5, fill_color="#26324A", fill_opacity=1, stroke_width=0).move_to([2.55, y0 - 0.25, 0])
        rng = np.random.default_rng(3)
        imm = VGroup()
        for k in range(11):
            h = rng.uniform(0.7, 1.7)
            b = Rectangle(width=0.42, height=h, fill_color="#33415C", fill_opacity=1, stroke_color="#4A5A7A", stroke_width=1)
            b.move_to([-0.2 + 0.55 * k, y0 + h / 2, 0])
            fen = VGroup(*[Square(0.07, fill_color=OR, fill_opacity=0.7 if rng.random() < 0.5 else 0.1, stroke_width=0)
                           .move_to(b.get_bottom() + UP * (0.25 + 0.25 * j) + RIGHT * dx)
                           for j in range(int(h / 0.25) - 1) for dx in (-0.09, 0.09)])
            imm.add(VGroup(b, fen))
        return VGroup(mer, vagues, plage, route, sol, imm)

    # ------------------------------------------------------------ 0. introduction
    def intro(self):
        titre = T_(tr("Respirer sur la Promenade", "Breathing on the Promenade"), 54).shift(UP * 1.6)
        sous = T_(tr("Flux de transport, livraisons et pollution de l'air à Nice",
                     "Traffic, deliveries and air pollution in Nice"), 26, GRIS).next_to(titre, DOWN, 0.35)
        dec = self.decor()
        voitures = VGroup(*[RoundedRectangle(corner_radius=0.03, width=0.16, height=0.08, fill_color=c, fill_opacity=1,
                                             stroke_width=0).move_to([-1.15 + dx, -1.33, 0])
                            for dx, c in ((-0.3, "#FF6B6B"), (0.05, BLEU), (0.3, OR))])
        self.play(Write(titre), FadeIn(sous), run_time=2)
        self.play(FadeIn(dec), FadeIn(voitures), run_time=1.5)
        self.say("Nice vit sur une bande étroite, entre la mer et les collines.",
                 "Nice lives on a narrow strip between the sea and the hills.")
        self.say("Habitants, touristes et camionnettes de livraison empruntent les mêmes axes.",
                 "Residents, tourists and delivery vans all share the same roads.",
                 voitures.animate.shift(RIGHT * 0.25), rt=2)
        gaz = VGroup(*[Circle(radius=0.05 + 0.03 * k, color=GRIS, fill_opacity=0.25, stroke_width=0)
                       .move_to([-1.15 + 0.15 * np.cos(k), -0.9 + 0.18 * k, 0]) for k in range(6)])
        no2 = T_("NO₂", 34, ORANGE).move_to([-1.0, 0.7, 0])
        self.say("Les moteurs rejettent du dioxyde d'azote, le NO₂, un gaz qui irrite les poumons.",
                 "Engines release nitrogen dioxide, NO₂, a gas that irritates the lungs.",
                 FadeIn(gaz, lag_ratio=0.2), Write(no2))
        q = T_(tr("Comment organiser les flux pour moins polluer ?",
                  "How can traffic be organised to pollute less?"), 32, OR).shift(UP * 2.9)
        self.play(FadeOut(titre), FadeOut(sous), run_time=0.5)
        self.say("La question : comment organiser les transports et les livraisons pour moins polluer ?",
                 "The question: how should transport and deliveries be organised to pollute less?",
                 FadeIn(q))
        self.say("Pour y répondre, on part de mesures réelles de l'air, heure par heure, depuis 2019.",
                 "To answer it, we start from real hourly air measurements going back to 2019.")

    # ------------------------------------------------------------ 1. le rythme d'une journée
    def rythme(self):
        self.chapitre(1, "Le rythme de la ville", "The city's rhythm")
        ax = Axes(x_range=[0, 24, 4], y_range=[0, 42, 10], x_length=9.5, y_length=4.4,
                  axis_config={"color": GRIS, "include_numbers": False}, tips=False).shift(UP * 0.4)
        xl = VGroup(*[T_(f"{h} h" if L == "fr" else f"{h}:00", 18, GRIS).next_to(ax.c2p(h, 0), DOWN, 0.12) for h in range(0, 25, 4)])
        yl = VGroup(*[T_(str(v), 18, GRIS).next_to(ax.c2p(0, v), LEFT, 0.12) for v in (10, 20, 30, 40)])
        unite = T_("µg/m³", 18, GRIS).next_to(ax.c2p(0, 42), UP, 0.1)
        h = PROF.h.values

        def courbe(col, c, w=5):
            return ax.plot_line_graph(h, PROF[col].values, line_color=c, stroke_width=w, add_vertex_dots=False)
        sem, dim = courbe("sem", ORANGE), courbe("dim", CYAN)
        lab_s = T_(tr("jours de semaine", "weekdays"), 20, ORANGE).next_to(ax.c2p(19, PROF["sem"].max()), UP, 0.1)
        lab_d = T_(tr("dimanche", "Sunday"), 20, CYAN).next_to(ax.c2p(13, PROF["dim"][13]), DOWN, 0.15)
        self.play(Create(ax), FadeIn(xl), FadeIn(yl), FadeIn(unite), run_time=1)
        self.say("À la station de la Promenade des Anglais, le NO₂ suit l'agenda de la ville.",
                 "At the Promenade des Anglais station, NO₂ follows the city's daily schedule.",
                 Create(sem), FadeIn(lab_s), rt=2.5)
        self.say("Presque rien à 5 h du matin, puis la pointe du matin, et un pic vers 19 h.",
                 "Almost nothing at 5 a.m., then the morning rush, and a peak around 7 p.m.")
        self.say(f"Le dimanche, avec moins de voitures, la courbe s'abaisse d'environ un quart.",
                 f"On Sundays, with fewer cars, the curve drops by about a quarter.",
                 Create(dim), FadeIn(lab_d), rt=2.5)
        self.say("Le trafic laisse donc une signature très nette dans l'air.",
                 "So traffic leaves a very clear fingerprint in the air.")

    # ------------------------------------------------------------ 2. la tendance depuis 2019
    def tendance(self):
        self.chapitre(2, "Moins de pollution, plus de trafic", "Less pollution, more traffic")
        obs = S["prevision"]["observe_annuel"]
        ans = [str(a) for a in range(2019, 2027)]
        ax = Axes(x_range=[2018.4, 2026.6, 1], y_range=[0, 40, 10], x_length=9, y_length=4.2,
                  axis_config={"color": GRIS}, tips=False).shift(UP * 0.5 + LEFT * 0.3)
        barres = VGroup()
        for a in ans:
            v = obs[a]
            b = Rectangle(width=0.62, height=ax.c2p(0, v)[1] - ax.c2p(0, 0)[1], fill_color=ORANGE, fill_opacity=0.85,
                          stroke_width=0)
            b.move_to(ax.c2p(int(a), v / 2))
            barres.add(VGroup(b, T_(n(v, 1), 18).next_to(b, UP, 0.08), T_(a, 17, GRIS).next_to(ax.c2p(int(a), 0), DOWN, 0.12)))
        self.play(Create(ax.x_axis), run_time=0.5)
        self.say("Bonne nouvelle : le NO₂ moyen de la Promenade a été divisé par deux depuis 2019.",
                 "Good news: average NO₂ on the Promenade has halved since 2019.",
                 LaggedStart(*[GrowFromEdge(b, DOWN) for b in barres], lag_ratio=0.2), rt=3)
        trafic = VGroup(T_(tr("Trafic sur l'A8 à Nice", "Traffic on the A8 at Nice"), 22, CYAN),
                        T_(tr(f"{n(SC['flux']['tmja_2024']['190'])} véhicules par jour, en hausse",
                              f"{n(SC['flux']['tmja_2024']['190'])} vehicles a day, and rising"), 22, CYAN))
        trafic.arrange(DOWN, aligned_edge=LEFT, buff=0.1).to_corner(UR, buff=0.6).shift(DOWN * 0.5)
        self.say("Pourtant, il n'y a pas moins de voitures : le trafic de l'autoroute continue d'augmenter.",
                 "Yet there are no fewer cars: motorway traffic keeps growing.",
                 FadeIn(trafic, shift=LEFT))
        self.say("La baisse vient des moteurs : chaque véhicule pollue environ 11 % de moins chaque année.",
                 "The drop comes from engines: each vehicle pollutes about 11% less every year.")
        self.say("Une fois corrigée de la météo, la tendance est nette : moins 10 % par an.",
                 "Once the weather is taken out, the trend is clear: down 10% a year.")

    # ------------------------------------------------------------ 3. le confinement
    def confinement(self):
        self.chapitre(3, "2020 : l'expérience naturelle", "2020: a natural experiment")
        c = CONF.dropna(subset=["no2_P"])
        ax = Axes(x_range=[-30, 210, 30], y_range=[0, 80, 20], x_length=10, y_length=4.2,
                  axis_config={"color": GRIS}, tips=False).shift(UP * 0.5)
        mois = VGroup(*[T_(m_, 17, GRIS).next_to(ax.c2p(j, 0), DOWN, 0.12)
                        for j, m_ in zip([0, 31, 60, 91, 121, 152, 182],
                                         tr("janv févr mars avr mai juin juil", "Jan Feb Mar Apr May Jun Jul").split())])
        zone = Rectangle(width=ax.c2p(130, 0)[0] - ax.c2p(76, 0)[0], height=4.2, fill_color=GRIS, fill_opacity=0.15,
                         stroke_width=0).move_to([(ax.c2p(76, 0)[0] + ax.c2p(130, 0)[0]) / 2, ax.c2p(0, 40)[1], 0])
        zl = T_(tr("confinement", "lockdown"), 20, GRIS).next_to(zone, UP, 0.05)
        r19 = CONF.dropna(subset=["no2_P_2019"])
        l19 = ax.plot_line_graph(r19.jour.values, r19.no2_P_2019.values, line_color=GRIS, stroke_width=3, add_vertex_dots=False)
        l20 = ax.plot_line_graph(c.jour.values, c.no2_P.values, line_color=ORANGE, stroke_width=5, add_vertex_dots=False)
        o3 = CONF.dropna(subset=["o3_A"])
        lo3 = ax.plot_line_graph(o3.jour.values, o3.o3_A.values, line_color=VERT, stroke_width=3, add_vertex_dots=False)
        leg = VGroup(VGroup(Line(ORIGIN, RIGHT * 0.4, color=ORANGE, stroke_width=5), T_(tr("NO₂ 2020", "NO₂ 2020"), 18)).arrange(RIGHT, buff=0.1),
                     VGroup(Line(ORIGIN, RIGHT * 0.4, color=GRIS), T_(tr("NO₂ 2019, même période", "NO₂ 2019, same period"), 18)).arrange(RIGHT, buff=0.1),
                     VGroup(Line(ORIGIN, RIGHT * 0.4, color=VERT), T_(tr("ozone 2020", "ozone 2020"), 18)).arrange(RIGHT, buff=0.1))
        leg.arrange(DOWN, aligned_edge=LEFT, buff=0.08).to_corner(UR, buff=0.5).shift(DOWN * 0.4)
        yl = VGroup(*[T_(str(v), 17, GRIS).next_to(ax.c2p(-30, v), LEFT, 0.1) for v in (20, 40, 60, 80)],
                    T_("µg/m³", 17, GRIS).next_to(ax.c2p(-30, 80), UP, 0.15))
        self.play(Create(ax), FadeIn(mois), FadeIn(yl), run_time=1)
        self.say("Au printemps 2020, le confinement vide les rues du jour au lendemain.",
                 "In spring 2020, lockdown emptied the streets overnight.",
                 FadeIn(zone), FadeIn(zl), Create(l19), rt=2)
        self.say("C'est une expérience grandeur nature : le trafic s'arrête, la mer et le soleil restent.",
                 "It is a real-life experiment: traffic stops, while the sea and the sun stay the same.",
                 Create(l20), FadeIn(leg[:2]), rt=3)
        chiffre = T_(f"−{pc(-100 * S['confinement']['no2_P']['effet'])}", 56, ORANGE)
        chiffre = VGroup(BackgroundRectangle(chiffre, color=NUIT, fill_opacity=0.85, buff=0.12), chiffre).move_to(ax.c2p(103, 64))
        self.say("À météo égale, le NO₂ plonge de 57 %. Le trafic en explique donc au moins 57 %.",
                 "With the weather held equal, NO₂ falls by 57%. So traffic causes at least 57% of it.",
                 FadeIn(chiffre, scale=1.4))
        self.say("Autre leçon : les particules fines ne baissent pas, et l'ozone monte même un peu.",
                 "Another lesson: fine particles do not fall, and ozone even rises a little.",
                 FadeOut(chiffre), Create(lo3), FadeIn(leg[2]), rt=2)

    # ------------------------------------------------------------ 4. prévision
    def prevision(self):
        self.chapitre(4, "Et en 2030 ?", "What about 2030?")
        ax = Axes(x_range=[2019, 2031, 1], y_range=[0, 50, 10], x_length=10.5, y_length=4.2,
                  axis_config={"color": GRIS}, tips=False).shift(UP * 0.5)
        ans = VGroup(*[T_(str(a), 16, GRIS).next_to(ax.c2p(a, 0), DOWN, 0.12) for a in range(2019, 2031, 2)])
        o = OBS.dropna()
        lo = ax.plot_line_graph(o.mois.values, o.obs.values, line_color=ORANGE, stroke_width=3, add_vertex_dots=False)
        pts_h = [ax.c2p(x, y) for x, y in zip(PRE.mois, PRE.haut)]
        pts_b = [ax.c2p(x, y) for x, y in zip(PRE.mois[::-1], PRE.bas[::-1])]
        fan = Polygon(*pts_h, *pts_b, fill_color=BLEU, fill_opacity=0.3, stroke_width=0)
        lp = ax.plot_line_graph(PRE.mois.values, PRE.moy.values, line_color=BLEU, stroke_width=4, add_vertex_dots=False)
        ue = DashedLine(ax.c2p(2019, 20), ax.c2p(2031, 20), color=PRUNE)
        oms = DashedLine(ax.c2p(2019, 10), ax.c2p(2031, 10), color=VERT)
        lue = T_(tr("limite européenne 2030", "EU limit from 2030"), 18, PRUNE).next_to(ax.c2p(2019.2, 20), UP, 0.05, aligned_edge=LEFT)
        loms = T_(tr("repère de l'OMS", "WHO guideline"), 18, VERT).next_to(ax.c2p(2019.2, 10), DOWN, 0.05, aligned_edge=LEFT)
        yl = VGroup(*[T_(str(v), 17, GRIS).next_to(ax.c2p(2019, v), LEFT, 0.1) for v in (10, 20, 30, 40, 50)],
                    T_("µg/m³", 17, GRIS).next_to(ax.c2p(2019, 50), UP, 0.15))
        self.play(Create(ax), FadeIn(ans), FadeIn(yl), Create(lo), run_time=2)
        self.say("Un modèle de séries temporelles apprend la tendance et les saisons de ces mesures.",
                 "A time-series model learns the trend and the seasons in these measurements.")
        self.say("Testé sur 2025 et 2026, il se trompe en moyenne d'à peine 1 µg/m³ par mois.",
                 "Tested on 2025 and 2026, it is off by barely 1 µg/m³ per month on average.")
        a30 = SC["no2_tendanciel"]
        val = T_(f"2030 : {n(a30, 1)} µg/m³" if L == "fr" else f"2030: {n(a30, 1)} µg/m³", 30, BLEU).move_to(ax.c2p(2028.3, 32))
        self.say("Prolongé, il prévoit environ 12 µg/m³ en 2030, avec une marge d'incertitude.",
                 "Extended forward, it forecasts about 12 µg/m³ in 2030, with a margin of uncertainty.",
                 FadeIn(fan), Create(lp), FadeIn(val), rt=3)
        self.say("C'est sous la future limite européenne, mais encore au-dessus du repère de l'OMS.",
                 "That is below the future EU limit, but still above the WHO guideline.",
                 Create(ue), Create(oms), FadeIn(lue), FadeIn(loms), rt=2)
        self.say("Le progrès des moteurs ne suffira pas : il faut aussi organiser les flux.",
                 "Cleaner engines will not be enough: traffic itself has to be organised.")

    # ------------------------------------------------------------ 5. la physique : brise et couche d'air
    def physique(self):
        self.chapitre(5, "Le même gramme ne pèse pas pareil", "Not every gram counts the same")
        y0 = -1.2
        dec = self.decor(y0)
        self.play(FadeIn(dec), run_time=1)
        xs = np.sort(CARTE.x.unique())
        SX = 0.0045  # échelle : 1 m = 0,0045 unité d'écran ; la route commence en x = -1,6

        def x_ecran(x):
            return -1.6 + x * SX

        t = ValueTracker(6.0)

        def panache():
            h = t.get_value() % 24
            h0, h1 = int(h), (int(h) + 1) % 24
            w = h - int(h)
            c0 = CARTE[CARTE.h == h0].set_index("x").c.reindex(xs).values
            c1 = CARTE[CARTE.h == h1].set_index("x").c.reindex(xs).values
            c = (1 - w) * c0 + w * c1 - 13.6
            haut = np.clip(c, 0, None) * 0.07
            pts = [[x_ecran(x), y0 + hh, 0] for x, hh in zip(xs, haut)]
            poly = Polygon([x_ecran(xs[0]), y0, 0], *pts, [x_ecran(xs[-1]), y0, 0], stroke_width=0,
                           fill_color=PRUNE, fill_opacity=0.55)
            return poly

        def vent():
            h = t.get_value() % 24
            u = float(np.interp(h, FORC.h, FORC.u, period=24))
            a = Arrow([-4.2 - 0.6 * u, 2.0, 0], [-4.2 + 0.6 * u, 2.0, 0], color=CYAN, buff=0, stroke_width=6,
                      max_tip_length_to_length_ratio=0.35) if abs(u) > 0.15 else Dot([-4.2, 2.0, 0], color=CYAN)
            lab = T_(tr("brise de mer" if u > 0.15 else ("brise de terre" if u < -0.15 else "air calme"),
                        "sea breeze" if u > 0.15 else ("land breeze" if u < -0.15 else "calm air")), 20, CYAN)
            return VGroup(a, lab.next_to([-4.2, 2.0, 0], UP, 0.25))

        def couche():
            h = t.get_value() % 24
            hc = float(np.interp(h, FORC.h, FORC.hcl, period=24))
            yy = y0 + 0.4 + hc / 750 * 3.2
            ligne = DashedLine([-7, yy, 0], [7, yy, 0], color=OR, stroke_width=2)
            return VGroup(ligne, T_(tr("plafond de mélange", "mixing ceiling"), 18, OR).next_to([5.6, yy, 0], UP, 0.05))

        def horloge():
            h = t.get_value() % 24
            hh, mm = int(h), int((h % 1) * 60)
            return T_(f"{hh:02d} h {mm:02d}" if L == "fr" else f"{hh:02d}:{mm:02d}", 34, BLANC).to_corner(UR, buff=0.5).shift(DOWN * 0.4)

        pan, ve, co, ho = (always_redraw(panache), always_redraw(vent), always_redraw(couche), always_redraw(horloge))
        self.add(pan, ve, co, ho)
        self.say("Où va le gaz une fois sorti du pot d'échappement ? Tout dépend de l'heure.",
                 "Where does the gas go once it leaves the exhaust? It all depends on the time of day.")
        self.say("L'après-midi, la brise de mer pousse la pollution vers la ville et l'air se mélange haut.",
                 "In the afternoon, the sea breeze pushes pollution inland and the air mixes high up.",
                 t.animate.set_value(14.0), rt=5)
        self.say("Le soir, le vent tombe et le plafond d'air s'abaisse : la pollution stagne près des gens.",
                 "In the evening, the wind drops and the air ceiling sinks: pollution lingers near people.",
                 t.animate.set_value(19.5), rt=5)
        self.say("La nuit, la brise de terre emporte ce qui reste vers la mer, où personne ne vit.",
                 "At night, the land breeze carries what is left out to sea, where nobody lives.",
                 t.animate.set_value(26.5), rt=5)
        self.say("Une équation de transport, calée sur les mesures, chiffre ce phénomène heure par heure.",
                 "A transport equation, fitted to the measurements, puts numbers on this hour by hour.")
        for m in (pan, ve, co, ho):
            m.clear_updaters()

    # ------------------------------------------------------------ 6. livraisons
    def livraisons(self):
        self.chapitre(6, "Livrer au bon moment", "Delivering at the right time")
        ax = Axes(x_range=[-0.5, 23.5, 2], y_range=[0, 8, 2], x_length=10.5, y_length=3.0,
                  axis_config={"color": GRIS}, tips=False).shift(UP * 1.2)
        xl = VGroup(*[T_(f"{h} h" if L == "fr" else f"{h}:00", 16, GRIS).next_to(ax.c2p(h, 0), DOWN, 0.1) for h in range(0, 24, 3)])
        tit = T_(tr("Pollution respirée par les riverains pour 1 gramme émis à chaque heure",
                    "Pollution breathed by residents for each gram emitted at each hour"), 20, GRIS).next_to(ax, UP, 0.15)
        bars = VGroup()
        for h, v in zip(EXPO.h, EXPO.promenade):
            hgt = max(ax.c2p(0, v)[1] - ax.c2p(0, 0)[1], 0.01)
            bars.add(Rectangle(width=0.32, height=hgt, fill_color=BLEU, fill_opacity=0.85, stroke_width=0)
                     .move_to(ax.c2p(h, 0) + UP * hgt / 2))
        self.play(Create(ax.x_axis), FadeIn(xl), FadeIn(tit), run_time=1)
        self.say("On peut alors calculer ce que coûte, pour les riverains, un gramme émis à chaque heure.",
                 "We can then work out what one gram emitted at each hour costs the people living nearby.",
                 LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars], lag_ratio=0.05), rt=3)
        self.say("Sur la Promenade, l'écart va de presque rien la nuit à beaucoup au moment des bascules de brise.",
                 "On the Promenade, it ranges from almost nothing at night to a lot when the breeze turns.")
        # camionnettes : avant / après
        y_l = -1.15
        base = T_(tr("livraisons aujourd'hui", "deliveries today"), 20, ORANGE).move_to([0, y_l - 1.0, 0]).to_edge(LEFT, buff=0.4)

        def camions(serie, couleur):
            g = VGroup()
            for h, p in zip(serie.index, serie.values):
                k = int(round(p * 20))
                for j in range(k):
                    g.add(RoundedRectangle(corner_radius=0.03, width=0.28, height=0.12, fill_color=couleur, fill_opacity=1,
                                           stroke_width=0).move_to([ax.c2p(h, 0)[0], y_l - 0.16 * j, 0]))
            return g
        av = camions(OPT.set_index("h").avant, ORANGE)
        ap = camions(OPT.set_index("h").apres, VERT)
        self.say("Aujourd'hui, les livraisons se font en journée, quand les magasins sont ouverts.",
                 "Today, deliveries happen during the day, while shops are open.",
                 FadeIn(av, lag_ratio=0.02), FadeIn(base), rt=2)
        nouv = T_(tr("livraisons optimisées", "optimised deliveries"), 20, VERT).move_to(base)
        self.say("Un programme d'optimisation les déplace vers les heures où elles pèsent le moins.",
                 "An optimisation program moves them to the hours when they do the least harm.",
                 ReplacementTransform(av, ap), ReplacementTransform(base, nouv), rt=3)
        g = E["optimisation"]["promenade"]["elargi_5_22"]["gain_expo"] * 100
        r = E["optimisation"]["rue"]["elargi_5_22"]["gain_expo"] * 100
        res = carte_texte([(tr(f"Riverains de la Promenade : −{pc(g)}", f"Promenade residents: −{pc(g)}"), VERT),
                           (tr(f"Rue intérieure : −{pc(r)}", f"Inner-city street: −{pc(r)}"), VERT),
                           (tr("Même nombre de livraisons, même nombre de véhicules",
                               "Same deliveries, same number of vehicles"), BLANC)], 24, VERT)
        res.move_to(UP * 1.4)
        self.play(FadeOut(VGroup(ax, xl, tit, bars)), run_time=0.6)
        self.say("Résultat : 37 % de pollution respirée en moins sur la Promenade, sans retirer un véhicule.",
                 "Result: 37% less pollution breathed along the Promenade, without removing a single vehicle.",
                 FadeIn(res, shift=UP), rt=2)
        self.say("Dans une rue de l'intérieur, la bonne heure est plutôt le milieu de journée : 12 % de gain.",
                 "In an inner-city street, the best time is rather midday: a 12% gain.")

    # ------------------------------------------------------------ 7. conclusion
    def conclusion(self):
        self.chapitre(7, "À retenir", "Key takeaways")
        pts = carte_texte([
            (tr("1. Le trafic fait au moins 57 % du NO₂ au bord de la Promenade.",
                "1. Traffic causes at least 57% of NO₂ along the Promenade."), BLANC),
            (tr("2. Le NO₂ baisse de 10 % par an grâce aux moteurs plus propres.",
                "2. NO₂ falls 10% a year thanks to cleaner engines."), BLANC),
            (tr("3. Prévision 2030 : environ 12 µg/m³, au-dessus du repère de l'OMS.",
                "3. 2030 forecast: about 12 µg/m³, above the WHO guideline."), BLANC),
            (tr("4. Livrer aux bonnes heures : jusqu'à −37 % d'exposition.",
                "4. Delivering at the right hours: up to −37% exposure."), VERT)], 26, OR).shift(UP * 0.6)
        self.play(FadeIn(pts, shift=UP), run_time=1.5)
        self.say("En résumé : l'heure à laquelle on roule compte presque autant que le nombre de véhicules.",
                 "In short: when vehicles drive matters almost as much as how many there are.")
        self.say("Limites : le trafic est déduit du NO₂, et la part des livraisons est une hypothèse.",
                 "Caveats: traffic is inferred from NO₂, and the share of deliveries is an assumption.")
        self.say("Données ouvertes : AtmoSud via OpenAQ, NOAA, Overture Maps et ministère des Transports.",
                 "Open data: AtmoSud via OpenAQ, NOAA, Overture Maps and the French Transport Ministry.")
        self.vider()
        fin = T_(tr("Respirer sur la Promenade", "Breathing on the Promenade"), 44, OR)
        self.play(FadeIn(fin), run_time=1.2)
        self.wait(2.5)
        self.play(FadeOut(fin), FadeOut(self._chap), FadeOut(self._sub), run_time=1.5)
