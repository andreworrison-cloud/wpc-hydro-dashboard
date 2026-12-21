"""Fixed regional motion + new hourly HRRR. Archive replay, not receipt or alert engine."""
from pathlib import Path
import json,csv,math,sys
from collections import Counter,defaultdict
from datetime import datetime,timedelta
import numpy as np
from scipy.ndimage import shift,minimum_filter
from scipy.signal import correlate
from osgeo import gdal
P=Path(__file__).resolve().parent;B=P.parent;O=P/'out';R=P/'raw';F=json.load(open(P/'frozen.json'))
ns={'__file__':str(B/'cal/build.py')};s=(B/'cal/build.py').read_text();exec(s[:s.index('out=[]; clockrows=[]')],ns)
dt,iso,usgs,outcome,weights,sha=map(ns.get,['dt','iso','usgs','outcome','weights','sha']);H=timedelta(hours=1);M=timedelta(minutes=15)
sys.path.insert(0,str(B/'inputs/v5/pair'));from compare import sample
def read(p):return json.load(open(p))
def write(name,r):
 if not r:return
 with open(O/name,'w')as f:
  w=csv.DictWriter(f,list(dict.fromkeys(k for x in r for k in x)),lineterminator='\n');w.writeheader();w.writerows(r)
def loadrad(c):
 k=c['id'];home=R/k;S=dt(c['start']);q={};gt=None
 for j in range(9,29):
  p=home/f'q{j:02}.npz'
  if not p.exists():continue
  with np.load(p)as z:
   m=json.loads(z['meta'].item());assert dt(m['valid'])==S+j*M and sha(B/m['raw_path'])==m['sha256'] and m['product']=='RadarOnly_QPE_15M'
   if gt is None:gt=z['transform']
   assert np.array_equal(gt,z['transform']);q[S+j*M]=(z['mm']/25.4,dt(m['modified']),m)
 return q,gt
def model(c,gt,shape):
 home=R/c['id']/'hrrr';init=dt(c['init']);t=dt(c['decision']);x,dx,_,y,_,dy=gt;X,Y=np.meshgrid(x+(np.arange(shape[1])+.5)*dx,y+(np.arange(shape[0])+.5)*dy)
 hourly={};phase={};land=None;clocks=[]
 for h in range(2,6):
  p=home/f'f{h:02}.idx';m=read(p.with_suffix('.idx.json'));assert sha(p)==m['sha256'];clocks.append(dt(m['modified']));v={}
  for f in sorted(home.glob(f'f{h:02}_*.grib2')):
   m=read(f.with_suffix('.grib2.json'));assert sha(f)==m['sha256'] and all(l in p.read_text().splitlines()for l in m['index_entries']);clocks.append(dt(m['modified']));ds=gdal.Open(str(f));b=ds.GetRasterBand(1);md=b.GetMetadata();k=md['GRIB_ELEMENT'];assert int(md['GRIB_REF_TIME'])==int(init.timestamp()) and int(md['GRIB_VALID_TIME'])==int((init+h*H).timestamp()) and md['GRIB_SHORT_NAME']=='0-SFC';a=sample(ds,b,X,Y)
   if k in ['APCP','APCP01']:
    pp=list(map(int,md['GRIB_PDS_TEMPLATE_ASSEMBLED_VALUES'].split()));assert h>2 and md['GRIB_UNIT']=='[kg/(m^2)]' and int(md['GRIB_FORECAST_SECONDS'])==(h-1)*3600 and pp[23]==1 and pp[25:27]==[1,1] and np.nanmin(a)>=0;hourly[h]=a/25.4
   elif k=='LAND':assert h==2;land=a==1
   else:
    assert k in ['CRAIN','CSNOW','CICEP','CFRZR'] and np.isin(a[np.isfinite(a)],[0,1]).all();v[k]=a
  assert set(v)=={'CRAIN','CSNOW','CICEP','CFRZR'};phase[h]=(v['CRAIN']==1,~np.isfinite(v['CRAIN'])|np.logical_or.reduce([v[z]!=0 for z in ['CSNOW','CICEP','CFRZR']]))
 assert set(hourly)=={3,4,5} and land is not None and max(clocks)<=t
 out=[]
 for h,a in hourly.items():
  r,b=phase[h];p,pb=phase[h-1];good=land&np.isfinite(a)&((a==0)|((r|p)&~b&~pb));out.append(np.where(good,a,np.nan))
 return np.stack(out),max(clocks)
