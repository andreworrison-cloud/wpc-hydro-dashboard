"""Direct White Marsh Run stage verification from NWS Storm Data; later approval is not original receipt."""
from acquire import *
from collections import defaultdict
import csv
c=next(c for c in cases if c['id']=='bal-20240806');p=R/'white-marsh-stage.json'
if not p.exists():
 t=utc(c['start'])
 q=dict(f='json',monitoring_location_id='USGS-01585100',parameter_code='00065',datetime=iso(t-H)+'/'+iso(t+7*H),limit=10000)
 b,m=get('https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/items?'+urlencode(q));save(p,b,m)
d=json.loads(p.read_text());assert not any(x.get('rel')=='next'for x in d.get('links',[]))
a=[]
for f in d['features']:
 x=f['properties'];assert x['monitoring_location_id']=='USGS-01585100' and x['parameter_code']=='00065'and x['unit_of_measure']=='ft'
 a.append(x)
if a:
 with (P/'white-marsh-stage.csv').open('w')as f:
  w=csv.DictWriter(f,list(a[0]),lineterminator='\n');w.writeheader();w.writerows(sorted(a,key=lambda x:x['time']))
print('stage',len(a),'series',len({r['time_series_id']for r in a}))
for sid in sorted({r['time_series_id']for r in a}):
 y=[x for x in a if x['time_series_id']==sid and x['approval_status']=='Approved'and not set(x['qualifier']or [])-{'REVISED'}and x['value'] is not None]
 if y:print(sid,'approved',len(y),'max',max(y,key=lambda x:float(x['value'])),'above 11ft',sum(float(x['value'])>=11 for x in y))
