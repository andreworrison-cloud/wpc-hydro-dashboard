from pathlib import Path
from collections import Counter
from datetime import datetime,timezone
from email.utils import parsedate_to_datetime
import hashlib,json,csv,numpy as np
P=Path(__file__).resolve().parent;O=P/'out';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();dt=lambda x:datetime.fromisoformat(x.replace('Z','+00:00'));read=lambda p:json.load(open(p));rows=lambda n:list(csv.DictReader(open(O/n)))
assert sha(P/'frozen.json')=='12ce30cc8c32155abd8e44a5b5ed918f19520ff4400bcb20d430f6b2e1450f70'
cases=read(P/'frozen.json')['cases'];r=rows('basins.csv');assert len(r)==56 and len({(x['case'],x['site'],x['horizon'])for x in r})==56
assert len(read(P/'geometry.json')['features'])==14;assert not any(x['region']=='phx'for x in r)
assert Counter(x['horizon']for x in r if x['eligible']=='True')=={'1':24,'3':21}
assert Counter(x['horizon']for x in r if x['eligible']=='True'and x['role']=='documented event')=={'1':12,'3':11}
assert all(not x['gauge_receipt'] for x in r);assert all(not x['soil'] and not x['burn'] for x in r)
assert len(rows('ffg-clocks.csv'))==18 and all(x['status']=='late archive'and not x['receipt'] for x in rows('ffg-clocks.csv'))
assert Counter(x['status']for x in rows('flow-status.csv'))=={'approved':54,'incomplete or invalid':2}
for x in r:
 if x['quiet']=='True':assert min(float(x['prior2h_cov']),float(x['pass2_coverage']))>=99 and float(x['prior2h'])<=.05 and float(x['pass2_independent'])<=.05
for c in cases:
 k=c['id'];t=dt(c['decision']);gl=read(O/(k+'-glm.json'));assert gl['n_good']==gl['n_expected']==60 and not gl['gaps'] and gl['receipt']is None
 for x in gl['sources']:
  assert dt(x['archive'])<=t<dt(x['retrieved']) and sha(P/'raw'/k/'glm'/x['file'])==x['sha256']
 for h in (1,3):
  with np.load(O/f'{k}-{h}h.npz')as z:
   assert not {'ffg','surplus'}&set(z.files);m=z['common'];assert m.any() and np.array_equal(m,np.logical_and.reduce([np.isfinite(z[x])for x in ['hrrr','stationary','motion','local','blend','local_blend','pass2']]))
   assert z['glm_previous'].shape[1]==z['glm_latest'].shape[1]==2
n=0;gaps=[]
for m in (P/'raw').rglob('*.json'):
 try:j=read(m)
 except Exception:continue
 if isinstance(j,dict)and 'sha256'in j and 'url'in j:
  p=m.with_suffix('');assert p.exists() and sha(p)==j['sha256'],str(p);n+=1
 if isinstance(j,dict)and 'error'in j and 'url'in j:gaps.append(str(m.relative_to(P)))
files=[p for p in sorted((P/'raw').rglob('*'))if p.is_file()]+[p for p in sorted(O.iterdir())if p.is_file() and p.name not in ('sha256.txt','validation.json')]
(O/'sha256.txt').write_text(''.join(f'{sha(p)}  {p.relative_to(P)}\n'for p in files))
result=dict(frozen_sha256=sha(P/'frozen.json'),source_sidecars_verified=n,glm_complete=360,late_ffg=18,basin_windows=56,common_support={'1h':24,'3h':21},approved_flow_chains=54,incomplete_flow_chains=2,raw_and_output_sha256_entries=len(files),historical_receipt_claims=0,retained_failed_attempt_sidecars=gaps)
(O/'validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