def translate(old,new):
 # Search displacement in 30 minutes, +/-16 grid cells, with a fixed interior and common finite support over all translations.
 n=16
 base=np.isfinite(new)&minimum_filter(np.isfinite(old).astype(np.uint8),size=2*n+1,mode='constant').astype(bool)
 mask=base[n:-n,n:-n];b=new[n:-n,n:-n]
 if np.isfinite(old).all() and np.isfinite(new).all() and np.max(old)==0 and np.max(new)==0:return (0.,0.,1.,'dry_zero')
 if (old>0).sum()<25 or (new>0).sum()<25 or mask.sum()<25:return None
 # One constant target and all possible source windows. correlate produces 33x33.
 a=np.where(np.isfinite(old),old,0.);v=np.where(mask,b,0.);m=mask.astype(float);N=m.sum();mu=v.sum()/N;center=np.where(mask,b-mu,0.);vb=(center**2).sum()
 sums=correlate(a,m,mode='valid',method='fft');sq=correlate(a*a,m,mode='valid',method='fft');cov=correlate(a,center,mode='valid',method='fft');den=np.sqrt(np.maximum(0,sq-sums*sums/N)*vb);corr=np.divide(cov,den,out=np.full_like(cov,-np.inf),where=den>1e-10);iy,ix=np.unravel_index(np.argmax(corr),corr.shape);r=float(corr[iy,ix])
 if not np.isfinite(r) or r<.30:return None
 return ((n-iy)/2,(n-ix)/2,r,'translation')
def projections(q,t):
 last=max((v for v,(_,p,m) in q.items()if v<=p<=t),default=None)
 if last is None or t-last>2*M:return None
 hist=[last-i*M for i in range(4)]
 if not all(v in q and v<=q[v][1]<=t for v in hist):return None
 latest=(q[hist[0]][0]+q[hist[1]][0])/2;old=(q[hist[2]][0]+q[hist[3]][0])/2
 motion=translate(old,latest)
 if motion is None:return None
 dy,dx,r,method=motion
 # Center of latest 30-min history is last-15m, each future 15-min accumulation center is t+(i-0.5)*15m.
 future=[]
 for i in range(1,13):
  steps=(t+(i-.5)*M-(last-M))/M
  future.append(shift(latest,(dy*steps,dx*steps),order=1,mode='constant',cval=np.nan,prefilter=False))
 return last,latest,np.stack(future),motion,max(q[v][1]for v in hist)
D=ns['D'];geom={(r,s['id']):s['geometry']for r,d in D['regions'].items()for s in d['sites']}
geom.update({(f['properties']['region'],f['properties']['id']):f['geometry']for f in read(B/'work/out/new-geometry.json')['features']})
geom.update({('kerr',s):g for s,g in ns['Kg'].items()})
static={(x['region'],x['site']):x for x in ns['prof'].values() if x['scope']=='gauge basin'}
def flow(c):
 if c['source']!='new':return usgs(c)[0]
 p=R/c['id']/'flow.json';m=read(p.with_suffix('.json.json'));assert sha(p)==m['sha256'];d=read(p);assert not any(l['rel']=='next'for l in d['links'])
 s=defaultdict(lambda:defaultdict(list))
 for f in d['features']:
  v=f['properties'];assert v['parameter_code']=='00060' and v['monitoring_location_id'] in c['sites'];s[v['monitoring_location_id']][dt(v['time'])].append(v)
 return s
