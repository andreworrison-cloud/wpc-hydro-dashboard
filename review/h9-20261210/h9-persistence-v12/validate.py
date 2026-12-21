from pathlib import Path
import csv,json,hashlib,math
from collections import Counter
from datetime import datetime
import numpy as np
P=Path(__file__).resolve().parent; O=P/'out';V=P.parent/'transfer11';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text());rows=lambda n:list(csv.DictReader(open(O/n)));dt=lambda x:datetime.fromisoformat(x.replace('Z','+00:00'))
assert sha(P/'frozen.json')=='997be3bd4b0fc18b2fd12f57f04fe66d0e3f40d098c3959eb4449ac2b1677077'
assert sha(V/'frozen.json')==read(P/'frozen.json')['v11_sha256'];C={c['id']:c for c in read(V/'frozen.json')['cases']+read(P/'frozen.json')['cases']};r=rows('joined-basins.csv');assert len(r)==len({(x['case'],x['site'],x['horizon'])for x in r})==120
assert len(read(P/'geometry.json')['features'])==16
assert Counter((x['group'],x['horizon'])for x in r if x['eligible']=='True')=={('v11 development','1'):24,('v11 development','3'):21,('SW transfer','1'):3,('SW transfer','3'):2}
assert all(not x['actual_receipt'] for x in r)
for x in r:
 if x['eligible']=='True':assert float(x['common_cov'])>=99 and all(x[k] for k in ['stationary','motion','hrrr','blend','anchored','anchored_blend','pass2'])
 else:assert not x['anchored'] and not x['pass2']
for x in rows('metrics.csv'):
 rr=[v for v in r if v['horizon']==x['horizon'] and v['eligible']=='True' and(x['group']=='all'or x['group']==v['group'])and(x['role']=='all'or x['role']==v['role'])and(x['case']=='all'or x['case']==v['case'])];n=Counter(v['case']for v in rr);assert len(rr)==int(x['n']) and len(n)==int(x['cases']);assert math.isclose(sum(abs(float(v[x['method']])-float(v['pass2']))/n[v['case']] for v in rr)/len(n),float(x['mae']),abs_tol=1e-10)
for x in rows('persistence-radar-clocks.csv'):
 assert not x['receipt'];assert (dt(x['valid'])<=dt(x['modified'])<=dt(C[x['case']]['decision']))==(x['qualified']=='True')
for k,c in C.items():
 home=P if k in {x['id'] for x in read(P/'frozen.json')['cases']} else V; gl=read(home/'out'/f'{k}-glm.json');assert gl['n_good']==gl['n_expected']==60 and gl['receipt']is None and not gl['gaps']
 for x in gl['sources']:assert dt(x['archive'])<=dt(c['decision'])<dt(x['retrieved']) and sha(home/'raw'/k/'glm'/x['file'])==x['sha256']
 for h in (1,3):
  with np.load(home/'out'/f'{k}-{h}h.npz')as z:assert not {'ffg','surplus'}&set(z.files)
  p=O/f'{k}-{h}h-anchored.npz'
  if p.exists():
   with np.load(p)as z:assert np.array_equal(z['common'],np.logical_and.reduce([np.isfinite(z[x])for x in ['stationary','motion','hrrr','blend','anchored','anchored_blend','pass2']]))
 p=O/f'{k}-persistence.npz'
 if p.exists():
  with np.load(p)as z:
   a=z['anchor_weight'];assert np.nanmin(a)>=0 and np.nanmax(a)<=.5;assert np.all(z['longest'][np.isfinite(a)]<=z['count'][np.isfinite(a)])
assert all(x['receipt'] is None and x['delay_hours']>31 for x in read(O/'ffg-mirror-audit.json'))
assert Counter(x['status']for x in rows('flow-status.csv'))=={'approved':40,'provisional-inclusive':20,'incomplete or invalid':4}
assert len(rows('soil-context.csv'))==32 and all(float(x['coverage_pct'])>=99 and not x['actual_receipt']for x in rows('soil-context.csv'))
assert all(float(x['imperv_cov'])>=90 and float(x['slope_cov'])>=99 for x in r if x['group']=='SW transfer')
g=rows('pima-rain.csv');assert len(g)==500 and all(not x['actual_receipt'] and x['approval_status']=='not provided' for x in g)
assert Counter((x['case'],x['horizon'])for x in g if x['gauge_in'])=={('tus-20240726-00','3'):94,('tus-20240719-00','3'):41}
assert all(dt(x['window_start'])<=dt(x['source_timestamp_utc'])<=dt(x['window_end']) and float(x['gauge_in'])>0 for x in g if x['gauge_in'])
assert all(x['approved_complete']=='False' for x in rows('point-gauges.csv'))
n=0;deleted=[];gaps=[]
for m in (P/'raw').rglob('*.json'):
 try:j=read(m)
 except Exception:continue
 if not isinstance(j,dict):continue
 if 'sha256'in j and 'url'in j:
  if m.name.endswith('-soil.json'):
   assert sha(m.with_suffix('.tif'))==j['crop_sha256'];continue
  p=m.with_suffix('')
  if m.name.endswith('-nwm.nc.json'):
   q=read(m.with_name(m.name.replace('-nwm.nc.json','-soil.json')));assert q['sha256']==j['sha256'] and q['generation'] in j['url'];deleted.append(m.name);continue
  assert p.exists() and sha(p)==j['sha256'],str(p);n+=1
 if 'error'in j and 'url'in j:gaps.append(str(m.relative_to(P)))
files=[p for p in sorted((P/'raw').rglob('*'))if p.is_file()]+[p for p in sorted(O.iterdir())if p.is_file()and p.name not in ('sha256.txt','validation.json')]+[p for p in sorted(P.iterdir())if p.is_file()]
(O/'sha256.txt').write_text(''.join(f'{sha(p)}  {p.relative_to(P)}\n'for p in files))
result=dict(frozen_sha256=sha(P/'frozen.json'),source_sidecars_verified=n,new_glm=240,development_glm=360,recoverable_nwm_full_sources=deleted,new_basin_count=16,basin_horizon_opportunities=120,common_support={'1h':27,'3h':23},new_approved_flow=40,new_provisional_inclusive=20,new_incomplete_flow=4,positive_county_rain_windows=135,late_ffg_mirror=4,sha256_entries=len(files),actual_receipt_claims=0,retained_failed_sidecars=gaps,desk_vm_switches=500)
(O/'validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
