"""Recrée les figures vectorielles du rapport en deux langues."""
from pathlib import Path
import numpy as np,pandas as pd, json
from matplotlib import pyplot as plt
from matplotlib.colors import LinearSegmentedColormap,Normalize
from matplotlib.cm import ScalarMappable
import matplotlib as mpl
mpl.use('Agg')
mpl.rcParams.update({'font.size':10,'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#9ba3a7','axes.labelcolor':'#24353c','pdf.fonttype':42,'axes.axisbelow':True})
a,b,c,d,e='#1F5A8C','#D9822B','#2E8B6E','#9C3D6B','#7A808C'
j=json.load(open('resultats.json')); r=json.load(open('data/reseau.json'))
col=LinearSegmentedColormap.from_list('ink',['#e8f4f4','#74bdc4','#195485'])
def lineplot(ax): ax.grid(axis='y',color='#d8dfe2',lw=.6)
def save(name):
 fig.savefig(f'rapport/figures/{name}-{lang}.pdf',bbox_inches='tight',pad_inches=.05)
 plt.close(fig)
def t(fr,en):return fr if lang=='fr' else en
for lang in ['fr','en']:
 fig,axes=plt.subplots(1,2,figsize=(8.3,4.6))
 for ax,idx,lim,txt in zip(axes,[0,1],[100,35],[t('Voiture, camion, fourgonnette','Car, truck or van'),t('Transports en commun','Public transport')]):
  for key,polys in r['contours'].items():
   for q in polys:ax.fill(*zip(*q),color=col(min(1,j['cities'][key]['part'][idx]/lim)),edgecolor='white',linewidth=.5)
  ax.set_aspect('equal'); ax.set_axis_off();ax.set_title(txt,fontsize=11)
  fig.colorbar(ScalarMappable(norm=Normalize(0,lim),cmap=col),ax=ax,shrink=.67,aspect=26,format='%g %%',pad=.015)
  for text,x,y,sx,sy in [('Nice',1043,6298,1051,6294),('Vence',1031,6302,1010,6299),('Isola',1024,6350,1003,6350)]:
   ax.annotate(text,(x,y),xytext=(sx,sy),fontsize=8,bbox=dict(facecolor='white',alpha=.9,edgecolor='none',pad=1.5),arrowprops=dict(arrowstyle='-',lw=.65))
  ax.set(xlim=(1000,1064),ylim=(6288,6372))
 save('communes')
 fig,ax=plt.subplots(figsize=(8,4))
 for key,polys in r['contours'].items():
  for q in polys:ax.fill(*zip(*q),facecolor='#f1f3f5',edgecolor='#a7b6bd',lw=.6)
 for typ,co,lbl in [('bus',a,'Bus'),('tram',b,'Tram')]:
  first=True
  for line in r[typ]:
   if max(x for x,y in line)<1029 or min(y for x,y in line)>6306:continue
   ax.plot(*zip(*line),color=co,lw=.46 if typ=='bus' else 1.6,label=lbl if first else None)
   first=False
 for i,s in enumerate(r['a8']):
  x,y=s['xy']; ax.scatter(x,y,c=d,s=56,edgecolors='white',zorder=6,label='A8' if i==0 else None)
  ax.annotate(str(i+1),(x,y),xytext=(4,4),textcoords='offset points',weight='bold',color=d)
 for i,s in enumerate(r['air']):
  x,y=s['xy'];ax.scatter(x,y,c=c,s=62,marker='^',edgecolors='white',zorder=7,label='AtmoSud' if not i else None)
 for n,x,y in [('Nice',1042,6300.2),('Cagnes-sur-Mer',1031,6293.8),('La Trinité',1048,6305),('Saint-Laurent-du-Var',1032.8,6299.1)]:
  ax.text(x,y,n,fontsize=8,bbox=dict(facecolor='white',alpha=.9,edgecolor='none',pad=1))
 ax.set(xlim=(1029.5,1054),ylim=(6290.8,6306.2),aspect='equal');ax.set_axis_off()
 ax.plot([1050,1052],[6292,6292],c='k',lw=2);ax.text(1051,6292.4,'2 km',ha='center',fontsize=8)
 ax.legend(loc='lower center',bbox_to_anchor=(.5,-.1),ncol=4,frameon=False)
 save('reseau')
 fig,ax=plt.subplots(figsize=(7.85,3.2))
 for k,typ,color,ls,lbl in [('35','week',a,'-',t('Promenade, lun.–ven.','Promenade, Mon–Fri')),('35','end',b,'--',t('Promenade, week-end','Promenade, weekend')),('36','week',c,':',t('Arson, lun.–ven.','Arson, Mon–Fri'))]:
  ax.plot(range(24),j['air'][k][typ],ls,color=color,lw=2.1,label=lbl)
 ax.set(xticks=range(0,24,2),xlim=(0,23),ylim=(0,45),xlabel=t('Heure locale','Local hour'),ylabel='NO₂  (µg/m³)')
 lineplot(ax);ax.legend(fontsize=9,frameon=False,ncol=3,loc='upper center',bbox_to_anchor=(.5,1.15))
 save('profil')
 fig,ax=plt.subplots(figsize=(7.85,2.85))
 df=pd.read_csv('previsions.csv',index_col=0,parse_dates=True)
 df=df.reindex(pd.date_range('2025-01-01',periods=96,freq='h',tz='UTC'))
 for k,style,color,name in [('observed','-',a,t('Mesure','Observed')),('weather','--',b,t('Prévision à une heure','One-hour forecast'))]:
  ax.plot(range(len(df)),df[k],style,c=color,lw=1.85,label=name)
 ax.set(xlim=(0,96),xticks=[0,24,48,72,96],xticklabels=['01/01','02/01','03/01','04/01','05/01'] if lang=='fr' else ['1 Jan','2 Jan','3 Jan','4 Jan','5 Jan'],ylabel='NO₂  (µg/m³)')
 ax.legend(loc='upper left',frameon=False,ncol=2);lineplot(ax);save('prevision')
 fig,ax=plt.subplots(figsize=(7.85,2.95))
 h=np.arange(7,20)
 for k,color,ls,lbl in [('cost24',a,'-','2024'),('cost25',b,'--','2025')]:
  ax.plot(h,j[k],ls,color=color,lw=1.9,marker='o' if k=='cost24' else 's',ms=4,label=lbl)
 ax.set(xticks=h,xlabel=t('Heure de départ','Departure hour'),ylabel=t('Indice unitaire (s/m)','Unit index (s/m)'),ylim=(0,.88))
 lineplot(ax);ax.legend(frameon=False);save('cout')
 fig,ax=plt.subplots(figsize=(7.85,2.85))
 ax.bar(h-.19,j['base'],.38,color='#b5c5ce',label=t('Initial','Original'))
 ax.bar(h+.19,j['scenarios']['2_30']['n'],.38,color=a,label=t('Optimisé','Optimised'))
 ax.set(xticks=h,ylim=(0,14),yticks=[0,3,6,9,12],xlabel=t('Heure de début du créneau','Start of delivery slot'),ylabel=t('Livraisons','Deliveries'));lineplot(ax)
 ax.legend(frameon=False,ncol=2,bbox_to_anchor=(.5,1.18),loc='upper center');save('horaires')
 fig,ax=plt.subplots(figsize=(7.85,3))
 for lag,colr,ls in [(1,b,':'),(2,a,'-'),(3,c,'--')]:
  x=list(range(0,101,10));y=[-j['scenarios'][f'{lag}_{i}']['zone'] for i in x]
  ax.plot(x,y,ls,c=colr,label='± '+str(lag)+' h',marker='o',ms=3.5,lw=2)
 ax.set(xticks=x,xlim=(0,100),xlabel=t('Nombre maximal de livraisons décalées','Maximum deliveries rescheduled'),ylabel=t('Baisse de l’indice (%)','Decrease in index (%)'))
 ax.legend(frameon=False);lineplot(ax);save('budget')
