"""Evaluate fixed 2025 models on independent 2026 storm windows; no fitting to test outcomes."""
from pathlib import Path
import sys,json,csv,math,statistics
from datetime import datetime,timedelta
from collections import defaultdict,Counter
from email.utils import parsedate_to_datetime
import numpy as np
from osgeo import gdal,ogr
from scipy.stats import spearmanr
P=Path(__file__).resolve().parent;ROOT=P.parent;R=P/'raw';H=timedelta(hours=1);Q=H/4
sys.path.insert(0,str(ROOT/'h9-interactions'));from extract import subset,coverage_average,projected_weights,weights
from fit import fit,group,features,SLICES
from build import utc,iso,avg,write,digest
D={'regions':json.loads((P/'regions.json').read_text())}
S=json.loads((ROOT/'h9-interactions/small-data.json').read_text())
C=json.loads((P/'cases.json').read_text())
def read(p):return json.loads(p.read_text())
def rows(p):return list(csv.DictReader(p.open()))
def model_inputs():
 tr=rows(ROOT/'h9-interactions/decision-rows.csv')
 assert all(r['start'].startswith('2025-') for r in tr)
 assert not {r['site'] for r in tr}&{s['id'] for s in read(P/'selected.json')}
 train=group(tr,'large');b=fit(train)
 (P/'frozen-model.json').write_text(json.dumps(dict(sha256=digest(ROOT/'h9-interactions/decision-rows.csv'),rows=len(tr),shifts=sorted({k[0]for k in train}),coefficients={k:v.tolist()for k,v in b.items()}),indent=2)+'\n')
 return {(c,'all'):b for c in D['regions']}
def radar(c):
 start=utc(c['start']);arrays={};clocks={};gt=None;shape=None
 for j in range(-11,25):
  p=R/(c['id']+f'-q{j:+03d}.npz')
  if not p.exists():continue
  with np.load(p)as x:
   a=x['mm'];m=json.loads(x['meta'].item());g=x['transform']
  assert utc(m['valid'])==start+j*Q and m['product']=='RadarOnly_QPE_15M'
  if gt is None:gt=g;shape=a.shape
  else:assert np.array_equal(g,gt) and a.shape==shape
  if m['modified']:
   clock=parsedate_to_datetime(m['modified']);assert clock>=start+j*Q
   clocks[j]=clock
  arrays[j]=a
 return arrays,clocks,gt,shape
def pass2(c,tag,gt):
 p=R/(c['id']+'-'+tag+'.npz')
 if not p.exists():return None,None
 with np.load(p)as x:
  m=json.loads(x['meta'].item());assert m['product']=='MultiSensor_QPE_06H_Pass2' and np.array_equal(gt,x['transform'])
  assert utc(m['valid'])==utc(c['start'])+(6*H if tag=='pass2' else timedelta(0))
  a=x['mm']
 return a,parsedate_to_datetime(m['modified'])if m['modified']else None
def observed(series,bad,t,area,minutes):
 end=t+timedelta(minutes=minutes)
 if any(t-timedelta(minutes=15)<=z<=end for z in bad):return None
 pre=[(x,v)for x,v in series if t-timedelta(minutes=15)<=x<=t];post=[(x,v)for x,v in series if t<x<=end]
 if not pre or not post or post[-1][0]<end-timedelta(minutes=15)or any((b[0]-a[0]).total_seconds()>1800 for a,b in zip([pre[-1]]+post,post)):return None
 return max(0.,(max(v for x,v in post)-pre[-1][1])/area)
def site_inputs(city):
 ss=[s for s in read(P/'static.json') if s['city']==city]
 return ss,{s['site']:s['series'] for s in ss}
def flow(c,series,provisional=False):
 p=R/(c['id']+'-flow.json');d=read(p);assert not any(x.get('rel')=='next'for x in d.get('links',[]))
 good=defaultdict(list);bad=defaultdict(list)
 for f in d['features']:
  x=f['properties'];sid=x['monitoring_location_id']
  if sid not in series or series[sid]!=x['time_series_id']:continue
  assert x['parameter_code']=='00060'and x['unit_of_measure']=='ft^3/s'
  t=utc(x['time']);v=x['value']
  if x['approval_status'] not in (('Approved','Provisional') if provisional else ('Approved',)) or set(x['qualifier']or [])-{'REVISED'}or v is None or not math.isfinite(float(v))or float(v)<0:bad[sid].append(t)
  else:good[sid].append((t,float(v)))
 for sid,q in good.items():
  q.sort();assert len(q)==len({x for x,v in q})
 return good,bad
