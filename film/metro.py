from manim import *
import numpy as np
from pathlib import Path
import os,json
res=json.loads((Path(__file__).resolve().parents[1]/'resultats.json').read_text())
en=os.environ.get('LANG_CODE')=='en'
def t(fr,eng): return eng if en else fr
bg='#080F1A'
mint='#A7E5D2'
ice='#A5C9F7'
lilac='#C5AEFB'
grey='#AEC2D1'
edge='#345265'
def p(x,y): return np.array([x,y,0.])
def label(text,x,y,size=32,c=WHITE,serif=False,maxw=11.6):
    obj=Text(text,font='TeX Gyre Pagella' if serif else 'Lato',font_size=size,color=c)
    if obj.width>maxw:obj.scale_to_fit_width(maxw)
    return obj.move_to(p(x,y))
def line(a,b,c=edge,w=2):
    return Line(p(*a),p(*b),color=c,stroke_width=w)
def curve(x,y,c=mint,w=3.6):
    return VMobject(color=c,stroke_width=w).set_points_as_corners([p(a,b) for a,b in zip(x,y)])
def dot(x,y,c=mint,r=.092):return Dot(p(x,y),color=c,radius=r)
def arrow(x1,y1,x2,y2,c):
    return Arrow(p(x1,y1),p(x2,y2),stroke_width=3.5,buff=0,color=c,tip_length=.23)
def axis():
    return VGroup(line((-5,-1.7),(5,-1.7)),line((-5,-1.7),(-5,1.9)))
def value(x,y,a,b,c=mint):
    return VGroup(label(a,x,y,53,c,True,5.3),label(b,x,y-.7,26,grey,False,5.3))
def bar(x,amount,text,desc,c=mint,width=.95):
    return VGroup(Rectangle(width=width,height=amount,stroke_width=0,fill_color=c,fill_opacity=.82).move_to(p(x,-1.6+amount/2)),
                  label(text,x,-1.18+amount,29,c),label(desc,x,-2,25,grey))
class Film(Scene):
    cues=16
    def construct(self):
        self.camera.background_color=bg
        self.i=0
        self.story()
        assert self.i==self.cues
    def mark(self,*moves,sec=1.55):
        self.play(*moves,run_time=sec)
        self.i+=1
        left=5*self.i-self.time
        if left>.04:self.wait(left)
    def chapter(self,title,*moves,colour=WHITE):
        if self.i:
            # Drop the old drawing behind a brief dissolve.
            self.play(FadeIn(FullScreenRectangle(color=bg,fill_opacity=1,stroke_width=0)),run_time=.36)
            self.clear()
        head=VGroup(label(title,0,2.95,41,colour,True),line((-5.85,2.36),(5.85,2.36)))
        self.mark(FadeIn(head,shift=.12*UP),*moves)
    def put(self,*items):self.mark(*(FadeIn(x,shift=.12*UP) for x in items))
    def pair(self,a,b):
        self.mark(FadeIn(value(-3,0,*a)),FadeIn(value(3,0,*b)),Create(line((0,-1.35),(0,1.35))))
    def takeaway(self,txt,c=mint):self.put(label(txt,0,-1.95,31,c))

def block(x,y,width,height,colour):
    return Rectangle(width=width,height=height,stroke_width=0,fill_color=colour,
                     fill_opacity=1).move_to(p(x,y))

def arc(a,b,c,**style):
    return CubicBezier(a,(a+2*b)/3,(c+2*b)/3,c,**style)

def street():
    city=VGroup()
    for x,w,floors in [(-5,.78,3),(-4.05,.95,4),(-2.87,1.24,3),(-1.73,.78,3),
                       (1.72,1.04,3),(2.87,1,4),(4,.96,2),(5,.86,3)]:
        h=.46*floors+.23
        city.add(block(x,h/2-.63,w,h,'#14283A'),
                 line((x-w/2-.03,h-.62),(x+w/2+.03,h-.62),ice,2.1))
        for j in range(floors):
            for k in [-.2,.2]:
                city.add(block(x+k*w,-.3+.46*j,.16,.22,
                               '#708FA1' if (j+k>1) else '#415D74'))
    for x in [-1.17,1.05]:
        crown=p(x+.12,.83)
        city.add(arc(p(x,-.64),p(x+.13,.13),crown,stroke_width=4,color=grey))
        for side in (-1,1):
            for off in (.08,.33,.63):
                city.add(arc(crown,crown+p(.38*side,.61-off*.37),
                    crown+p(side*(.72-off*.32),.58-off*1.25),color=mint,stroke_width=3))
    city.add(line((-5.7,-.64),(5.7,-.64),grey),line((-5.7,-1.34),(5.7,-1.34),grey))
    for j in range(3):
        xs=np.linspace(-5.65,5.65,170)
        city.add(curve(xs,-1.69-j*.22+.05*np.sin(xs*3+j),['#557A96','#37546C','#253E57'][j],2))
    return city

