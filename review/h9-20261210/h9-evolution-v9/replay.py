"""Fixed v9 evolution and disagreement experiment. No operational receipts."""
from pathlib import Path
from datetime import timedelta
import csv,json,hashlib,math
from collections import Counter,defaultdict
import numpy as np
from scipy.ndimage import shift,gaussian_filter
from osgeo import gdal,ogr,osr
P=Path(__file__).resolve().parent;B=P.parent;O=P/'out';R=P/'raw'
# load validated v8 functions, not its historical batch
v={'__file__':str(B/'nowcast/targeted.py')};s=(B/'nowcast/targeted.py').read_text();exec(s[:s.index('res=[];cases=[]')],v)
dt,iso,weights,sha,translate,model,outcome,read=map(v.get,['dt','iso','weights','sha','translate','model','outcome','read']);H=timedelta(hours=1);M=H/4
G=v['geom'];D=v['D'];stat=v['static'];f=read(P/'frozen.json');C=f['prior']+f['new_events']+read(P/'controls.json')['cases'];prior={c['id']for c in f['prior']};controls={c['id']for c in read(P/'controls.json')['cases']}
ns=v['ns'];s=(B/'inputs/v5/phase6/analyze.py').read_text();exec(s[s.index('def sr('):s.index('def tile(')])
METHODS=['stationary','motion','hrrr','blend','growth','adaptive']
def write(n,r):
 if not r:return
 with open(O/n,'w')as f:
  w=csv.DictWriter(f,list(dict.fromkeys(k for x in r for k in x)),lineterminator='\n');w.writeheader();w.writerows(r)
def readrad(c,home):
 q={};gt=None
 for j in range(8,29):
  p=home/f'q{j:02}.npz'
  if not p.exists():continue
  with np.load(p) as z:
   m=json.loads(z['meta'].item());assert dt(m['valid'])==dt(c['start'])+j*M and m['product']=='RadarOnly_QPE_15M'
   raw=B/m['raw_path'] if c['id'] in prior else R/c['id']/f'q{j:02}.gz'
   assert sha(raw)==m['sha256']
   if gt is None:gt=z['transform']
   assert np.array_equal(gt,z['transform']);q[dt(m['valid'])]=(z['mm']/25.4,dt(m['modified']),m)
 return q,gt
def sum4(q,ts):
 if not all(t in q for t in ts):return None
 return np.stack([q[t][0]for t in ts]).sum(axis=0)
def adv(x,dy,dx,steps):return shift(x,(dy*steps,dx*steps),order=1,mode='constant',cval=np.nan,prefilter=False)
def mean(q,ts):return sum4(q,ts)/len(ts)
def moving(q,t):
 last=max((u for u,(_,p,m) in q.items()if u<=p<=t),default=None)
 if last is None or t-last>2*M:return None,'stale/missing radar'
 hist=[last-i*M for i in range(8)]
 if not all(x in q and x<=q[x][1]<=t for x in hist[:4]):return None,'incomplete motion history'
 latest,old=mean(q,hist[:2]),mean(q,hist[2:4]);m=translate(old,latest)
 if m is None:return None,'translation unavailable'
 dy,dx,cor,method=m
 prev=translate(mean(q,hist[4:6]),old) if all(x in q and x<=q[x][1]<=t for x in hist[:6])else None
 residual=latest-adv(old,dy,dx,2);finite=np.isfinite(residual);s=gaussian_filter(finite.astype(float),3);n=gaussian_filter(np.where(finite,residual,0),3)
 res=np.divide(n,s,out=np.full_like(n,np.nan),where=s>=.9)
 base=adv(old,dy,dx,2);mismatch=np.clip(abs(res)/(.02+abs(latest)+abs(base)),0,1)
 if method=='dry_zero':res=np.where(np.isfinite(latest),0,np.nan);mismatch=res;quality=0.
 elif prev is None or max(abs(dx),abs(dy),abs(prev[0]),abs(prev[1]))>=8:quality=0.
 else:quality=max(0,1-math.hypot(dy-prev[0],dx-prev[1])/8)*np.clip((cor+prev[2])/2,0,1)
 future=[];grown=[];weight=[]
 for i in range(1,13):
  steps=(t+(i-.5)*M-(last-M))/M;rate=adv(latest,dy,dx,steps);r=adv(res,dy,dx,steps)
  g=np.clip(rate+2*(1-np.exp(-steps/4))*r,0,2*rate+.05)
  future.append(rate);grown.append(g);weight.append(.25+.5*quality*(1-adv(mismatch,dy,dx,steps)))
 return dict(last=last,latest=latest,forecast=np.stack(future),growth=np.stack(grown),weight=np.stack(weight[:4]).mean(axis=0),residual=res,motion=m,previous=prev,quality=quality,clock=max(q[x][1]for x in hist[:4])),None