def impacts(c,sites):
 start=utc(c['start']);end=start+6*H;geom={s['id']:ogr.CreateGeometryFromJson(json.dumps(s['geometry']))for s in sites}
 p=R/(c['id']+'-lsr.json');report=[];warn=[]
 w,s,e,n=D['regions'][c['city']]['box']
 for f in read(p)['features']:
  v=f['properties'];t=utc(v['valid'])
  if v['typetext'] not in ('FLASH FLOOD','FLOOD')or not (start-3*H<=t<=end+3*H):continue
  x,y=f['geometry']['coordinates'][:2]
  if not(w<=x<=e and s<=y<=n):continue
  g=ogr.CreateGeometryFromJson(json.dumps(f['geometry']));hits=[sid for sid,a in geom.items()if a.Intersects(g)]
  report.append(dict(shift=c['id'],valid=iso(t),phase='evaluation'if start<=t<end else'context',type=v['typetext'],lat=y,lon=x,city=v['city'],product=v.get('product_id'),source=v.get('source'),remark=v.get('remark'),direct_sites='|'.join(hits)))
 p=R/(c['id']+'-warnings.zip')
 if p.exists():
  d=ogr.Open('/vsizip/'+str(p.resolve()));l=d.GetLayer(0)
  for f in l:
   v=f.items()
   if (v['PHENOM'],v['SIG'],v['STATUS'],v['GTYPE'])!=('FF','W','NEW','P'):continue
   def dt(k):return datetime.strptime(v[k],'%Y%m%d%H%M').replace(tzinfo=start.tzinfo)
   issued,exp=dt('INIT_ISS'),dt('INIT_EXP')
   if issued>=end+3*H or exp<=start-3*H:continue
   g=f.GetGeometryRef()
   if not g or not g.IsValid():continue
   hits=[sid for sid,a in geom.items()if g.Intersects(a)]
   region=ogr.CreateGeometryFromWkt(f'POLYGON (({w} {s},{w} {n},{e} {n},{e} {s},{w} {s}))')
   if g.Intersects(region):warn.append(dict(shift=c['id'],issued=iso(issued),initial_expiry=iso(exp),etn=v['ETN'],product=v['PROD_ID'],during_eval=int(issued<end and exp>start),sites='|'.join(hits)))
 return report,warn
