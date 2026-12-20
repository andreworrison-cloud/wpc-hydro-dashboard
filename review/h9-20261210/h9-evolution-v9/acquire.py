from pathlib import Path
import json,sys,concurrent.futures,datetime,hashlib
from urllib.parse import urlencode
P=Path(__file__).resolve().parent;B=P.parent
# reuse preserved exact v8 radar decoder and bounded HTTP/HRRR code, without its batch execution.
ns={'__file__':str(B/'nowcast/acquire.py'),'__name__':'imported'}
exec((B/'nowcast/acquire.py').read_text().split('jobs.sort(')[0],ns)
a=ns['a'];a.R=P/'raw';ns['R']=a.R
utc,iso,H=ns['utc'],ns['iso'],ns['H'];f=json.load(open(P/'frozen.json'));C=f['new_events']
if (P/'controls.json').exists():C=C+json.load(open(P/'controls.json'))['cases']
def submit(c):
 k=c['id'];s=utc(c['start']);t=utc(c['decision']);home=a.R/k;home.mkdir(exist_ok=True);ex=dict(c,box=[c['box'][0]-.8,c['box'][1]-.8,c['box'][2]+.8,c['box'][3]+.8]);jobs=[]
 for j in range(8,29):jobs.append((k,f'q{j:02}',ns['radar'],(c,ex,j)))
 for h in range(2,6):jobs.append((k,f'hrrr{h}',a.fetch_model,(c,'hrrr',h,2)))
 q=dict(f='json',monitoring_location_id=','.join(c['sites']),parameter_code='00060',datetime=iso(t-H)+'/'+iso(t+3*H),limit=10000)
 jobs.append((k,'00060',a.whole,(home/'flow.json','https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/items?'+urlencode(q))))
 jobs.append((k,'lsr',a.lsr,(c,)))
 # independent gauges within registered bounding box; keep exact raw rows and qualifiers
 W,S,E,N=c['box'];q=dict(f='json',bbox=','.join(map(str,[W,S,E,N])),parameter_code='00045',datetime=iso(t)+'/'+iso(t+3*H),limit=10000)
 jobs.append((k,'precip',a.whole,(home/'precip.json','https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/items?'+urlencode(q))))
 return jobs
jobs=[]
if sys.argv[1]=='events':
 for c in f['new_events']:jobs+=submit(c)
elif sys.argv[1]=='controls':
 for c in C[len(f['new_events']):]:jobs+=submit(c)
elif sys.argv[1]=='pass2':
 for c in f['prior']+C:
  k=c['id'];d=utc(c['decision']);(a.R/k).mkdir(exist_ok=True);ex=dict(c,box=[c['box'][0]-.8,c['box'][1]-.8,c['box'][2]+.8,c['box'][3]+.8])
  for h in range(1,4):jobs.append((k,f'p{h}',a.mrms,(ex,f'p{h}','MultiSensor_QPE_01H_Pass2',d+h*H)))
else:raise ValueError(sys.argv)
def run(x):
 k,n,fn,args=x
 try:fn(*args);return dict(case=k,field=n,status='complete')
 except Exception as e:return dict(case=k,field=n,status='gap',error=repr(e))
out=[]
with concurrent.futures.ThreadPoolExecutor(8)as e:
 for fu in concurrent.futures.as_completed([e.submit(run,j)for j in jobs]):
  r=fu.result();out.append(r);print(r,flush=True);(P/(sys.argv[1]+'-acquisition.json')).write_text(json.dumps(out,indent=2)+'\n')
