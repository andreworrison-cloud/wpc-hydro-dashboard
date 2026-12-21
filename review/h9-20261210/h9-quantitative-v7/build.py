"""Construct retrospective time-paired opportunities; never treat archive timestamps as receipts."""
import csv,json,math,hashlib,sys
from pathlib import Path
from datetime import datetime,timedelta,timezone
from email.utils import parsedate_to_datetime
from collections import defaultdict,Counter
import numpy as np
P=Path(__file__).resolve().parent; B=P.parent; O=P/'out'; F=json.load(open(P/'frozen.json')); C=F['cases']; H=timedelta(hours=1); M=timedelta(minutes=15)
sys.path.insert(0,str(B/'inputs/v5/pair/helpers/atlas'))
from basins import weights
def read(p):return json.load(open(p))
def dt(s):
 if not s:return None
 try:return datetime.fromisoformat(s.replace('Z','+00:00'))
 except ValueError:return parsedate_to_datetime(s)
def iso(t):return t.isoformat().replace('+00:00','Z') if t else None
def num(x):
 try:
  v=float(x); return v if math.isfinite(v) else None
 except (ValueError,TypeError):return None
def rows(p):return list(csv.DictReader(open(p)))
def write(p,rr):
 if not rr:return
 with open(p,'w')as f:
  w=csv.DictWriter(f,list(dict.fromkeys(k for r in rr for k in r)),lineterminator='\n');w.writeheader();w.writerows(rr)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def usgs(c):
 k=c['id']; source=c['source']
 if source=='v4':
  p=P/'raw'/(k+'.json');m=read(P/'raw'/(k+'.meta.json'))
 else:
  root=B/('work/raw' if source=='v6' else 'inputs/v5/phase6/raw');p=root/(k+'-00060');m=read(root/(k+'-00060.json'))
 if not p.exists():return {},m
 assert sha(p)==m['sha256'];d=read(p);assert not any(l['rel']=='next' for l in d['links'])
 result=defaultdict(lambda:defaultdict(list))
 for f in d['features']:
  r=f['properties'];assert r['parameter_code']=='00060'
  if r['monitoring_location_id']in c['sites']:result[r['monitoring_location_id']][dt(r['time'])].append(r)
 return result,m
def ok(v):
 if len(v)!=1:return None
 r=v[0];a=num(r['value'])
 if r['approval_status']!='Approved' or set(r['qualifier'] or [])-{'REVISED'} or r['unit_of_measure']!='ft^3/s' or a is None or a<0:return None
 return a
def outcome(s,t,h,area):
 q=[t+i*M for i in range(-4,4*h+1)]; a=[ok(s.get(v,[]))for v in q]
 if any(v is None for v in a):return None
 return dict(q0=a[4]/area,prior_rise=max(0,a[4]-a[0])/area,rise=max(0,max(a[5:])-a[4])/area,peak_utc=iso(q[5+int(np.argmax(a[5:]))]),gauge_first=iso(q[0]),gauge_last=iso(q[-1]),gauge_receipt=None)
