"""Build a deterministic, offline H9 basin explorer from frozen numerical evidence.
Archive modification times are proxies; outcome and subsequently modified FFG are
available only in the separate review mode. No model or hazard score is trained.
"""
from pathlib import Path
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from collections import defaultdict, Counter
import csv, hashlib, json, math, sys
import numpy as np
from osgeo import ogr
P=Path(__file__).resolve().parent
ROOT=P.parent
sys.path.insert(0,str(ROOT/'atlas'))
from basins import weights
UTC=timezone.utc
DUR=(1,2,4,12)
def read(p):return json.loads(p.read_text())
def csvrows(p):
 with p.open() as f:return list(csv.DictReader(f))
def number(x):return float(x) if x not in (None,'') and math.isfinite(float(x)) else None
def utc(s):return datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(UTC)
def clock(s):return parsedate_to_datetime(s).astimezone(UTC) if s else None
def iso(t):return t.strftime('%Y-%m-%dT%H:%M:%SZ') if t else None
def mins(t,start):return math.ceil((t-start).total_seconds()/60) if t else None
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def avg(a,w):
 mask=np.isfinite(a)&(w>0)
 support=float(w[mask].sum())
 return [round(float(np.average(a[mask],weights=w[mask])/25.4),5) if support>=.9 else None,round(support*100,3)]
