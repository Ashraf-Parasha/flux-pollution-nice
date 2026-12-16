"""Construit les extraits diffusables à partir des fichiers bruts (voir SOURCES.md)."""
from pathlib import Path
import json,gzip,zipfile,sys
import numpy as np, pandas as pd
from shapely.geometry import shape, mapping, Point, LineString
from shapely.ops import transform,unary_union
from pyproj import Transformer
R=Path(sys.argv[1] if len(sys.argv)>1 else '../data')
D=Path('data')
modes=['VOITURE','COMMUN','MARCHE','VELO','2ROUESMOT','PASTRANS']
data=json.loads((R/'test1').read_text())['features']
local=pd.read_csv(R/'local.csv',sep=';',dtype={'CODGEO':str}).set_index('CODGEO')
names={f['properties']['code']:f['properties']['nom'] for f in data}
sub=local.loc[list(names),['P22_POP','P22_ACTOCC15P','P22_ACTOCC15P_ILT2P','HT25','HTCH25']+['P22_ACTOCC15P_'+k for k in modes]].copy()
sub.insert(0,'nom',list(names.values()))
sub.to_csv(D/'communes.csv')
print(sub.sum(numeric_only=True),sub.loc['06088'],len(sub))
assert len(sub)==51 and np.max(np.abs(sub.filter(regex='P22_ACTOCC15P_(?!ILT)').sum(axis=1)-sub.P22_ACTOCC15P))<.01
proj=Transformer.from_crs(4326,2154,always_xy=True).transform
traf=pd.read_csv(R/'traffic.csv',sep=';',decimal=',',encoding='latin1')
geos={f['properties']['code']:transform(proj,shape(f['geometry'])) for f in data}
zone=unary_union(list(geos.values()))
def coords(xy):
 return [[round(x/50)*.05,round(y/50)*.05] for x,y,*_ in xy]
def rnd(pts):return [[round(x,2),round(y,2)] for x,y in coords(pts)]
def path(geom):
 if geom.geom_type=='Polygon':return [rnd(geom.simplify(65).exterior.coords)]
 if geom.geom_type=='LineString':return [rnd(geom.simplify(45).coords)] if geom.length>60 else []
 return [p for g in getattr(geom,'geoms',[]) for p in path(g)]
def xy(x,y):return rnd([proj(x,y)])[0]
a8=[]
for _,r in traf[(traf.route=='A0008') & (traf.depPrD==6)].iterrows():
 cx,cy=(r.xD+r.xF)/2,(r.yD+r.yF)/2
 loc=next((k for k,v in geos.items() if v.contains(Point(cx,cy))),None)
 if loc:
  a8.append(dict(pr=f'{r.prD}+{r.absD} – {r.prF}+{r.absF}',nom=names[loc],xy=rnd([(cx,cy)])[0],n=int(r.TMJA),pl=float(r.ratio_PL)))
print(a8)
with zipfile.ZipFile(R/'bus.zip') as ar:
 def gtfs(file):return pd.read_csv(ar.open(file+'.txt'),dtype=str)
 tr,ro,sh=gtfs('trips'),gtfs('routes'),gtfs('shapes')
 link=tr[['route_id','shape_id']].dropna().drop_duplicates().merge(ro[['route_id','route_type','route_short_name']])
 routes={'0':[],'3':[]}
 for k,subg in sh.groupby('shape_id'):
  keys=link[link.shape_id==k]
  if not len(keys):continue
  kind=keys.iloc[0]['route_type']
  if kind not in routes:continue
  subg=subg.iloc[np.argsort(subg.shape_pt_sequence.astype(int).to_numpy())]
  pts=list(zip(*proj(subg.shape_pt_lon.to_numpy(float),subg.shape_pt_lat.to_numpy(float))))
  if len(pts)<2:continue
  ln=LineString(pts).intersection(zone)
  if not ln.is_empty:routes[kind].extend(path(ln))
 print('segments',[(k,len(v)) for k,v in routes.items()])
meta=json.load(open(R/'stations.json'))['stations']
air=[dict(st=i['id_station'][-2:],name=i['nom_station'].replace('Nice ',''),xy=xy(i['lon'],i['lat'])) for i in meta]
(D/'reseau.json').write_text(json.dumps(dict(contours={k:path(v) for k,v in geos.items()},a8=a8,bus=routes['3'],tram=routes['0'],air=air),ensure_ascii=False,separators=(',',':')))
df=pd.DataFrame(index=pd.date_range('2024-01-01','2026-01-01',freq='h',inclusive='left',tz='UTC'))
for st in (35,36,30):
 for year,suf in [(2024,'_24'),(2025,'')]:
  a=pd.DataFrame(json.load(open(R/f'air{st}{suf}.json'))['mesures'])
  a.index=pd.to_datetime(a.date_debut,utc=True)
  a=a[(a.index.year==year)&(a.validation=='validée')]
  assert a.index.is_unique and a.polluant_id.eq('03').all()
  df.loc[a.index,f'NO2_{st}']=a.valeur
for i in [0,1]:
 with gzip.open(R/f'mf{i}.csv.gz','rt') as f:
  import io
  header=next(f)
  b=pd.read_csv(io.StringIO(header+''.join(x for x in f if x.startswith('06088001;'))),sep=';',low_memory=False)
  b.index=pd.to_datetime(b.AAAAMMJJHH.astype(str),format='%Y%m%d%H',utc=True)
  b=b.loc[b.index.year==2024+i]
  assert b.index.is_unique
  for c in ['FF','DD','T','RR1','U']:
   print(c,b['Q'+c].value_counts().to_dict())
   df.loc[b.index,c]=b[c].where(b['Q'+c].isin([0,1]))
print(df.describe().round(1))
df.to_csv(D/'heures.csv',index_label='utc')
