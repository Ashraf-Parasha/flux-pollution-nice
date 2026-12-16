"""Contrôles des valeurs citées dans le rapport et des flux horaires."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
d=json.loads(Path('resultats.json').read_text())
assert len(d['cities'])==51 and d['metro']['n']==232300
assert sum(v['ht'] for v in d['cities'].values())==13752
for v in d['cities'].values():assert abs(sum(v['part'])-100)<.05
x=pd.read_csv('affectation.csv',index_col=0)
assert np.all(x.sum(axis=1)==10) and np.all(x.sum(axis=0)<=12)
dist=np.abs(x.index.to_numpy()[:,None]-x.columns.astype(int).to_numpy()[None,:])
assert x.values[dist>0].sum()==30 and x.values[dist>2].sum()==0
assert x.sum(axis=0).tolist()==d['scenarios']['2_30']['n']
assert len(d['scenarios'])==33 and d['days']==[262,259]
for k,v in d['scenarios'].items():
 lag,budget=map(int,k.split('_'))
 assert v['moves']<=budget and sum(v['n'])==100 and max(v['n'])<=12
 cost=np.array(d['cost25'])
 assert abs(100*(cost@v['n']/(cost@d['base'])-1)-v['zone'])<.00051
assert round(d['scenarios']['2_30']['zone'],1)==-14.1 and d['better']==246
test=pd.read_csv('previsions.csv')
assert len(test)==8334 and round((test.weather-test.observed).abs().mean(),3)==3.277
print('OK · 51 communes · 33 scénarios · 8 334 prévisions · 100 livraisons')
