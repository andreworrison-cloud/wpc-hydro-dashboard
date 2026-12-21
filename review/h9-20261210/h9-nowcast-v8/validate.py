"""Offline integrity and numerical consistency checks (not forecast validation)."""
from pathlib import Path
import csv,json,hashlib,datetime,collections
import numpy as np
P=Path(__file__).resolve().parent; B=P.parent; O=P/'out'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(n):return list(csv.DictReader(open(O/n)))
def dt(t):return datetime.datetime.fromisoformat(t.replace('Z','+00:00'))
assert sha(P/'frozen.json')=='9d7c878622a97b36dc96479e88de61be688c2558b87076908bd5c2924b039695'
f=json.load(open(P/'frozen.json')); cs={c['id']:c for c in f['targeted']}
q=rows('targeted-quarter-clocks.csv'); assert len(q)==160
q8=[]
for c in cs:
 p=P/'raw'/c/'q08.npz'
 with np.load(p) as z:
  m=json.loads(z['meta'].item());assert dt(m['valid'])==dt(cs[c]['start'])+datetime.timedelta(hours=2)
  assert sha(B/m['raw_path'])==m['sha256'];q8.append({'case':c,**m})
for r in q:assert sha(B/r['raw_path'])==r['sha256'] and not r['actual_receipt'] and dt(r['valid'])<=dt(r['archive_modified'])
for r in rows('targeted-clocks.csv'):
 assert dt(r['init'])==dt(r['decision'])-datetime.timedelta(hours=2)
 assert dt(r['model_clock'])<=dt(r['decision']) and dt(r['radar_last'])<=dt(r['radar_archive'])<=dt(r['decision'])
 assert r['method']=='translation' and float(r['correlation'])>=.3 and not r['actual_receipt']
for c in cs:
 for h in (1,3):
  with np.load(O/f'{c}-{h}h.npz') as z, np.load(O/f'{c}-1h.npz') as a:
   fields=[z[k] for k in ('hrrr','stationary','motion','blend','observed')]
   assert np.array_equal(z['common'],np.logical_and.reduce([np.isfinite(v) for v in fields]))
   assert np.allclose(z['blend'],.5*(a['motion']-a['hrrr'])+z['hrrr'],equal_nan=True,atol=1e-6)
   for v in fields:assert np.nanmin(v)>=0
b=rows('broad-opportunities.csv');t=rows('targeted-basins.csv');tr=rows('transfer-opportunities.csv')
for r in b:
 assert not r['actual_receipt'] and not r['ffg_receipt'] and not r['gauge_receipt']
 if r['eligible']=='True':
  for k in ('rain15_archive','rain30_archive','rain60_archive','previous60_archive','qpf_archive','soil_valid','soil_created'):assert dt(r[k])<=dt(r['decision'])
  assert dt(r['ffg_archive'])>dt(r['decision'])
for rs in (b,t,tr):
 assert len({(r['case'],r['site'],r['decision'],r['horizon'])for r in rs})==len(rs)
def counts(rs,field='eligible',val='True'):
 return {h:sum(x[field]==val and int(x['horizon'])==h for x in rs)for h in (1,3)}
assert len(b)==572 and counts(b)=={1:94,3:73} and counts(t)=={1:89,3:81}
p=rows('point-rain-check.csv');assert len(p)==18 and all(x['approved_complete']=='True' and not x['receipt'] for x in p)
# Test displacement convention against a known translating feature without running the batch.
from scipy.ndimage import shift
from scipy.signal import correlate
from scipy.ndimage import minimum_filter
source=(P/'targeted.py').read_text();scope=dict(np=np,correlate=correlate,minimum_filter=minimum_filter)
exec(source[source.index('def translate('):source.index('def projections(')],scope)
y,x=np.indices((100,100));old=np.exp(-((x-50)**2+(y-50)**2)/50);new=shift(old,(6,-10),order=1,mode='constant',cval=0)
a=scope['translate'](old,new);assert np.allclose(a[:2],[3,-5]) and a[2]>.99
result={'frozen_sha256':sha(P/'frozen.json'),'broad_total':len(b),'broad_eligible':counts(b),'targeted_eligible':counts(t),'transfer_status':dict(collections.Counter(x['transfer_status'] for x in tr)),'primary_quarter_sha_verified':len(q),'extra_prior_quarter_sha_verified':len(q8),'point_intervals_approved_complete':len(p),'grid_check':'16 five-field intersections and blend arithmetic verified','synthetic_motion_check':'known +6/-10 cell displacement recovered','actual_receipt_claims':0}
(P/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
(P/'history-extension-metadata.json').write_text(json.dumps(q8,indent=2)+'\n')
print(json.dumps(result,indent=2))
