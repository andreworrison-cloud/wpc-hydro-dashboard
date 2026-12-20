"""Approved point gauge intervals, retrospective LSRs and new-case NWM surface saturation."""
from pathlib import Path
import sys,csv,json,math,hashlib
from collections import defaultdict,Counter
from datetime import datetime,timedelta
import numpy as np
from osgeo import gdal,ogr,osr
P=Path(__file__).resolve().parent;B=P.parent;R=P/'raw';O=P/'out'
ns={'__file__':str(B/'cal/build.py')};s=(B/'cal/build.py').read_text();exec(s[:s.index('out=[]; clockrows=[]')],ns)
dt,iso,sha=map(ns.get,['dt','iso','sha']);H=timedelta(hours=1);M=timedelta(minutes=15)
def read(p):return json.load(open(p))
def rows(p):return list(csv.DictReader(open(p)))
def write(name,r):
 if not r:return
 with open(O/name,'w')as f:
  w=csv.DictWriter(f,list(dict.fromkeys(k for x in r for k in x)),lineterminator='\n');w.writeheader();w.writerows(r)
s=(B/'inputs/v5/phase6/analyze.py').read_text();exec(s[s.index('def sr('):s.index('def tile(')])
G={(f['properties']['region'],f['properties']['id']):f['geometry']for f in read(B/'work/out/new-geometry.json')['features']}
new=[];reports=[];gauges=[]
for c in read(P/'frozen.json')['targeted']:
 k=c['id'];t=dt(c['decision'])
 if c['source']=='new':
  p=R/(k+'-soil.tif');m=read(R/(k+'-soil.json'));assert sha(p)==m['crop_sha256'] and dt(m['timeCreated'])<=dt(c['start']) and dt(m['valid'])<=dt(c['start'])
  for s in c['sites']:
   w,a=projectmask(G[c['region'],s],gdal.Open(str(p)),10);ok=np.isfinite(a)&(a>=0)&(a<=1000);cv=w[ok].sum();v=float(np.average(a[ok]*.1,weights=w[ok]))if cv>=.9 else None
   new.append(dict(case=k,site=s,soil=v,coverage=cv*100,valid=m['valid'],created=m['timeCreated']))
 p=R/k/'reports.json'
 if p.exists():
  assert sha(p)==read(p.with_suffix('.json.json'))['sha256']
  for f in read(p)['features']:
   v=f['properties'];u=dt(v['valid']);x,y=v['lon'],v['lat'];w,s,e,n=c['box']
   if w<=x<=e and s<=y<=n and dt(c['start'])<=u<t+3*H and v['typetext'] in ['FLOOD','FLASH FLOOD','DEBRIS FLOW']:
    reports.append(dict(case=k,valid=iso(u),phase='before_decision'if u<=t else 'future_review',type=v['typetext'],lon=x,lat=y,city=v['city'],product=v['product_id'],remark=v['remark']))
 p=R/k/'precip.json'
 if not p.exists():continue
 assert sha(p)==read(p.with_suffix('.json.json'))['sha256'];d=read(p);assert not any(l['rel']=='next'for l in d['links'])
 by=defaultdict(lambda:defaultdict(list));points={}
 for f in d['features']:
  v=f['properties'];sid=v['monitoring_location_id'];by[sid][dt(v['time'])].append(v);points[sid]=f['geometry']['coordinates']
 for sid,ser in by.items():
  times=sorted(ser);cad=Counter(int((y-x).total_seconds()/60)for x,y in zip(times,times[1:])).most_common(1)[0][0]
  if cad not in [5,15]:continue
  lon,lat=points[sid]
  for h in [1,3]:
   ts=[t+timedelta(minutes=i)for i in range(cad,h*60+1,cad)]
   vals=[ser.get(u,[])for u in ts];good=all(len(v)==1 and v[0]['approval_status']=='Approved' and not v[0]['qualifier'] and v[0]['unit_of_measure']=='in' and float(v[0]['value'])>=0 for v in vals)
   q=[]
   for i in range(1,4*h+1):
    z=np.load(R/k/f'q{int((t-dt(c["start"]))/M)+i:02}.npz');gt=z['transform'];x=int(math.floor((lon-gt[0])/gt[1]));y=int(math.floor((lat-gt[3])/gt[5]));q.append(float(z['mm'][y,x]/25.4) if 0<=y<z['mm'].shape[0]and 0<=x<z['mm'].shape[1] else np.nan)
   gauges.append(dict(case=k,site=sid,lon=lon,lat=lat,decision=c['decision'],horizon=h,native_cadence=cad,expected=len(vals),approved_complete=good,gauge_in=sum(float(v[0]['value'])for v in vals)if good else None,radar_in=sum(q)if np.isfinite(q).all()else None,receipt=None))
write('new-soil.csv',new);write('point-rain-check.csv',gauges);write('report-crosswalk.csv',reports)
# merge supplementary soil into first replay table without modifying predictions or support
r=rows(O/'targeted-basins.csv');lookup={(x['case'],x['site']):x for x in new}
for x in r:
 a=lookup.get((x['case'],x['site']))
 if a:x.update(soil=a['soil'],soil_valid=a['valid'],soil_created=a['created'],soil_coverage=a['coverage'])
write('targeted-basins.csv',r)
print('new-soil',len(new),'gauges',len(gauges),'reports',Counter((x['case'],x['type'],x['phase'])for x in reports))
