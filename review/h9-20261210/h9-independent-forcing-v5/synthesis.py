"""Compare archived fixed forecast windows on common support; no prospective skill claim."""
from pathlib import Path
import csv,json,collections,statistics as st
P=Path(__file__).resolve().parent;O=P/'publish';ROOT=P.parent
def read(p):return list(csv.DictReader(p.open()))
D=json.load(open(ROOT/'phase5/publish/data.json'))
# use only full geometries with stream gauges in prior paired files, avoiding 819 nested fire basins and duplicated entries.
cases=['pit-20260904','la-20261201','atl-20261204','ms-20261204','ms-20261127']
S=[]
for p in [ROOT/'next/publish/basin-comparison.csv',ROOT/'phase4/publish/ms-basin-comparison.csv']:
 for r in read(p):
  if r['case'] not in cases or not r['site'].startswith('USGS-') or float(r['coverage'])<90:continue
  n=int(r['duration'])
  if r['reference']!=('pass2'if n==6 else 'radar'):continue
  if not all(r[k] for k in ['hrrr_in','rrfs_in','obs_in','ffg_in']):continue
  c=next(c for c in D['cases']if c['id']==r['case']);s=next((s for s in D['regions'][c['city']]['sites']if s['id']==r['site']),None)
  if s is None:continue
  for m in ['hrrr','rrfs']:
   S.append(dict(case=r['case'],site=r['site'],duration=n,end_hour=r['end_hour'],model=m,reference=r['reference'],qpf=float(r[m+'_in']),observed=float(r['obs_in']),guidance=float(r['ffg_in']),coverage=float(r['coverage']),area=s['area']))
for r in read(O/'kerr-forecast.csv'):
 n=int(r['duration'])
 if not r['hrrr_nominal']or not r['ffg_in']or float(r['nominal_cov'])<90:continue
 ob=r['pass2_on_common']if n==6 else r['radar_nominal']
 if ob=='':continue
 # 6h verify nom support coincides with full forecast support in this case (100% for both)
 if n==6 and float(r['nominal_cov'])!=float(r['common_cov']):continue
 S.append(dict(case='kerr-20250704',site=r['site'],duration=n,end_hour=r['end_hour'],model='hrrr',reference='pass2'if n==6 else'radar',qpf=float(r['hrrr_nominal']),observed=float(ob),guidance=float(r['ffg_in']),coverage=float(r['nominal_cov']),area=next(float(s['area_mi2'])for s in read(O/'kerr-response.csv')if s['site']==r['site'])))
keys=[(r['case'],r['site'],r['duration'],r['end_hour'],r['model'])for r in S];assert len(keys)==len(set(keys))
for r in S:r['error']=r['qpf']-r['observed'];r['nominal_surplus']=r['qpf']-r['guidance'];r['obs_minus_nominal_ffg']=r['observed']-r['guidance']
def write(name,rows):
 with (O/name).open('w')as f:w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
write('forecast-case-windows.csv',S)
g=collections.defaultdict(list)
for r in S:g[(r['case'],r['duration'],r['model'])].append(r)
summ=[]
for (case,n,m),v in sorted(g.items()):
 summ.append(dict(case=case,duration=n,model=m,basins=len(set(r['site']for r in v)),windows=len(v),mean_abs_error=round(st.mean(abs(r['error'])for r in v),4),signed_bias=round(st.mean(r['error']for r in v),4),obs_above_nominal=sum(r['obs_minus_nominal_ffg']>0 for r in v),model_above_nominal=sum(r['nominal_surplus']>0 for r in v),obs_above_model_below=sum(r['obs_minus_nominal_ffg']>0 and r['nominal_surplus']<=0 for r in v),model_above_obs_below=sum(r['obs_minus_nominal_ffg']<=0 and r['nominal_surplus']>0 for r in v)))
write('forecast-case-summary.csv',summ)
print(len(S),len(summ),[(k,len(v))for k,v in g.items()])
