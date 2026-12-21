"""County rain-only station registry + exact window aggregates; later source, not approved USGS or historical receipt."""
from pathlib import Path
import json,csv,datetime,hashlib,math
import numpy as np
P=Path(__file__).resolve().parent;R=P/'raw/source-audit';O=P/'out';dt=lambda x:datetime.datetime.fromisoformat(x.replace('Z','+00:00'));MST=datetime.timezone(datetime.timedelta(hours=-7));H=datetime.timedelta(hours=1)
def read(p):
 m=json.load(open(p.with_suffix(p.suffix+'.json')));assert hashlib.sha256(p.read_bytes()).hexdigest()==m['sha256'];j=json.load(open(p));return json.loads(j)if isinstance(j,str)else j
reg=read(R/'pima-currain.json');s=[a for a in reg['data']if a['source']=='pima'];assert len({a['site']for a in s})==len(s)
C=[c for c in json.load(open(P/'frozen.json'))['cases']if c['region']=='tus'];rows=[]
for c in C:
 t=dt(c['decision']);w,south,e,n=c['box'];k=c['id']
 for h in (1,3):
  j=read(R/f'pima-proxy-{k}-{h}h.json');start,end=[dt(x).replace(tzinfo=MST)for x in j['timeframe']];assert start==t and end==t+h*H
  with np.load(O/f'{k}-{h}h.npz')as z:
   rain=z['pass2'];x,dx,_,y,_,dy=z['transform'];ny,nx=rain.shape
   for a in s:
    lon,lat=float(a['longitude']),float(a['latitude']);sid=a['site'];
    if not(w<=lon<=e and south<=lat<=n):continue
    v=j['data'].get(sid);v0=None;st=None;status='missing'
    if v is not None and sid not in set(map(str,j['missing'])):
     tt=dt(v[0]).replace(tzinfo=MST);st=tt.astimezone(datetime.timezone.utc).isoformat();v0=float(v[1]);status='timestamp in window'if start<=tt<=end and math.isfinite(v0) and 0<=v0<=25 else 'timestamp outside window or invalid'
    # County output includes synthetic end stamps and no QA class. No verified zero or approved designation.
    if status=='timestamp in window' and v0==0:status='zero; reporting completeness unknown'
    i=math.floor((lon-x)/dx);ix=math.floor((lat-y)/dy);rad=float(rain[ix,i])if 0<=i<nx and 0<=ix<ny and np.isfinite(rain[ix,i])else None
    rows.append(dict(case=k,horizon=h,site=sid,name=a['name'],network=a['source'],lat=lat,lon=lon,window_start=start.isoformat(),window_end=end.isoformat(),source_timestamp_utc=st,source_value_in=v0,status=status,current_inventory_maintenance=a['UnderMaintenance'],inventory_retrieved=reg['meta']['created'],gauge_in=v0 if status=='timestamp in window' and v0>0 else None,pass2_point_in=rad,approval_status='not provided',actual_receipt=None))
with open(O/'pima-rain.csv','w')as f:
 q=csv.DictWriter(f,list(rows[0]),lineterminator='\n');q.writeheader();q.writerows(rows)
from collections import Counter
print(Counter((r['case'],r['horizon'],r['status'])for r in rows));print(sorted([r for r in rows if r['gauge_in']is not None],key=lambda x:-x['gauge_in'])[:5])