def write(p,rows):
 with p.open('w') as f:
  w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def main():
 cities={};cases=[];inputs={};usage=[];metrics=[];validation=[]
 def tracked(p):
  inputs[str(p.relative_to(ROOT))]=digest(p)
  return p
 forecasts=defaultdict(dict)
 for r in csvrows(tracked(ROOT/'surplus-windows/basin-scores.csv')):
  if r['duration']=='6':forecasts[r['shift']][r['site']]=r
 for source in ('transfer','upstream'):
  home=ROOT/source;raw=home/'raw'
  citydefs=read(tracked(home/'cities.json'))
  selected=[s for s in read(tracked(home/'basins.json')) if s['decision']=='selected']
  static={s['site']:s for s in csvrows(tracked(home/'ground.csv'))}
  for c,label,bbox,*_ in citydefs:
   sites=[]
   for s in selected:
    if s['city']!=c:continue
    f=read(tracked(raw/(s['site']+'.geojson')))['features'][0]
    geom=f['geometry']; assert geom['type'] in ('Polygon','MultiPolygon')
    g=ogr.CreateGeometryFromJson(json.dumps(geom));assert g.IsValid()
    # Preserve geometry; round display coordinates only; all analysis uses the saved geometry.
    def rnd(x):return [rnd(a) for a in x] if isinstance(x,list) else round(x,6)
    r=static[s['site']]
    sites.append(dict(id=s['site'],name=s['name'],point=[s['lon'],s['lat']],geometry=dict(type=geom['type'],coordinates=rnd(geom['coordinates'])),area=s['area'],imperv=number(r['imperv_pct']) if number(r['imp_cov_pct'])>=90 else None,impervCoverage=number(r['imp_cov_pct']),slope=number(r['slope_pct']) if number(r['slope_cov_pct'])>=90 else None,slopeCoverage=number(r['slope_cov_pct']),relief=number(r['relief_m']),reliefCoverage=number(r['elev_cov_pct'])))
   cities[c]=dict(name=label,sites=sites,box=read(tracked(home/'boxes.json'))[c])
  events=read(tracked(home/'events.json'));responses=csvrows(tracked(home/'responses.csv'));duration=csvrows(tracked(home/'duration.csv'))
  if source=='upstream':
   events+=read(tracked(home/'extra-events.json'));responses+=csvrows(tracked(home/'extra-responses.csv'));duration+=csvrows(tracked(home/'extra-duration.csv'))
  lookup={(r['shift'],r['site']):r for r in responses};dur={(r['shift'],r['site']):r for r in duration}
  for e in events:
   k=e['id'];city=e['city'];start=utc(e['start']);end=start+timedelta(hours=6)
   with np.load(tracked(raw/(k+'-radar.npz'))) as r:
    a=r['mm'];gt=r['transform'];meta=json.loads(r['meta'].item())
   assert a.shape[0]==len(meta)==26
   for j in range(24):
    assert utc(meta[j]['valid'])==start+timedelta(minutes=15*(j+1)) and meta[j]['product']=='RadarOnly_QPE_15M'
   assert utc(meta[24]['valid'])==end and meta[24]['product']=='MultiSensor_QPE_06H_Pass2'
   clocks=[clock(m['modified']) for m in meta]
   assert all(c is None or c>=utc(m['valid']) for c,m in zip(clocks,meta))
   prior_path=raw/(k+'-previous.npz')
   with np.load(tracked(prior_path)) as p:
    pmm=p['mm'];assert np.array_equal(p['transform'],gt) and p['valid'].item()==start.timestamp()
    psha=p['source'].item()
   tag='kc-previous.gz' if k=='kc-071706' and source=='transfer' else k+'-prior.gz'
   prior=read(tracked(raw/(tag+'.source')));assert prior['sha256']==psha
   pclock=clock(prior['modified']);assert pclock is None or pclock>=start
   soil=read(tracked(raw/(k+'-soil.json')));assert utc(soil['valid'])==start-timedelta(hours=2) and utc(soil['timeCreated'])<=start
   # Preserve time created, archived access, valid and source metadata, not backdated receipts.
   qmeta=[dict(valid=m['valid'],published=iso(c),acquired=m.get('accessed'),hash=m['sha256'],url=m['url']) for m,c in zip(meta[:24],clocks[:24])]
   avail=[mins(c,start) for c in clocks[:24]];priorAvail=mins(pclock,start)
   by={}
   for s in cities[city]['sites']:
    sid=s['id'];r=lookup[k,sid];d=dur[k,sid]
    orig=read(raw/(sid+'.geojson'))['features'][0]['geometry'];wg=weights(orig,gt,a.shape[1:])
    # Each duration uses only its own quarters and their common finite support; no
    # dependence on future coverage or on subsequent gauge-corrected products.
    vals={str(n):[] for n in DUR};cum=[]
    for j in range(24):
     for n in DUR:
      vals[str(n)].append(avg(np.sum(a[j-n+1:j+1],axis=0),wg) if j+1>=n else [None,None])
     cum.append(avg(np.sum(a[:j+1],axis=0),wg))
    pr=avg(pmm,wg);pass2=avg(a[24],wg)
    assert abs(pr[0]-float(d['prior_in']))<0.00002 if pr[0] is not None and d['prior_in'] else True
    assert abs(pass2[0]-float(r['pass2_in']))<0.00002 if pass2[0] is not None and r['pass2_in'] else True
    q=forecasts.get(k,{}).get(sid)
    if q is not None:
     q={x:number(q[x]) for x in ('coverage','qpf_in','ffg_in','signed_in','radar_in','pass2_in')}
     assert q['signed_in'] is None or abs(q['qpf_in']-q['ffg_in']-q['signed_in'])<.00003
    approved=r['status']=='approved'
    by[sid]=dict(soil=number(r['sat_pct']) if number(r['sat_cov_pct'])>=90 else None,soilCoverage=number(r['sat_cov_pct']),values=vals,cumulative=cum,prior=pr,pass2=pass2,flow=dict(status=r['status'],edge=r['edge']=='1',rise=number(r['peak']) if approved else None,peak=r['peak_utc'] if approved else None,baseline=number(r['baseline_cfs']) if approved else None,high=number(r['highest_cfs']) if approved else None,samples=int(r['samples'])),forecast=q)
    # Only actual replay slots (five-minute snapshots after start, including +360).
    for n in DUR:
     used=0;missing=0;stale=0;warming=0
     for minute in range(5,361,5):
      visible=[j for j,z in enumerate(avail) if z is not None and z<=minute and 15*(j+1)<=minute]
      if not visible:
       warming+=1;continue
      j=max(visible)
      if j+1<n: warming+=1;continue
      if minute-15*(j+1)>30:stale+=1;continue
      if any(z is None or z>minute for z in avail[j-n+1:j+1]) or vals[str(n)][j][0] is None:missing+=1;continue
      used+=1
     usage.append(dict(shift=k,city=city,site=sid,duration_min=15*n,slots=72,available=used,warmup=warming,stale=stale,missing=missing))
    # These are coverage checks, never response skill.
    if by[sid]['soil'] is None:validation.append(dict(shift=k,site=sid,reason='soil coverage below 90% or no value'))
   fmeta=None
   if k in forecasts:
    f=read(tracked(ROOT/'surplus-windows'/(k+'-sources.json')))
    fmeta=dict(init=f['model_init'],guidance=f['ffg_selected_snapshot'],modified=f['ffg']['last_modified'])
    assert utc(fmeta['modified'])>end
   cases.append(dict(id=k,city=city,start=iso(start),end=iso(end),rank=e['rank'],airport=e['airport_in'],availability=avail,quarterSources=qmeta,priorAvailability=priorAvail,priorSource=dict(valid=iso(start),published=iso(pclock),acquired=prior.get('accessed'),hash=psha,url=prior['url']),pass2Source=dict(valid=iso(end),published=iso(clocks[24]),acquired=meta[24].get('accessed'),hash=meta[24]['sha256'],url=meta[24]['url']),soilSource=dict(valid=iso(utc(soil['valid'])),created=iso(utc(soil['timeCreated'])),hash=soil['sha256'],url=soil['url']),forecastSource=fmeta,basins=by))
 assert len(cities)==6 and sum(len(c['sites']) for c in cities.values())==79 and len(cases)==26
 states=read(tracked(P/'states.geojson'))
 # Archive all inputs via hashes, but embed only simplified geographic display information.
 states=[dict(name=f['properties']['name'],geometry=f['geometry']) for f in states['features'] if f['properties']['name'] not in ('Alaska','Hawaii','Puerto Rico')]
 cases.sort(key=lambda e:(e['city'],e['start']))
 data=dict(schema=1,regions=cities,cases=cases,states=states,default='kc-071706',notes='Historical archive replay. Publication clocks are archive modification proxies, not WPC receipts. No warning score.')
 (P/'data.json').write_text(json.dumps(data,separators=(',',':'),allow_nan=False)+'\n')
 write(P/'availability.csv',usage)
 summary=[]
 for n in DUR:
  rows=[r for r in usage if r['duration_min']==n*15]
  summary.append(dict(duration_min=n*15,basin_slots=sum(r['slots'] for r in rows),available=sum(r['available'] for r in rows),warmup=sum(r['warmup'] for r in rows),stale=sum(r['stale'] for r in rows),missing=sum(r['missing'] for r in rows)))
 write(P/'availability-summary.csv',summary)
 (P/'input-sha256.txt').write_text(''.join(h+'  '+p+'\n' for p,h in sorted(inputs.items())))
 (P/'audit.json').write_text(json.dumps(dict(regions=len(cities),watersheds=sum(len(c['sites']) for c in cities.values()),windows=len(cases),basin_windows=sum(len(c['basins']) for c in cases),forecast_review_windows=sum(c['forecastSource'] is not None for c in cases),missing_soil=validation,availability=summary),indent=2)+'\n')
 print((P/'audit.json').read_text())
if __name__=='__main__':main()