def evaluate_case(c,models,provisional=False):
 start=utc(c['start']);sites,series=site_inputs(c['city']);g,bad=flow(c,series,provisional)
 if not sites:
  reports,warnings=impacts(c,sites);return [],[],[],[],reports,warnings
 a,clock,gt,shape=radar(c)
 if gt is None:raise ValueError('no radar tiles')
 prior,pc=pass2(c,'prior',gt);late,lc=pass2(c,'pass2',gt)
 soilmeta=read(R/(c['id']+'-soil.json'));ds=gdal.Open(str(R/(c['id']+'-top.tif')));assert ds.GetMetadata()['parent_sha256']==soilmeta['sha256'] and utc(soilmeta['timeCreated'])<=start and utc(soilmeta['valid'])==start-2*H
 useful={};details=[]
 # independent rainfall support at every observed decision time, full warm-up.
 for s in sites:
  sid=s['id'];w=weights(s['geometry'],gt,shape,80);z,box=subset(ds,s['geometry']);raw=ds.GetRasterBand(1).ReadAsArray(*box);sat,sc=coverage_average(np.where((raw>=0)&(raw<=1000),raw/10,np.nan),projected_weights(s['geometry'],z,40))
  pr=avg(prior,w)[0]if prior is not None else None;ps=avg(late,w)[0]if late is not None else None
  vals={n:{}for n in (1,2,4,12)}
  for n in vals:
   for j in range(0,25):
    if all(i in a for i in range(j-n+1,j+1)):vals[n][j]=avg(np.sum([a[i]for i in range(j-n+1,j+1)],axis=0),w)[0]
  # record later complete radar, maxima and approval without labeling impact.
  peak={f'max{n*15}':max((v for j,v in vals[n].items()if j>0 and v is not None),default=None)for n in vals}
  rises={f'peak_rise{m}':max((v for k in range(5,361,5)if (v:=observed(g[sid],bad[sid],start+timedelta(minutes=k),s['area'],m))is not None),default=None)for m in (30,60)}
  details.append(dict(shift=c['id'],city=c['city'],site=sid,cohort=s['cohort'],name=s['name'],area=s['area'],soil=sat,soil_cov=sc*100,imperv=s['imperv'],slope=s['slope'],prior=pr,pass2=ps,radar_cells=1/np.sum(w*w),approved=len(g[sid]),excluded=len(bad[sid]),**peak,**rises))
  useful[sid]=(sat,pr,vals)
 out=[];coverage=[];scores=[]
 for minute in range(5,361,5):
  t=start+timedelta(minutes=minute)
  j=max((i for i,v in clock.items()if start+i*Q<=t and v<=t),default=-999)
  rain_ok=j>=0 and t-(start+j*Q)<=timedelta(minutes=30)and all(i in clock and clock[i]<=t for i in range(j-11,j+1))
  for cohort in ('large','small'):
   ss=[x for x in sites if x['cohort']==cohort]
   if not ss:continue
   for horizon in (30,60):
    rr=[];gaps=Counter()
    for s in ss:
     sid=s['id'];sat,pr,vals=useful[sid]
     x={f'rain{15*n}':vals[n].get(j) for n in vals}
     if not rain_ok or any(v is None for v in x.values()):gaps['rain']+=1;continue
     if pc is None or pc>t or pr is None:gaps['prior']+=1;continue
     if any(v is None for v in (sat,s['imperv'],s['slope'])):gaps['ground']+=1;continue
     y=observed(g[sid],bad[sid],t,s['area'],horizon)
     if y is None:gaps['flow']+=1;continue
     rr.append(dict(shift=c['id'],city=c['city'],minute=minute,horizon=horizon,cohort=cohort,site=sid,area=s['area'],**x,prior=pr,soil=sat,imperv=s['imperv'],slope=s['slope'],observed=y))
    out+=rr;ys=np.array([r['observed']for r in rr]);rankable=len(rr)>=3 and max(ys)>0 and len(set(ys))>1
    status='response varies'if rankable else'not rankable'
    if rankable:
     X=features(rr);X-=X.mean(axis=0);x={k:np.array([r[k]for r in rr])for k in ('rain15','rain30','rain60','rain180')}
     for scope in ('all',):
      for model,b in models[c['city'],scope].items():x[scope+'_'+model]=X[:,:len(b)]@b
     if any(np.max(v)-np.min(v)<=1e-12 for v in x.values()):status='constant candidate'
     else:
      status='common'
      unique=(ys==ys.max()).sum()==1 and all((v==v.max()).sum()==1 for v in x.values())
      for k,v in x.items():scores.append(dict(shift=c['id'],city=c['city'],cohort=cohort,horizon=horizon,minute=minute,model=k,n=len(rr),rho=round(float(spearmanr(v,ys).statistic),6),top=int(np.argmax(v)==np.argmax(ys)) if unique else None))
    coverage.append(dict(shift=c['id'],cohort=cohort,horizon=horizon,minute=minute,total=len(ss),n=len(rr),rain_missing=gaps['rain'],prior_missing=gaps['prior'],ground_missing=gaps['ground'],flow_missing=gaps['flow'],status=status))
 reports,warnings=impacts(c,sites)
 return out,coverage,scores,details,reports,warnings
def main(provisional=False):
 models=model_inputs();allrows=[];cover=[];metrics=[];details=[];reports=[];warn=[]
 for c in C:
  a,b,d,e,f,g=evaluate_case(c,models,provisional);allrows+=a;cover+=b;metrics+=d;details+=e;reports+=f;warn+=g
  print(c['id'],len(a),len([x for x in b if x['status']=='common']),len(f),len(g),flush=True)
 for name,x in [('decision-rows.csv',allrows),('coverage.csv',cover),('slot-ranks.csv',metrics),('basins.csv',details),('reports.csv',reports),('warnings.csv',warn)]:write(P/(('provisional-' if provisional else '')+name),x) if x else (P/(('provisional-'if provisional else '')+name)).write_text('')
 summary=[]
 for cohort in ('large','small'):
  for h in (30,60):
   q=[r for r in metrics if r['cohort']==cohort and r['horizon']==h]
   for shift in ['ALL','DOCUMENTED','CALENDAR']+[c['id']for c in C]:
    documented={c['id']for c in C if c['kind']!='calendar comparison'}
    a=[r for r in q if shift=='ALL' or (shift=='DOCUMENTED'and r['shift']in documented) or (shift=='CALENDAR'and r['shift']not in documented) or r['shift']==shift]
    for model in sorted({r['model']for r in a}):
     z=[r for r in a if r['model']==model];by=defaultdict(list)
     for r in z:by[r['shift']].append(r['rho'])
     top=[r['top']for r in z if r['top'] is not None]
     summary.append(dict(cohort=cohort,horizon=h,shift=shift,model=model,shifts=len(by),slots=len(z),rho=round(statistics.median(statistics.median(v)for v in by.values()),4),top_match=sum(top),top_common=len(top)))
 write(P/(('provisional-'if provisional else '')+'summary.csv'),summary) if summary else (P/(('provisional-'if provisional else '')+'summary.csv')).write_text('')
if __name__=='__main__':main();main(True)