D=read(B/'inputs/v4/phase5/publish/data.json');dc={c['id']:c for c in D['cases']}; prof={(r['case'],r['site']):r for r in rows(B/'work/out/profile-rows.csv')}; q6={(r['case'],r['site'],int(r['duration_min']),dt(r['end'])):(num(r['amount']),num(r['coverage'])) for r in rows(B/'work/out/new-quarters.csv')}; f6={(r['case'],r['site'],int(r['duration']),int(r['end_hour'])):r for r in rows(B/'work/out/new-forecast.csv')}; fk={(r['site'],int(r['duration']),int(r['end_hour'])):r for r in rows(B/'inputs/v5/phase6/publish/kerr-forecast.csv')}
newground={(r['case'],r['site']):r for r in rows(B/'work/out/new-basins.csv')}; kground={r['site']:r for r in rows(B/'inputs/v5/phase6/publish/ground.csv') if r['region']=='kerr'}
K=read(B/'inputs/v5/phase6/publish/kerr-eligible.geojson');Kg={f['properties']['id']:f['geometry']for f in K['features']}
def prepared(c):
 k=c['id']; source=c['source'];S=dt(c['start'])
 if source=='v4':
  x=dc[k];quarter={dt(q['valid']):q for q in x['quarters']}; lookup={v:i for i,v in enumerate(quarter)}
  assert list(quarter)==sorted(quarter)
  d=x['basins'];land={s['id']:s for s in D['regions'][c['region']]['sites']}
  def get(s,n,v):
   i=lookup.get(v)
   if i is None:return None,None
   val=d[s]['values'].get(str(n//15),[])
   return tuple(val[i]) if i<len(val) else (None,None)
  def ground(s):
   a=land[s];b=d[s];so=x['soilSource'] or {};return dict(area=a['area'],imperv=a['imperv'],slope=a['slope'],soil=b['soil'],ic=a['impervCoverage'],sc=a['slopeCoverage'],wc=b['soilCoverage'],soil_valid=so.get('valid'),soil_created=so.get('created'))
  def fore(s,h,j):
   f=x['forecastGroup']
   if not f:return None
   r=f['windows'].get(f'{h}-{j}');b=r['basins'].get(s) if r else None
   if not b:return None
   return dict(qpf=b['qpaired'],ffg=b['ffg'],cov=b['scoverage'],mod=r['hrrr_archive_modified'],ref=r['guidance_ref'],ffgmod=r['guidance_modified'])
  return quarter,get,ground,fore
 root=B/('work/raw' if source=='v6' else 'inputs/v5/phase6/raw')/k
 quarter={};arr=[]
 for i in range(1,25):
  z=np.load(root/f'q{i:02}.npz');m=json.loads(z['meta'].item());v=dt(m['valid']);assert v==S+i*M and m['product']=='RadarOnly_QPE_15M'; assert sha(root/f'q{i:02}.gz')==m['sha256']
  quarter[v]={'valid':m['valid'],'published':m['modified'],'sha':m['sha256']};arr.append(z['mm']/25.4);gt=z['transform']
 A=np.stack(arr)
 if source=='v5':
  ww={s:weights(Kg[s],gt,A.shape[1:],80)for s in c['sites']}
  def get(s,n,v):
   j=int((v-S)/M); n//=15
   if j<n or j>24:return None,None
   a=A[j-n:j].sum(axis=0);w=ww[s];mask=np.isfinite(a)&(w>0);cov=w[mask].sum()*100
   return (float(np.average(a[mask],weights=w[mask])) if cov>=90 else None,cov)
 else:
  def get(s,n,v):return q6.get((k,s,n,v),(None,None))
 def ground(s):
  r=prof[k,s];g=newground[k,s] if source=='v6' else kground[s];return dict(area=num(r['area']),imperv=num(r['imperv']),slope=num(r['slope']),soil=num(r['soil']),ic=num(g['imperv_cov']),sc=num(g['slope_cov']),wc=num(g['soil_cov'] if source=='v6' else g['nwm_soil_cov']),soil_valid=r['soil_valid'],soil_created=r['soil_created'])
 def fore(s,h,j):
  r=f6.get((k,s,h,j))if source=='v6'else fk.get((s,h,j))
  if not r:return None
  return dict(qpf=num(r['qpf'] if source=='v6'else r['hrrr_nominal']),ffg=num(r['ffg']if source=='v6'else r['ffg_in']),cov=num(r['nominal_cov']),mod=r['archive_modified']if source=='v6'else r['hrrr_archive'],ref=r['guidance_ref']if source=='v6'else r['ffg_ref'],ffgmod=r['guidance_modified']if source=='v6'else r['ffg_archive'])
 return quarter,get,ground,fore
out=[]; clockrows=[]; qc=[]; sources=[]
for c in C:
 k=c['id'];S=dt(c['start']); series,meta=usgs(c);sources.append(dict(case=k,source=c['source'],**{x:meta.get(x)for x in ['url','retrieved_utc','sha256','error','status']}))
 quarter,get,ground,fore=prepared(c);stats=Counter()
 for v,q in quarter.items():clockrows.append(dict(case=k,valid=iso(v),published=iso(dt(q.get('published'))),hash=q.get('sha'),archive_only=True))
 for s in c['sites']:
  a=ground(s); area=a['area']; sv=dt(a['soil_valid']);sp=dt(a['soil_created']);ground_ok=all(num(a[x]) is not None for x in ['area','imperv','slope','soil','ic','sc','wc']) and min(a['ic'],a['sc'],a['wc'])>=90 and sv and sp and sv<=S and sp<=S
  g={x:a[x]for x in ['area','imperv','slope','soil','ic','sc','wc','soil_valid','soil_created']}
  for typ,anchors in [('radar',[4,5]),('nominal',[1,2,3])]:
   for j in anchors:
    t=S+j*H
    for h in [1,3]:
     r=dict(case=k,region=c['region'],role=c['role'],site=s,experiment=typ,decision=iso(t),horizon=h,**g,ground_ok=bool(ground_ok))
     target=outcome(series.get(s,{}),t,h,area)
     reason=[]
     if not ground_ok:reason.append('landscape_or_soil_clock')
     if not target:reason.append('approved_exact_gauge_chain')
     else:r.update(target)
     if typ=='radar':
      latest=max((v for v,q in quarter.items()if v<=t and dt(q.get('published')) and v<=dt(q['published'])<=t),default=None)
      if latest is None or t-latest>2*M:reason.append('radar_clock')
      else:
       r.update(rain_end=iso(latest),rain_age_min=(t-latest).total_seconds()/60)
       for dur in [15,30,60,180]:
        n=dur//15;qq=[quarter.get(latest-i*M)for i in range(n)];val,cov=get(s,dur,latest)
        if not all(q and dt(q.get('published')) and dt(q['valid'])<=dt(q['published'])<=t for q in qq) or val is None or cov is None or cov<99.99:
         reason.append('rain'+str(dur));continue
        r['rain'+str(dur)]=val;r['rain'+str(dur)+'_coverage']=cov;r['rain'+str(dur)+'_archive_latest']=iso(max(dt(q['published'])for q in qq))
     else:
      f=fore(s,h,j+h)
      if not f or any(f[x] is None for x in ['qpf','ffg','cov','mod','ref','ffgmod']) or f['cov']<90 or f['ffg']<=0 or dt(f['mod'])>t or dt(f['ref'])>t:reason.append('nominal_forecast_support_clock')
      else:r.update(qpf=f['qpf'],ffg=f['ffg'],ratio=f['qpf']/f['ffg'],qpf_cov=f['cov'],qpf_archive=iso(dt(f['mod'])),ffg_ref=iso(dt(f['ref'])),ffg_archive=iso(dt(f['ffgmod'])),ffg_clock_ok=dt(f['ffgmod'])<=t,ffg_receipt=None)
     r['eligible']=not reason;r['gaps']=';'.join(reason)
     out.append(r);stats.update(reason or ['eligible_'+typ])
 qc.append(dict(case=k,region=c['region'],sites=len(c['sites']),recorded_sites=len(series),**stats))
 print(k,stats['eligible_radar'],stats['eligible_nominal'],flush=True)
write(O/'opportunities.csv',out);write(O/'case-coverage.csv',qc);write(O/'radar-clocks.csv',clockrows);write(O/'gauge-sources.csv',sources)