def pass2(c,gt,shape):
 a=[];cl=[]
 for i in range(1,4):
  p=R/c['id']/f'p{i}.npz'
  if not p.exists():a.append(None);continue
  with np.load(p)as z:
   m=json.loads(z['meta'].item());assert sha(p.with_suffix('.gz'))==m['sha256'] and dt(m['valid'])==dt(c['decision'])+i*H and m['product']=='MultiSensor_QPE_01H_Pass2' and np.array_equal(gt,z['transform']) and z['mm'].shape==shape
   a.append(z['mm']/25.4);cl.append(dict(case=c['id'],product=m['product'],valid=m['valid'],modified=iso(dt(m['modified'])),retrieved=m['retrieved_utc'],sha256=m['sha256'],actual_receipt=None))
 return a,cl
def geometry(c,sid):return G[c['region'],sid]
oldrows={(x['case'],x['site'],int(x['horizon'])):x for x in csv.DictReader(open(B/'nowcast/out/targeted-basins.csv'))}
def profile(c,sid,home):
 a=next((s for s in D['regions'].get(c['region'],{}).get('sites',[])if s['id']==sid),None)
 if c['id']in prior:
  d=oldrows[c['id'],sid,1];return {k:d[k] for k in ['area','imperv','slope','soil','soil_valid','soil_created','name']}
 p=R/(c['id']+'-soil.tif');m=R/(c['id']+'-soil.json');soil=sv=sc=cov=None
 if p.exists()and m.exists():
  j=read(m);assert sha(p)==j['crop_sha256'] and dt(j['valid'])<=dt(c['start']) and dt(j['timeCreated'])<=dt(c['start'])
  w,z=projectmask(geometry(c,sid),gdal.Open(str(p)),10);ok=np.isfinite(z)&(z>=0)&(z<=1000);cov=w[ok].sum()*100;soil=float(np.average(z[ok]*.1,weights=w[ok]))if cov>=90 else None;sv=j['valid'];sc=j['timeCreated']
 return dict(area=a['area'],imperv=a['imperv']if a['impervCoverage']>=90 else None,slope=a['slope']if a['slopeCoverage']>=90 else None,soil=soil,soil_valid=sv,soil_created=sc,soil_coverage=cov,name=a['name'])
def flow(c,home):
 if c['id']in prior:
  v['R']=B/'nowcast/raw';return v['flow'](c)
 p=home/'flow.json'
 if not p.exists():return {}
 assert sha(p)==read(p.with_suffix('.json.json'))['sha256'];d=read(p);assert not any(l['rel']=='next'for l in d['links'])
 out=defaultdict(lambda:defaultdict(list))
 for f in d['features']:
  a=f['properties'];assert a['parameter_code']=='00060'and a['monitoring_location_id']in c['sites'];out[a['monitoring_location_id']][dt(a['time'])].append(a)
 return out
def basin(a,w,mask=None):
 if a is None:return None,0.
 ok=np.isfinite(a)&(w>0)
 if mask is not None:ok&=mask
 cov=float(w[ok].sum()*100)
 return (float(np.average(a[ok],weights=w[ok])) if cov>=99 else None),cov
