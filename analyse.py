"""Étude Niçoise. Depuis ce dossier, lancer python analyse.py. Aucun accès réseau."""
from pathlib import Path
import os,json
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import pandas as pd,numpy as np
from scipy.special import ndtr
from scipy.optimize import linprog
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
from sklearn.metrics import mean_absolute_error
D=Path('data')
cities=pd.read_csv(D/'communes.csv',dtype={'CODGEO':str}).set_index('CODGEO')
modes=['VOITURE','COMMUN','MARCHE','VELO','2ROUESMOT','PASTRANS']
def info(frame):
 t=frame.sum(numeric_only=True)
 q=t[['P22_ACTOCC15P_'+k for k in modes]].to_numpy()
 assert np.isclose(q.sum(),t.P22_ACTOCC15P)
 return dict(n=int(round(q.sum())),v=np.round(q,3).tolist(),part=(100*q/q.sum()).round(2).tolist(),ht=int(t.HTCH25))
metro=info(cities)
nice=info(cities.loc[['06088']])
rest=info(cities.drop('06088'))
com={k:dict(name=r.nom,**info(cities.loc[[k]])) for k,r in cities.iterrows()}
df=pd.read_csv(D/'heures.csv',parse_dates=['utc'],index_col='utc')
assert len(df)==17544 and np.all(np.diff(df.index.asi8)==3600000000000)
local=df.index.tz_convert('Europe/Paris')
hour,week=local.hour,local.dayofweek
day=(week<5)
s=df.NO2_35
def by_hour(series,mask):return series[mask].groupby(hour[mask]).mean().reindex(range(24)).round(2).tolist()
profiles={k:dict(avg=round(float(df['NO2_'+k].mean()),2),n=int(df['NO2_'+k].count()),week=by_hour(df['NO2_'+k],day),end=by_hour(df['NO2_'+k],~day)) for k in ['35','36','30']}
# Anticiper la mesure à t+1, en supposant la mesure à t disponible.
X=pd.DataFrame(index=s.index)
for lag in [1,2,24,168]:X['lag'+str(lag)]=s.shift(lag)
X['heure']=hour;X['jour']=week;X['mois']=local.month
Z=X.copy()
for c in ['FF','RR1','U','T']:Z[c]=df[c].shift(1)
Z['u']=(-df.FF*np.sin(np.radians(df.DD))).shift(1)
Z['v']=(-df.FF*np.cos(np.radians(df.DD))).shift(1)
valid=Z.notna().all(axis=1)&s.notna()
train=valid & (df.index.year==2024)
test=valid & (df.index.year==2025)
def fit(A):
 model=HGB(learning_rate=.07,max_iter=140,max_leaf_nodes=15,min_samples_leaf=40,early_stopping=False,random_state=2025)
 return model.fit(A[train],s[train]).predict(A[test])
pred=pd.DataFrame({'observed':s[test],'last':X.lag1[test],'day':X.lag24[test],'calendar':fit(X),'weather':fit(Z)})
pred.to_csv('previsions.csv',float_format='%.6f')
scores={k:round(mean_absolute_error(pred.observed,pred[k]),3) for k in pred.columns[1:]}
# EDP de transport d'une impulsion de masse unitaire. x positif vers les terres.
# Intégrale dans une bande à partir de la loi normale de moyenne vt et variance 2Dt.
H=np.arange(7,20)
def dispersion(a=.30,K=8,angle=0,dt=2):
 wind=-a*df.FF*np.cos(np.radians(df.DD-angle))
 j=day&(hour>=7)&(hour<20)&wind.notna()
 v=wind[j].to_numpy()[:,None]
 time=np.arange(dt/2,600,dt)[None,:]
 sig=np.sqrt(2*K*time)
 def band(lo,hi):
  prob=ndtr((hi-v*time)/sig)-ndtr((lo-v*time)/sig)
  val=(prob*np.exp(-time/300)).sum(axis=1)*dt/(hi-lo)
  scores=pd.DataFrame(dict(date=local[j].date,hour=hour[j],cost=val)).pivot(index='date',columns='hour',values='cost').dropna()
  return scores
 return band(20,120),band(-10,10)
# 100 livraisons fictives, même masse de traceur, 10 par heure de 8 à 18 h.
base=np.where((H>=8)&(H<18),10,0)
def solve(cost,lag,limit):
 orig=np.arange(8,18)
 i,h=np.meshgrid(orig,H,indexing='ij')
 cols=h.ravel();rows=i.ravel()
 A=(cols==H[:,None]).astype(int)
 B=(rows==orig[:,None]).astype(int)
 sol=linprog(10000*cost[cols-7]+.001*(rows!=cols)+.00001*np.abs(rows-cols),integrality=1,A_ub=np.vstack([A,rows!=cols]),b_ub=[12]*13+[limit],A_eq=B,b_eq=[10]*10,
             bounds=list(zip(np.zeros(len(cols)),10*(np.abs(rows-cols)<=lag))),method='highs',options={'mip_rel_gap':0.0})
 assert sol.success
 m=np.rint(sol.x).astype(int);n=A@m
 assert (B@m==10).all() and (n<=12).all() and n.sum()==100 and m[rows!=cols].sum()<=limit and m[np.abs(rows-cols)>lag].sum()==0
 return n,int(m[rows!=cols].sum()),m.reshape(10,13)
def change(cost,n):return round(float(100*((cost@n)/(cost@base)-1)),3)
def split(w):
 years=pd.DatetimeIndex(w.index).year
 return w[years==2024],w[years==2025]
u,r=dispersion()
f,g=split(u);rt=split(r)[1].mean().values
c=f.mean().values;d=g.mean().values
scenarios={}
for lag in [1,2,3]:
 for budget in [0,10,20,30,40,50,60,70,80,90,100]:
  n,m,table=solve(c,lag,budget)
  scenarios[str(lag)+'_'+str(budget)]=dict(n=n.tolist(),moves=m,train=change(c,n),zone=change(d,n),road=change(rt,n))
  if (lag,budget)==(2,30):
   pd.DataFrame(table,index=range(8,18),columns=H).to_csv('affectation.csv',index_label='heure_initiale')
ref=np.array(scenarios['2_30']['n'])
sens=[]
for kwargs in [dict(a=.15),dict(a=.6),dict(K=4),dict(K=16),dict(angle=-30),dict(angle=30),dict(dt=1)]:
 v0,v1=dispersion(**kwargs)
 sens.append([kwargs,change(split(v0)[1].mean().values,ref)])
monthly=[change(g[pd.DatetimeIndex(g.index).month==m].mean().values,ref) for m in range(1,13)]
out=dict(metro=metro,nice=nice,rest=rest,cities=com,air=profiles,base=base.tolist(),scenarios=scenarios,score=scores,
 train=int(train.sum()),test=int(test.sum()),days=[len(f),len(g)],cost24=c.tolist(),cost25=d.tolist(),monthly=monthly,sensitivity=sens,
 better=int((g.to_numpy()@(ref-base)<0).sum()))
Path('resultats.json').write_text(json.dumps(out,indent=2,ensure_ascii=False,allow_nan=False))
print(metro,nice,rest,scores,train.sum(),test.sum(),len(f),len(g),out['better'])
print(scenarios['2_30'],monthly,sens)
print(profiles['35'])
print(np.round(c,2),np.round(d,2))