def van():
    body=VGroup(block(-.14,-.91,.73,.47,mint),
                Polygon(p(.26,-1.14),p(.26,-.81),p(.43,-.81),p(.61,-1.02),p(.61,-1.14),
                        stroke_width=0,fill_color=ice,fill_opacity=1))
    for x in [-.29,.39]:
        body.add(dot(x,-1.2,bg,.136).set_stroke(mint,2.4),dot(x,-1.2,grey,.045))
    return body.shift(LEFT*4.86)

def chart_base():
    frame=VGroup(line((-5.1,-1.53),(5.1,-1.53)))
    for i in [0,6,12,18,23]:
        frame.add(label(f'{i:02d} h' if not en else f'{i:02d}:00',-5.06+.44*i,-1.93,24,grey))
    return frame

class Metro(Film):
    cues=23
    def story(self):
        car=van()
        self.chapter(t('Transport et qualité de l’air à Nice','Transport and air quality in Nice'),FadeIn(street()),FadeIn(car))
        self.mark(car.animate.shift(4.5*RIGHT),sec=3.6)
        winds=VGroup(*[CubicBezier(p(-4.9+j*.35,1.62+j*.16),p(-1.6,1.37+j*.14),
            p(1.65,2.21-j*.17),p(4.55-j*.5,1.76+j*.16),color=ice,stroke_width=2.2) for j in range(3)])
        self.mark(car.animate.shift(5.1*RIGHT),LaggedStart(*[Create(s) for s in winds],lag_ratio=.16),sec=3.7)
        self.chapter(t('Stage à l’IMREDD','IMREDD internship'),FadeIn(label(t('Mai–août 2025  ·  Nice','May–August 2025  ·  Nice'),0,1.8,28,grey)),colour='#94E4D3')
        for j,(txt,c) in enumerate([(t('Cartographier les trajets','Map journeys'),mint),(t('Prévoir le trafic','Forecast traffic'),ice),(t('Modéliser la pollution liée au trafic','Model traffic pollution'),lilac)]):
            y=.9-1.28*j
            if j==0:
                pts=[(-4.9,y-.24),(-4.15,y+.18),(-3.62,y-.18),(-3.1,y+.27)]
                motif=VGroup(*[line(a,b,c,3) for a,b in zip(pts,pts[1:])],*[dot(x,h,c) for x,h in pts])
            else:
                x=np.linspace(-4.95,-3.02,90)
                motif=curve(x,y+.22*np.sin(6*x)+.07*np.cos(11*x),c) if j==1 else VGroup(*[curve(x,y+.14*i+.10*np.sin(5*x+i),c,2) for i in [-1,0,1]])
            self.mark(Create(motif),FadeIn(label(txt,1.18,y,31,c,maxw=7.95)),sec=2.3)
        geography=json.loads((Path(__file__).resolve().parents[1]/'data/reseau.json').read_text())
        region=VGroup()
        for code,polys in geography['contours'].items():
            ring=max(polys,key=len)
            pts=np.array([p(-3.85+.053*(x-1028),.053*(y-6330)) for x,y in ring])
            shape=VMobject().set_points_as_corners(pts).set_stroke('#A2DFDF',.95)
            shape.set_fill('#94E4D3' if code=='06088' else '#346984',opacity=1)
            region.add(shape)
        self.chapter(t('Nouvelle étude  ·  51 communes','New study  ·  51 municipalities'),
                     FadeIn(region,shift=UP*.12),
                     FadeIn(label(t('Domicile – travail   /   Insee 2022','Commuting   /   INSEE 2022'),1.62,1.85,25,grey)),
                     FadeIn(label(t('Voiture, camion ou fourgonnette','Car, truck or van'),1.62,1.28,30,WHITE)))
        for j,(key,txt,c) in enumerate([('metro',t('Métropole','Metropolitan area'),mint),('nice','Nice',ice),('rest',t('Autres communes','Other municipalities'),lilac)]):
            per=res[key]['part'][0];y=.43-1.05*j
            rect=block(1.04+per*.020,y,per*.040,.39,c)
            self.mark(FadeIn(label(txt,-.56,y,25,grey,maxw=2.85)),GrowFromEdge(rect,LEFT),FadeIn(label(t(f'{per:.1f}'.replace('.',',')+' %',f'{per:.1f}%'),4.98,y,30,c)),sec=1.8)
        x=np.linspace(-5.06,5.06,24);w=np.array(res['air']['35']['week'])
        y=-1.53+.071*w
        self.chapter(t('Le NO₂ sur la Promenade','NO₂ on the Promenade'),FadeIn(chart_base()),FadeIn(label(t('En semaine   /   AtmoSud · 2024–2025','Weekdays   /   AtmoSud · 2024–2025'),0,1.85,26,grey)))
        self.mark(Create(curve(x,y,ice,4)),sec=3.5)
        for k in [5,19]:
            txt=t(f'{w[k]:.1f}'.replace('.',','),f'{w[k]:.1f}')+' µg/m³'
            self.mark(Create(line((x[k],-1.53),(x[k],y[k]),mint,2)),FadeIn(dot(x[k],y[k],mint)),FadeIn(label(txt,x[k]+(.23 if k==5 else -1.65),y[k]+(.52 if k==5 else 0),28,mint)))
        # Unit tracer released at x=0. Plot the analytical solution from the report,
        # with time accelerated from 3 to 90 seconds and an illustrative wind.
        axis=line((-5,-1.45),(5,-1.45),grey)
        homes=block(1.75,-.10,5,2.7,'#102E39')
        self.chapter(t('Le vent transporte les émissions','Wind carries emissions'),
            FadeIn(homes),Create(axis),FadeIn(label(t('Route','Road'),-1.75,-1.85,26,grey)),
            FadeIn(label(t('Habitations · 20 à 120 m','Homes · 20 to 120 m'),1.75,-1.85,26,mint)),
            FadeIn(label(t('Dispersion d’un traceur fictif','Dispersion of a model tracer'),0,1.84,27,grey)),
            Create(DashedLine(p(-1.75,-1.45),p(-1.75,1.35),color=grey,stroke_width=1.7)))
        clock=ValueTracker(3.)
        x=np.linspace(-65,135,301)
        def plume():
            sec=clock.get_value()
            density=np.exp(-sec/300-(x-.72*sec)**2/(32*sec))/np.sqrt(32*np.pi*sec)
            return curve(-1.75+.05*x,-1.45+46*density,mint,4.2)
        wave=always_redraw(plume)
        self.add(wave)
        self.mark(clock.animate.set_value(90.),sec=4.45)
        wave.clear_updaters()
        self.chapter(t('100 livraisons simulées','100 simulated deliveries'),FadeIn(chart_base()))
        def bars(v,c):
            return VGroup(*(block(-5.06+.44*i,-1.53+.109*val,.31,.218*val,c) for i,val in enumerate(v,7) if val>0))
        first=bars(res['base'],ice)
        txt=label(t('Horaire initial','Original schedule'),0,1.7,30,ice)
        self.mark(FadeIn(txt),LaggedStart(*[GrowFromEdge(b,DOWN) for b in first],lag_ratio=.09),sec=2.1)
        scenario=res['scenarios']['2_30']
        new=bars(scenario['n'],mint)
        self.mark(FadeOut(txt),first.animate.set_fill(opacity=.18),FadeIn(label(t('30 horaires décalés','30 deliveries rescheduled'),0,1.7,30,mint)),
                  LaggedStart(*[GrowFromEdge(b,DOWN) for b in new],lag_ratio=.08),sec=2.9)
        self.chapter(t('Résultat de la simulation','Simulation result'),FadeIn(label(t('Côté habitations  ·  vents de 2025','Residential side  ·  2025 winds'),0,1.6,29,grey)))
        ch=f"{scenario['zone']:.1f}".replace('-','−')
        self.put(label(t(ch.replace('.',',')+' %',ch+'%'),0,.12,80,mint,True))
        self.takeaway(t('Un scénario à tester sur le terrain','A scenario to test in the field'))