rows=[];clocks=[];pc=[];rc=[];cases=[];report=[];points=[]
for c in C:
 k=c['id'];t=dt(c['decision']);home=(B/'nowcast/raw' if k in prior else R)/k;grp='development'if k in prior else 'new_control'if k in controls else 'new_event'
 q,gt=readrad(c,home)
 for u,(z,p,m)in q.items():rc.append(dict(case=k,valid=iso(u),modified=iso(p),retrieved=m.get('retrieved_utc'),sha256=m['sha256'],receipt=None))
 if gt is None:
  cases.append(dict(case=k,group=grp,status='no radar grids'));continue
 shape=next(iter(q.values()))[0].shape;v['R']=home.parent
 try:mods,modclock=model(c,gt,shape);mg=None
 except Exception as e:mods=None;modclock=None;mg=repr(e)
 mov,gap=moving(q,t)
 try:ps,pcl=pass2(c,gt,shape);pc.extend(pcl)
 except Exception as e:ps=[None]*3;print(k,'pass2 gap',repr(e),flush=True)
 fl=flow(c,home);profs={s:profile(c,s,home)for s in c['sites']}
 histall= sum4(q,[mov['last']-i*M for i in range(8)]) if mov and all(mov['last']-i*M in q and mov['last']-i*M<=q[mov['last']-i*M][1]<=t for i in range(8))else None
 cl=dict(case=k,group=grp,decision=c['decision'],model_init=c['init'],model_archive=iso(modclock),model_gap=mg,radar_last=iso(mov['last'])if mov else None,radar_archive=iso(mov['clock'])if mov else None,motion_gap=gap,actual_receipt=None,quarters=len(q))
 if mov:
  dy,dx,cor,method=mov['motion'];prev=mov['previous'];cl.update(dx=dx,dy=dy,correlation=cor,previous_dx=prev[1]if prev else None,previous_dy=prev[0]if prev else None,previous_correlation=prev[2]if prev else None,quality=mov['quality'],method=method)
 clocks.append(cl)
 for h in [1,3]:
  obs=sum4(q,[t+i*M for i in range(1,4*h+1)])
  p2=np.stack(ps[:h]).sum(axis=0) if all(a is not None for a in ps[:h])else None
  fields={}
  if mods is not None:fields['hrrr']=mods[:h].sum(axis=0)
  if mov:
   fields['stationary']=mov['latest']*4*h;fields['motion']=mov['forecast'][:4*h].sum(axis=0);fields['growth']=mov['growth'][:4*h].sum(axis=0)
   if mods is not None:
    rest=mods[1:h].sum(axis=0);m1=mov['forecast'][:4].sum(axis=0);g1=mov['growth'][:4].sum(axis=0);w=mov['weight']
    fields['blend']=.5*m1+.5*mods[0]+rest;fields['adaptive']=w*g1+(1-w)*mods[0]+rest
  complete=len(fields)==6
  cm=np.logical_and.reduce([np.isfinite(a)for a in fields.values()])if complete else np.zeros(shape,bool)
  for ref,arr in [('radar',obs),('pass2',p2)]:
   mask=cm&np.isfinite(arr)if arr is not None else np.zeros(shape,bool)
   for sid in c['sites']:
    w=weights(geometry(c,sid),gt,shape,80);r=dict(case=k,region=c['region'],group=grp,site=sid,decision=c['decision'],horizon=h,reference=ref,**profs[sid]);area=float(r['area'])
    r.update(outcome(fl.get(sid,{}),t,h,area)or {})
    r['common_cov']=float(w[mask].sum()*100);r['eligible']=complete and r['common_cov']>=99
    for name,a in [('radar',obs),('pass2',p2),('prior2h',histall),('hrrr_independent',fields.get('hrrr')),('motion_independent',fields.get('motion'))]:
     r[name+'_in'],r[name+'_coverage']=basin(a,w)
    r['quiet']=grp=='new_control' and all(r[x+'_in'] is not None and r[x+'_in']<=.05 for x in ['radar','pass2','prior2h'])
    if r['eligible']:
     r['observed']=basin(arr,w,mask)[0]
     for name,a in fields.items():r[name]=basin(a,w,mask)[0]
     r['signed_spread']=r['hrrr']-r['motion'];r['abs_spread']=abs(r['signed_spread']);r['spread_high']=r['abs_spread']>=.25 if h==1 else None
     r['lo']=min(r['hrrr'],r['motion']);r['hi']=max(r['hrrr'],r['motion']);r['within_range']=r['lo']<=r['observed']<=r['hi']
     if mov:r['adaptive_motion_weight']=basin(mov['weight'],w,mask)[0]
    else:r['gap']='incomplete candidate fields'if not complete else 'reference/common coverage'
    rows.append(r)
  if complete:
   data=dict(transform=gt,**fields)
   if obs is not None:data['observed']=obs
   if p2 is not None:data['pass2']=p2
   if mov:data.update(weight=mov['weight'],residual=mov['residual'],latest=mov['latest'],spread=fields['hrrr']-fields['motion'])
   np.savez_compressed(O/f'{k}-{h}h.npz',**data)
 # reports, point-gauge QA for new geography only
 if grp!='development':
  p=home/'reports.json'
  if p.exists():
   assert sha(p)==read(p.with_suffix('.json.json'))['sha256']
   for f1 in read(p)['features']:
    x=f1['properties'];u=dt(x['valid']);W,S,E,N=c['box']
    if W<=x['lon']<=E and S<=x['lat']<=N and dt(c['start'])<=u<=t+3*H and x['typetext'] in ['FLOOD','FLASH FLOOD','DEBRIS FLOW']:report.append(dict(case=k,valid=x['valid'],type=x['typetext'],lon=x['lon'],lat=x['lat'],phase='future'if u>t else 'earlier',product=x['product_id'],receipt=None))
  p=home/'precip.json'
  if p.exists():
   assert sha(p)==read(p.with_suffix('.json.json'))['sha256'];d=read(p);assert not any(l['rel']=='next'for l in d['links'])
   by=defaultdict(lambda:defaultdict(list));coords={}
   for f1 in d['features']:
    a=f1['properties'];sid=a['monitoring_location_id'];by[sid][dt(a['time'])].append(a);coords[sid]=f1['geometry']['coordinates']
   for sid,ser in by.items():
    ts=sorted(ser)
    if len(ts)<2:continue
    cad=Counter(int((y-x).total_seconds()/60)for x,y in zip(ts,ts[1:])).most_common(1)[0][0]
    if cad not in [5,15,60]:continue
    lon,lat=coords[sid];i=int((lon-gt[0])/gt[1]);j=int((lat-gt[3])/gt[5])
    for h in [1,3]:
     vals=[ser.get(t+timedelta(minutes=d),[])for d in range(cad,h*60+1,cad)];ok=all(len(x)==1 and x[0]['approval_status']=='Approved'and not x[0]['qualifier']and x[0]['unit_of_measure']=='in'and float(x[0]['value'])>=0 for x in vals)
     ob=sum4(q,[t+l*M for l in range(1,4*h+1)]);pp=np.stack(ps[:h]).sum(axis=0)if all(a is not None for a in ps[:h])else None
     val=lambda a:float(a[j,i])if a is not None and 0<=i<shape[1]and 0<=j<shape[0]and np.isfinite(a[j,i]) else None
     points.append(dict(case=k,site=sid,decision=c['decision'],horizon=h,cadence=cad,approved_complete=ok,gauge_in=sum(float(x[0]['value'])for x in vals)if ok else None,radar_in=val(ob),pass2_in=val(pp),receipt=None))
 print(k,grp,cl.get('method'),gap,mg,'n',sum(x['eligible'] for x in rows if x['case']==k and x['reference']=='radar'),flush=True)
