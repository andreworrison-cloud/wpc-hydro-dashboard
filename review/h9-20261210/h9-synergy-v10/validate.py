from pathlib import Path
import hashlib,csv,json,math
from collections import Counter
from datetime import datetime
import numpy as np
P=Path(__file__).resolve().parent;B=P.parent;O=P/'out'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):return list(csv.DictReader(open(p)))
assert sha(P/'frozen.json')=='f29bda7d477aa24bac970c4a4c93f59b92bf71126d4af082380037fd85ce9ed6'
assert sha(B/'evolution/frozen.json')==json.load(open(P/'frozen.json'))['prior_freeze_sha256']
n=0
manifest=[]
for p in sorted((P/'raw').rglob('*')):
 if p.is_file() and p.suffix!='.json':
  m=json.load(open(p.with_suffix(p.suffix+'.json')));assert sha(p)==m['sha256'] and m['retrieved_utc'];n+=1
  manifest.append(dict(path=str(p.relative_to(P)),sha256=m['sha256'],modified=m['modified'],retrieved_utc=m['retrieved_utc'],url=m['url']))
(O/'sources.json').write_text(json.dumps(manifest,indent=2)+'\n')
r=rows(O/'basins.csv');old={(x['case'],x['site'],x['horizon']):x for x in rows(B/'evolution/out/opportunities.csv')if x['reference']=='pass2'};assert len(r)==len(old)==326
assert len({(x['case'],x['site'],x['horizon'])for x in r})==len(r)
m=rows(O/'clocks.csv');assert len(m)==12 and all(not x['receipt']for x in m);assert sum(bool(x['abi_gap'])for x in m)==1
for x in m:
 t=datetime.fromisoformat(x['decision'].replace('Z','+00:00'))
 for k in ['env_archive','radar_archive','abi_latest_end','abi_latest_created','abi_latest_archive','abi_older_end','abi_older_created','abi_older_archive']:
  if x[k]:assert datetime.fromisoformat(x[k].replace('Z','+00:00'))<=t
for x in r:
 y=old[x['case'],x['site'],x['horizon']]
 assert x['v9_eligible']==y['eligible']
 assert (x['eligible']=='True')==(float(x['common_cov'])>=99)
 assert x['rise']==y['rise']
 if x['eligible']=='True':
  assert x['v9_eligible']=='True'
  for k in ['stationary','motion','hrrr','blend','growth','adaptive','pass2']:assert math.isclose(float(x[k]),float(y['observed'if k=='pass2'else k]),rel_tol=1e-10,abs_tol=1e-10)
  assert (x['positive_residual']=='True')==(float(x['pass2'])-float(x['blend'])>=.25)
  assert all(float(x[k])>=0 for k in ['local','local_blend','pass2'])
 if x['env_screen']:assert (x['env_screen']=='True')==(float(x['pw'])>=35 and float(x['cape'])>=250 and (float(x['ascent'])>0 or float(x['mfc'])>0))
 if x['abi_screen']:assert float(x['abi_pair_cov'])>=90 and (x['abi_screen']=='True')==(float(x['abi_cold_cool_frac'])>=.1)
for p in sorted(O.glob('*.npz')):
 with np.load(p)as a,np.load(B/'evolution/out'/p.name)as b:
  assert all(np.array_equal(a[k],b[k],equal_nan=True)for k in ['transform','stationary','motion','hrrr','blend','growth','adaptive','pass2'])
  assert np.isfinite(a['local'][a['common']]).all() and np.isfinite(a['local_blend'][a['common']]).all()
  with np.load(O/(p.name.rsplit('-',1)[0]+'-1h.npz'))as one:
   assert np.allclose(a['local_blend'],b['blend']+.5*(one['local']-one['motion']),equal_nan=True)
  assert np.nanmin(a['pw'])>=0 and np.nanmin(a['cape'])>=0
  if 'bt'in a:assert np.nanmin(a['bt'])>=150 and np.nanmax(a['bt'])<=350
metrics=rows(O/'metrics.csv')
for x in metrics:
 z=[y for y in r if y['eligible']=='True'and y['horizon']==x['horizon']and (x['group']=='all'or x['group']==y['group']or x['group']==y['case'])]
 ncases=Counter(y['case']for y in z);assert len(z)==int(x['n']) and len(ncases)==int(x['cases'])
 w=np.array([1/ncases[y['case']]for y in z]);w/=w.sum();assert math.isclose(float(x['mae']),float(w@np.array([abs(float(y[x['method']])-float(y['pass2']))for y in z])),abs_tol=1e-12)
out={'status':'PASS','raw_hashes_verified':n,'frozen_hash':sha(P/'frozen.json'),'case_clocks':len(m),'abi_missing_cases':1,'unique_basin_horizon_rows':len(r),'matched':{h:sum(x['eligible']=='True'and x['horizon']==h for x in r)for h in ['1','3']},'baseline_values_identical':True,'maps':len(list(O.glob('*.npz'))),'metric_rows_recalculated':len(metrics),'actual_receipts':0}
(O/'validation.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
