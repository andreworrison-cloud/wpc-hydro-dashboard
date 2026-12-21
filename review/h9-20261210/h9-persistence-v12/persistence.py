"""Fixed persistence diagnostic and anchored motion candidate; no fitting or operational receipt claims."""
from pathlib import Path
import csv,json,hashlib,math,datetime
from collections import Counter
import numpy as np
from scipy.ndimage import maximum_filter,minimum_filter,shift
P=Path(__file__).resolve().parent;B=P.parent;O=P/'out'
# Import definitions only, retain v11 code and source paths unchanged.
s={'__file__':str(B/'transfer11/replay.py')};st=(B/'transfer11/replay.py').read_text();exec(st[:st.index('rows=[];clocks=[];ffgs=[]')],s)
dt,iso,sha,read,weights,moving,basin=map(s.get,['dt','iso','sha','read','weights','moving','basin']);H,M=s['H'],s['M'];modes=['stationary','motion','hrrr','blend','anchored','anchored_blend']
def write(n,r):
 if not r:return
 with open(O/n,'w')as f:
  w=csv.DictWriter(f,list(dict.fromkeys(k for v in r for k in v)),lineterminator='\n');w.writeheader();w.writerows(r)
def rad(home,c):
 q={};gt=None;t=dt(c['decision']);
 for p in sorted(home.glob('q*.npz')):
  with np.load(p)as z:
   m=json.loads(z['meta'].item());assert sha(p.with_suffix('.gz'))==m['sha256'] and m['product']=='RadarOnly_QPE_15M';tm=dt(m['valid']);assert tm==dt(c['start'])+int(p.stem[1:])*M
   if gt is None:gt=z['transform']
   assert np.array_equal(gt,z['transform']);q[tm]=(z['mm']/25.4,dt(m['modified']),m)
 return q,gt
def longest(wet):
 run=np.zeros(wet.shape[1:],dtype=np.uint8);best=run.copy()
 for x in wet:run=np.where(x,run+1,0);best=np.maximum(best,run)
 return best,run
# Historical 5km disk neighborhood recurrence (not inferred cell tracking). For every quarter all footprint samples must be valid.
def disk(gt,shape):
 sx=111.195*gt[1]*math.cos(math.radians(gt[3]+shape[0]*gt[5]/2));sy=111.195*abs(gt[5]);a,b=np.mgrid[-math.ceil(5/sy):math.ceil(5/sy)+1,-math.ceil(5/sx):math.ceil(5/sx)+1];return (a*sy)**2+(b*sx)**2<=25

def features(hist,gt,mov):
 # Hist is chronological (oldest to latest); full 8-quarter finite support.
 valid=np.isfinite(hist).all(0);wet=hist>=.10;count=wet.sum(0);long,last=longest(wet)
 z=dict(count=count,longest=long,latest_run=last,burst15=np.max(hist,axis=0),burst30=np.max(hist[:-1]+hist[1:],axis=0),burst60=np.max(np.stack([hist[i:i+4].sum(0)for i in range(5)]),axis=0),prior2h=hist.sum(0),change60=hist[4:].sum(0)-hist[:4].sum(0),anchor_weight=np.where(wet[-1]&wet[-2],.5*count/8,0.))
 if mov is not None:
  dy,dx=mov['motion'][:2];z['motion_residual']=hist[-2:].mean(0)-shift(hist[-4:-2].mean(0),(2*dy,2*dx),order=1,mode='constant',cval=np.nan,prefilter=False)
 fp=disk(gt,hist.shape[1:]);near=np.stack([maximum_filter(x,footprint=fp,mode='constant',cval=False)for x in wet]);nvalid=np.stack([minimum_filter(np.isfinite(x),footprint=fp,mode='constant',cval=False)for x in hist]).all(0);z['near_count']=np.where(nvalid,near.sum(0),np.nan)
 return {k:np.where(valid,x,np.nan)for k,x in z.items()}