write('opportunities.csv',rows);write('clocks.csv',clocks);write('radar-clocks.csv',rc);write('pass2-clocks.csv',pc);write('report-crosswalk.csv',report);write('point-rain.csv',points)
# quiet requires both durations and all independent references and recent history. Never select controls after hydrologic outcome.
quietkeys={(r['case'],r['site'])for r in rows if r['group']=='new_control'}
quietkeys={key for key in quietkeys if len([r for r in rows if (r['case'],r['site'])==key and r['quiet']])==4}
for r in rows:r['quiet_both_horizons']=(r['case'],r['site']) in quietkeys
write('opportunities.csv',rows)
# same rows / case-balanced weights for forecasts, stratified separately.
mets=[];spreads=[]
for ref in ['radar','pass2']:
 for h in [1,3]:
  for g in ['all','development','new_event','new_control','quiet_verified']+[c['id']for c in C]:
   z=[r for r in rows if r['reference']==ref and r['horizon']==h and r['eligible'] and (g=='all' or r['group']==g or r['case']==g or g=='quiet_verified'and r['quiet_both_horizons'])]
   if not z:continue
   n=Counter(r['case']for r in z);w=np.array([1/n[r['case']]for r in z]);w/=w.sum();o=np.array([r['observed']for r in z])
   for k in METHODS:
    a=np.array([r[k]for r in z]);mets.append(dict(reference=ref,horizon=h,group=g,method=k,n=len(z),cases=len(n),mae_in=float(w@abs(a-o)),bias_in=float(w@(a-o)),obs_in=float(w@o),wet_ge_half=int((o>=.5).sum()),dry_le_005=int((o<=.05).sum()),wet_misses=int(((o>=.5)&(a<.5)).sum()),dry_heavy_false=int(((o<=.05)&(a>=.5)).sum())))
   if h==1:
    for high in [False,True]:
     a=[r for r in z if r['spread_high']==high]
     if a:spreads.append(dict(reference=ref,group=g,high=high,n=len(a),cases=len({r['case']for r in a}),obs_ge_half=sum(r['observed']>=.5 for r in a),rain_le_005=sum(r['observed']<=.05 for r in a),outside_range=sum(not r['within_range']for r in a),mean_blend_abs=float(np.mean([abs(r['blend']-r['observed'])for r in a])),mean_adaptive_abs=float(np.mean([abs(r['adaptive']-r['observed'])for r in a]))))
write('metrics.csv',mets);write('disagreement.csv',spreads)
print('quiet basins',Counter(k for k,s in quietkeys),flush=True)