res=[];cases=[];qr=[];reportrows=[]
for c in F['targeted']:
 k=c['id'];t=dt(c['decision']);q,gt=loadrad(c);shape=next(iter(q.values()))[0].shape
 for tm,(z,p,m)in q.items():qr.append(dict(case=k,valid=iso(tm),archive_modified=iso(p),sha256=m['sha256'],raw_path=m['raw_path'],actual_receipt=None))
 mov=projections(q,t)
 try: mod,modclock=model(c,gt,shape);model_gap=None
 except Exception as e:mod=None;modclock=None;model_gap=repr(e)
 if mov is not None:last,rate,move,motion,clock=mov
 else:last=rate=move=motion=clock=None
 if motion:dy,dx,cor,method=motion
 else:dy=dx=cor=None;method='unavailable'
 cases.append(dict(case=k,region=c['region'],decision=c['decision'],init=c['init'],model_clock=iso(modclock),radar_last=iso(last),radar_archive=iso(clock),dx_15min=dx,dy_15min=dy,correlation=cor,method=method,model_gap=model_gap,quarter_count=len(q),actual_receipt=None))
 try:flows=flow(c)
 except Exception as e:flows={};print('gauge gap',k,repr(e))
 for h in [1,3]:
  obs=[q.get(t+i*M) for i in range(1,4*h+1)];obs=np.stack([a[0]for a in obs]).sum(axis=0)if all(x is not None for x in obs)else None
  fields={}
  if mod is not None:fields['hrrr']=mod[:h].sum(axis=0)
  if mov is not None:
   fields['stationary']=rate*4*h;fields['motion']=move[:4*h].sum(axis=0)
   if mod is not None:fields['blend']=.5*move[:4].sum(axis=0)+.5*mod[0]+mod[1:h].sum(axis=0)
  if obs is not None:fields['observed']=obs
  # Maps and scoring support: all 5 rain fields intersect (future verification only; never used to define the original forecasts).
  if set(fields)=={'hrrr','stationary','motion','blend','observed'}:
   mask=np.logical_and.reduce([np.isfinite(a)for a in fields.values()])
   np.savez_compressed(O/(k+f'-{h}h.npz'),transform=gt,common=mask,**fields)
  else:mask=np.zeros(shape,dtype=bool)
  for sid in c['sites']:
   w=weights(geom[c['region'],sid],gt,shape,80);a=static[c['region'],sid];area=float(a['area']);target=outcome(flows.get(sid,{}),t,h,area)
   r=dict(case=k,region=c['region'],role=c['role'],site=sid,name=a['name'],decision=c['decision'],horizon=h,area=area,imperv=a['imperv'],slope=a['slope'],soil=a['soil'] if c['source']!='new' else None,common_cov=float(w[mask].sum()*100),**(target or {}))
   # For exact prior cases recover matched soil on the exact case (not the last region row).
   if c['source']!='new':
    src=ns['prof'].get((k,sid),{});r['soil']=src.get('soil');r['soil_valid']=src.get('soil_valid');r['soil_created']=src.get('soil_created')
   if r['common_cov']>=99:
    for field,v in fields.items():r[field]=float(np.average(v[mask],weights=w[mask]))
    r['eligible']=True
   else:r['eligible']=False
   res.append(r)
 print(k,method,cor,'model',model_gap,'n',sum(x['eligible']for x in res if x['case']==k),flush=True)
 if c['source']=='new':
  p=R/k/'reports.json'
  if p.exists():
   assert sha(p)==read(p.with_suffix('.json.json'))['sha256']
   for f in read(p)['features']:
    v=f['properties'];u=dt(v['valid']);x,y=v['lon'],v['lat'];w,s,e,n=c['box']
    if w<=x<=e and s<=y<=n and dt(c['start'])<=u<dt(c['end'])+H and v['typetext'] in ('FLOOD','FLASH FLOOD','DEBRIS FLOW'):
     reportrows.append(dict(case=k,valid=iso(u),type=v['typetext'],lon=x,lat=y,city=v['city'],product=v['product_id'],remark=v['remark']))
write('targeted-basins.csv',res);write('targeted-clocks.csv',cases);write('targeted-quarter-clocks.csv',qr);write('independent-reports.csv',reportrows)
mr=[]
for h in [1,3]:
 for k in ['all']+[c['id']for c in F['targeted']]:
  z=[x for x in res if x['eligible']and x['horizon']==h and (k=='all' or x['case']==k)]
  if not z:continue
  counts=Counter(v['case']for v in z);w=np.array([1/counts[v['case']] for v in z]);w/=w.sum();obs=np.array([v['observed']for v in z])
  for name in ['stationary','motion','hrrr','blend']:
   a=np.array([v[name]for v in z]);mr.append(dict(case=k,horizon=h,method=name,n=len(z),cases=len(counts),mean_abs_error_in=float(w@abs(a-obs)),bias_in=float(w@(a-obs)),mean_obs_in=float(w@obs),mean_prediction_in=float(w@a)))
write('targeted-rain-metrics.csv',mr)