rows=[];clocks=[];cf=[];source_rows=[]
for lab,base in [('v11 development',B/'transfer11'),('SW transfer',P)]:
 C=read(base/'frozen.json')['cases'];G=read(base/'geometry.json')['features'];old={(r['case'],r['site'],r['horizon']):r for r in csv.DictReader(open(base/'out/basins.csv'))}
 for c in C:
  k=c['id'];t=dt(c['decision']);q,gt=rad(base/'raw'/k,c);m,gap=moving(q,t)if q else(None,'no radar');geo=[f for f in G if f['properties']['region']==c['region']];last=max((x for x in q if x<=q[x][1]<=t),default=None);hist_times=[last-i*M for i in range(7,-1,-1)]if last is not None else[];hist_ok=last is not None and t-last<=2*M and all(x in q and x<=q[x][1]<=t for x in hist_times);hist=np.stack([q[x][0]for x in hist_times])if hist_ok else None;d=features(hist,gt,m)if hist_ok else {};clocks.append(dict(case=k,group=lab,decision=c['decision'],last_radar=iso(last)if last else None,last_archive=iso(max(q[x][1]for x in hist_times))if hist_ok else None,hist_quarters=8 if hist_ok else 0,motion_gap=gap,actual_receipt=None))
  for tm in hist_times:
   if tm in q:
    v,clock,meta=q[tm];source_rows.append(dict(case=k,valid=iso(tm),modified=iso(clock),retrieved=meta.get('retrieved_utc'),sha256=meta['sha256'],qualified=tm<=clock<=t,receipt=None))
  if hist_ok:
   np.savez_compressed(O/f'{k}-persistence.npz',transform=gt,**d)
  for h in [1,3]:
   path=base/'out'/f'{k}-{h}h.npz';fields={};obs=None
   if path.exists():
    with np.load(path)as z:
     assert np.array_equal(gt,z['transform']);fields={n:z[n]for n in modes[:4]if n in z};obs=z['pass2']if 'pass2'in z else None;shape=z['transform']
   if hist_ok and m and len(fields)==4:
    a=d['anchor_weight'];ast=sum((a*m['latest']+(1-a)*v for v in m['forecast'][:4*h]));afirst=sum((a*m['latest']+(1-a)*v for v in m['forecast'][:4]));fields['anchored']=ast;fields['anchored_blend']=fields['blend']+.5*(afirst-m['forecast'][:4].sum(0));assert np.nanmin(ast)>=0
   if len(fields)==6 and obs is not None:mask=np.isfinite(obs)&np.logical_and.reduce([np.isfinite(fields[n])for n in modes]);np.savez_compressed(O/f'{k}-{h}h-anchored.npz',transform=gt,common=mask,pass2=obs,**fields)
   else:mask=None
   nmatch=0
   for f in geo:
    sid=f['properties']['id'];r0=old[k,sid,str(h)];r={key:r0.get(key)for key in ['name','area','imperv','imperv_cov','slope','slope_cov','pw','cape','ascent','mfc','transport','abi_frac','glm_earlier','glm_latest','env_screen','abi_screen','glm_screen','q0','rise','peak_utc','gauge_first','gauge_last','quiet']};r.update(case=k,group=lab,region=c['region'],role=c['role'],mode=c['mode'],horizon=h,site=sid,decision=c['decision'],actual_receipt=None)
    if gt is not None and q:
     w=weights(f['geometry'],gt,next(iter(q.values()))[0].shape,80)
     for n,v in d.items():r[n],r[n+'_cov']=basin(v,w)
     r['common_cov']=float(w[mask].sum()*100)if mask is not None else 0.;r['eligible']=r['common_cov']>=99
     for n,v in {**fields,'pass2':obs}.items():
      r[n+'_independent'],r[n+'_coverage']=basin(v,w)
      if r['eligible']:r[n]=basin(v,w,mask)[0]
     if r['eligible']:nmatch+=1;r['blend_underforecast']=r['pass2']-r['blend']>=.25;r['anchored_underforecast']=r['pass2']-r['anchored_blend']>=.25
    else:r.update(common_cov=0.,eligible=False)
    rows.append(r)
   cf.append(dict(case=k,group=lab,horizon=h,basin_opportunities=len(geo),matched=nmatch,map_available=mask is not None))
  print(k,lab,'hist',hist_ok,'basins',len(geo),'motion',m['motion']if m else gap,flush=True)
write('persistence-basins.csv',rows);write('persistence-clocks.csv',clocks);write('persistence-radar-clocks.csv',source_rows);write('opportunities.csv',cf)
metrics=[];strata=[]
for h in [1,3]:
 for group in ['v11 development','SW transfer','all']:
  for role in ['documented event','calendar comparison; not presumed dry','all']:
   rr=[r for r in rows if r['horizon']==h and r['eligible']and(group=='all'or r['group']==group)and(role=='all'or r['role']==role)]
   if not rr:continue
   def score(rr,case=None):
    if not rr:return
    n=Counter(r['case']for r in rr);w=np.array([1/n[r['case']]for r in rr]);w/=w.sum();o=np.array([r['pass2']for r in rr]);
    for m in modes:
     a=np.array([r[m]for r in rr]);metrics.append(dict(horizon=h,group=group,role=role,case=case or 'all',n=len(rr),cases=len(n),method=m,mae=float(w@abs(a-o)),bias=float(w@(a-o)),wet_n=int((o>=.5).sum()),wet_miss=int(((o>=.5)&(a<.5)).sum()),dry_n=int((o<=.05).sum()),dry_heavy=int(((o<=.05)&(a>=.5)).sum())))
   score(rr)
   if group!='all'and role!='all':
    for k in sorted({r['case']for r in rr}):score([r for r in rr if r['case']==k],k)
   # Continuous evidence summarized against residual, no fitted decision threshold. Predeclared 0.25-in blend stratification to compare like rainfall forcing.
   for high in [False,True]:
    for flag in [False,True]:
     rs=[r for r in rr if (r['blend']>=.25)==high and r['blend_underforecast']==flag]
     if not rs:continue
     record=dict(horizon=h,group=group,role=role,blend_ge025=high,underforecast_ge025=flag,rows=len(rs),cases=len({r['case']for r in rs}))
     for key in ['count','longest','latest_run','near_count','burst15','burst30','burst60','prior2h','change60','motion_residual','anchor_weight']:
      sub=[r for r in rs if r.get(key)is not None];n=Counter(r['case']for r in sub);record[key]=sum(r[key]/n[r['case']]for r in sub)/len(n)if n else None;record[key+'_n']=len(sub)
     strata.append(record)
write('metrics.csv',metrics);write('persistence-strata.csv',strata)
