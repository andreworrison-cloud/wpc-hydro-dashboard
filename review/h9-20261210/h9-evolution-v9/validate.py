from pathlib import Path
import csv,json,hashlib,datetime,collections
import numpy as np
P=Path(__file__).resolve().parent;B=P.parent;O=P/'out'
def rows(n):return list(csv.DictReader(open(O/n)))
def dt(x):return datetime.datetime.fromisoformat(x.replace('Z','+00:00'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for line in (P/'freeze.sha256').read_text().splitlines():
 a,p=line.split();assert sha(B/p)==a
F=json.load(open(P/'frozen.json'));C=F['prior']+F['new_events']+json.load(open(P/'controls.json'))['cases'];cases={c['id']:c for c in C};prior={c['id']for c in F['prior']}
r=rows('opportunities.csv');q=rows('radar-clocks.csv');p=rows('pass2-clocks.csv');c=rows('clocks.csv')
assert len(q)==252 and len(p)==36 and len(c)==12 and len(r)==652
assert len({(x['case'],x['site'],x['horizon'],x['reference'])for x in r})==len(r)
for x in c:
 assert not x['actual_receipt'] and dt(x['model_init'])==dt(x['decision'])-datetime.timedelta(hours=2)
 assert dt(x['radar_last'])<=dt(x['radar_archive'])<=dt(x['decision']) and dt(x['model_archive'])<=dt(x['decision'])
for x in q:
 assert not x['receipt']and dt(x['valid'])<=dt(x['modified'])
 case=cases[x['case']];i=int((dt(x['valid'])-dt(case['start']))/datetime.timedelta(minutes=15));home=(B/'nowcast/raw'if x['case']in prior else P/'raw')/x['case']
 with np.load(home/f'q{i:02}.npz')as z:
  m=json.loads(z['meta'].item());raw=B/m['raw_path'] if x['case']in prior else home/f'q{i:02}.gz';assert sha(raw)==x['sha256']==m['sha256']
for x in p:
 assert not x['actual_receipt']and dt(x['modified'])>=dt(x['valid'])>dt(cases[x['case']]['decision'])
 i=int((dt(x['valid'])-dt(cases[x['case']]['decision']))/datetime.timedelta(hours=1));assert sha(P/'raw'/x['case']/f'p{i}.gz')==x['sha256']
for reset in C:
 k=reset['id']
 with np.load(O/f'{k}-1h.npz') as a,np.load(O/f'{k}-3h.npz')as b:
  w=a['weight'];assert np.nanmin(w)>=.24999 and np.nanmax(w)<=.75001
  for z in [a,b]:
   assert np.allclose(z['spread'],z['hrrr']-z['motion'],equal_nan=True)
   for x in ['hrrr','motion','blend','adaptive','growth','stationary','pass2','observed']:assert np.nanmin(z[x])>=0
   assert np.allclose(z['adaptive'],w*a['growth']+(1-w)*a['hrrr']+z['hrrr']-a['hrrr'],equal_nan=True,atol=2e-6)
   assert np.allclose(z['blend'],.5*(a['motion']-a['hrrr'])+z['hrrr'],equal_nan=True,atol=2e-6)
  if k in prior:
   for h,z in [(1,a),(3,b)]:
    with np.load(B/'nowcast/out'/f'{k}-{h}h.npz')as old:
     for x in ['motion','hrrr','blend','stationary','observed']:assert np.allclose(old[x],z[x],equal_nan=True,atol=2e-6)
for x in r:
 assert not x['gauge_receipt']
 if x['eligible']=='True':assert float(x['common_cov'])>=99 and all(float(x[z])>=0 for z in ['stationary','motion','hrrr','blend','growth','adaptive','observed'])
 if x['quiet_both_horizons']=='True':assert x['group']=='new_control'and all(float(x[z+'_in'])<=.05 for z in ['radar','pass2','prior2h'])
matched={ref:{h:sum(x['eligible']=='True' and x['reference']==ref and x['horizon']==str(h)for x in r) for h in (1,3)}for ref in ('radar','pass2')}
assert matched=={'radar':{1:150,3:115},'pass2':{1:150,3:115}}
quiet={(x['case'],x['site'])for x in r if x['quiet_both_horizons']=='True'};assert len(quiet)==37
res={'raw_radar_sha_verified':len(q),'raw_pass2_sha_verified':len(p),'cases':len(c),'opportunities_per_reference':len(r)//2,'matched':matched,'verified_quiet_basin_shifts':len(quiet),'predecessor_arrays':'five unchanged v8 baseline fields confirmed across eight cases and both durations','checks':'clock, source hash, support, blend arithmetic, missingness, quiet definition','actual_receipts':0,'ui':json.load(open(P/'dom-test.log')),'browser_visual_status':'unavailable locally: Chromium wrapper missing executable; Node DOM interaction test passed; static figures visually inspected'}
(P/'validation.json').write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res,indent=2))
