"""Frozen v10 comparison; no operational receipts. Existing v9 baseline never refit."""
from pathlib import Path
import csv,json,math,sys,hashlib
from collections import Counter
import numpy as np
from scipy.ndimage import map_coordinates,gaussian_filter,distance_transform_edt,shift
from pyproj import Transformer
from osgeo import gdal
P=Path(__file__).resolve().parent;B=P.parent;O=P/'out';E=B/'evolution'
v={'__file__':str(E/'replay.py')};s=(E/'replay.py').read_text();exec(s[:s.index('rows=[];clocks=[]')],v)
dt,iso,sha,read,weights,translate,moving,readrad,basin=map(v.get,['dt','iso','sha','read','weights','translate','moving','readrad','basin'])
H,M=v['H'],v['M'];sample=v['v']['sample'];C=read(P/'frozen.json')['cases'];original={c['id']:c for c in v['C']};prior=v['prior']
def write(n,rows):
 if not rows:return
 with (O/n).open('w')as f:
  w=csv.DictWriter(f,list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n');w.writeheader();w.writerows(rows)
def local(q,m,t):
 last=m['last'];old=(q[last-2*M][0]+q[last-3*M][0])/2;latest=m['latest'];ny,nx=latest.shape;Y,X=np.indices(latest.shape,dtype=float)
 sy=np.zeros_like(Y);sx=sy.copy();sw=sy.copy();patch=[]
 def starts(n):
  if n<64:return []
  return sorted(set(range(0,n-63,24))|{n-64})
 for y in starts(ny):
  for x in starts(nx):
   a=translate(old[y:y+64,x:x+64],latest[y:y+64,x:x+64]);ok=a is not None and max(abs(a[0]),abs(a[1]))<8
   patch.append(dict(y=y+31.5,x=x+31.5,accepted=ok,dy=a[0]if a else None,dx=a[1]if a else None,corr=a[2]if a else None,method=a[3]if a else None))
   if not ok:continue
   d=(Y-y-31.5)**2+(X-x-31.5)**2;w=np.where(d<=36**2,np.exp(-d/(2*18**2)),0);sy+=w*a[0];sx+=w*a[1];sw+=w
 dy=np.divide(sy,sw,out=np.full_like(sy,m['motion'][0]),where=sw>0);dx=np.divide(sx,sw,out=np.full_like(sx,m['motion'][1]),where=sw>0)
 def sm(a,y,x):return map_coordinates(a,[y,x],order=1,mode='constant',cval=np.nan,prefilter=False)
 fut=[]
 for i in range(1,13):
  steps=(t+(i-.5)*M-(last-M))/M;y=Y.copy();x=X.copy()
  for _ in range(math.ceil(steps*2)):
   d=steps/math.ceil(steps*2);vy=sm(dy,y,x);vx=sm(dx,y,x);y-=d*vy;x-=d*vx
  fut.append(sm(latest,y,x))
 return np.stack(fut),sw>0,dx,dy,patch
def flag(p):
 a=p.read_bytes();i=16
 while i<len(a)-4:
  n=int.from_bytes(a[i:i+4],'big');s=a[i+4]
  if s==3:assert int.from_bytes(a[i+12:i+14],'big')==30;return a[i+46]&8
  assert n>0;i+=n
 raise ValueError('no grid section')
def env(c,X,Y):
 home=P/'raw'/c['id']/'env';t=dt(c['decision']);init=dt(c['init']);idx=home/'f02.idx';j=read(idx.with_suffix('.idx.json'));assert sha(idx)==j['sha256'] and init<=dt(j['modified'])<=t
 fields={'pw':('PWAT','0-EATM','[kg/(m^2)]'),'cape':('CAPE','18000-0-SPDL','[J/kg]'),'u850':('UGRD','85000-ISBL','[m/s]'),'v850':('VGRD','85000-ISBL','[m/s]'),'q850':('SPFH','85000-ISBL','[kg/kg]'),'om700':('VVEL','70000-ISBL','[Pa/s]'),'ps':('PRES','0-SFC','[Pa]')}
 a={};clock=[dt(j['modified'])];projection=None
 for k,(el,level,unit) in fields.items():
  p=home/(k+'.grib2');j=read(p.with_suffix('.grib2.json'));assert sha(p)==j['sha256'] and j['index_entry'] in idx.read_text().splitlines() and init<=dt(j['modified'])<=t and j['status']==206
  clock.append(dt(j['modified']));d=gdal.Open(str(p));b=d.GetRasterBand(1);m=b.GetMetadata();assert d.RasterCount==1 and (m['GRIB_ELEMENT'],m['GRIB_SHORT_NAME'],m['GRIB_UNIT'])==(el,level,unit) and int(m['GRIB_REF_TIME'])==int(init.timestamp()) and int(m['GRIB_VALID_TIME'])==int(t.timestamp())
  if projection is None:projection=d.GetProjection()
  assert projection==d.GetProjection()
  if k in ('u850','v850'):assert flag(p)==8
  a[k]=sample(d,b,X,Y)
 # Rotate grid-relative winds by native projected unit vectors into east/north on geographic comparison grid.
 tr=Transformer.from_crs('EPSG:4326',projection,always_xy=True);rev=Transformer.from_crs(projection,'EPSG:4326',always_xy=True);xx,yy=tr.transform(X,Y);lonx,latx=rev.transform(xx+100,yy);lony,laty=rev.transform(xx,yy+100)
 co=np.cos(np.deg2rad(Y));ex=(lonx-X)*co;nx=latx-Y;ey=(lony-X)*co;ny=laty-Y;lx=np.hypot(ex,nx);ly=np.hypot(ey,ny)
 u=a['u850']*ex/lx+a['v850']*ey/ly;vv=a['u850']*nx/lx+a['v850']*ny/ly
 q=np.where(a['ps']>=85000,a['q850'],np.nan);omega=np.where(a['ps']>=70000,a['om700'],np.nan)
 # Spherical horizontal divergence of q*wind, with latitude metric and cosine-flux term.
 r=6371000.;dlon=np.deg2rad(X[0,1]-X[0,0]);dlat=np.deg2rad(Y[1,0]-Y[0,0]);div=-(np.gradient(q*u,dlon,axis=1)+np.gradient(q*vv*co,dlat,axis=0))/(r*co)
 sx=abs(r*dlon*np.cos(np.deg2rad(Y.mean())));sy=abs(r*dlat);sig=(10000/sy,10000/sx);ok=np.isfinite(div);den=gaussian_filter(ok.astype(float),sig,mode='constant');num=gaussian_filter(np.where(ok,div,0),sig,mode='constant');smooth=np.divide(num,den,out=np.full_like(div,np.nan),where=(den>=.9)&ok)
 return dict(pw=a['pw'],cape=a['cape'],ascent=-omega,mfc=smooth*1e6,transport=q*np.hypot(u,vv)*1000),iso(max(clock))
def satellite(c,X,Y,m):
 home=P/'raw'/c['id']/'abi';j=read(home/'selection.json');t=dt(c['decision'])
 if j['status']!='complete':raise ValueError(j['reason'])
 out={}
 for tag in ['latest','older']:
  e=j[tag];p=home/(tag+'.nc');meta=read(p.with_suffix('.nc.json'));assert sha(p)==meta['sha256'] and dt(e['modified'])==dt(meta['modified']) and dt(e['end'])<=dt(e['created'])<=t and dt(e['end'])<=dt(e['modified'])<=t
  d=gdal.Open(f'NETCDF:"{p}":CMI');b=d.GetRasterBand(1);md=d.GetMetadata();assert md['NC_GLOBAL#dataset_name']==e['key'].split('/')[-1] and abs((dt(md['NC_GLOBAL#time_coverage_end'])-dt(e['end'])).total_seconds())<=.1 and abs((dt(md['NC_GLOBAL#date_created'])-dt(e['created'])).total_seconds())<=.1
  a=sample(d,b,X,Y)*b.GetScale()+b.GetOffset();dq=gdal.Open(f'NETCDF:"{p}":DQF');assert d.GetGeoTransform()==dq.GetGeoTransform();quality=sample(dq,dq.GetRasterBand(1),X,Y);out[tag]=np.where((quality==0)&(a>=150)&(a<=350),a,np.nan)
 assert 0<=(t-dt(j['latest']['end'])).total_seconds()<=1200 and abs((dt(j['latest']['end'])-dt(j['older']['end'])).total_seconds()-1800)<=360
 if m is None:raise ValueError('no clock-qualified radar motion')
 dy,dx=m['motion'][:2];older=shift(out['older'],(2*dy,2*dx),order=1,mode='constant',cval=np.nan,prefilter=False);cool=older-out['latest'];return dict(bt=out['latest'],cool=cool),j
def mean(a,w,minimum=90):
 ok=np.isfinite(a)&(w>0);cov=float(w[ok].sum()*100);return (float(np.average(a[ok],weights=w[ok]))if cov>=minimum else None),cov
oldrows={(r['case'],r['site'],int(r['horizon'])):r for r in csv.DictReader(open(E/'out/opportunities.csv'))if r['reference']=='pass2'};rows=[];clocks=[];tiles=[];groups={}
METHODS=['stationary','motion','hrrr','blend','growth','adaptive','local','local_blend']
for c in C:
 k=c['id'];c=original[k];t=dt(c['decision']);home=(B/'nowcast/raw'if k in prior else E/'raw')/k;q,gt=readrad(c,home);mov,gap=moving(q,t);shape=next(iter(q.values()))[0].shape;X,Y=np.meshgrid(gt[0]+gt[1]*(np.arange(shape[1])+.5),gt[3]+gt[5]*(np.arange(shape[0])+.5));cl=dict(case=k,decision=iso(t),receipt=None,motion_gap=gap)
 envs={};sat={};fut=None;loc=None;dx=dy=None
 if mov:
  fut,loc,dx,dy,p=local(q,mov,t);tiles.extend(dict(case=k,**a)for a in p);cl.update(tiles=len(p),accepted_tiles=sum(a['accepted']for a in p),local_grid_pct=100*loc.mean(),global_dx=mov['motion'][1],global_dy=mov['motion'][0],global_boundary=max(abs(mov['motion'][0]),abs(mov['motion'][1]))>=8,radar_archive=iso(mov['clock']))
 try:envs,cl['env_archive']=env(c,X,Y)
 except Exception as e:cl['env_gap']=repr(e)
 try:
  sat,j=satellite(c,X,Y,mov);cl.update(abi_latest_end=j['latest']['end'],abi_latest_created=j['latest']['created'],abi_latest_archive=j['latest']['modified'],abi_older_end=j['older']['end'],abi_older_created=j['older']['created'],abi_older_archive=j['older']['modified'])
 except Exception as e:cl['abi_gap']=repr(e)
 clocks.append(cl)
 weights_by={sid:weights(v['geometry'](c,sid),gt,shape,80)for sid in c['sites']}
 profiles={}
 for sid,w in weights_by.items():
  p={}
  for key,a in envs.items():p[key],p[key+'_cov']=mean(a,w)
  p['env_screen']=None
  if all(p.get(x)is not None for x in ['pw','cape','ascent','mfc']):p['env_screen']=p['pw']>=35 and p['cape']>=250 and (p['ascent']>0 or p['mfc']>0)
  if sat:
   sx=abs(111195*gt[1]*np.cos(np.deg2rad(Y.mean())));sy=abs(111195*gt[5]);near=distance_transform_edt(w<=0,sampling=(sy,sx))<=20000;paired=near&np.isfinite(sat['bt'])&np.isfinite(sat['cool']);cov=100*paired.sum()/near.sum();p['abi_pair_cov']=cov;p['abi_cold_cool_frac']=float(((sat['bt']<235)&(sat['cool']>=5)&paired).sum()/paired.sum())if cov>=90 else None;p['abi_screen']=p['abi_cold_cool_frac']>=.1 if p['abi_cold_cool_frac']is not None else None
  if loc is not None:p['local_basin_pct']=float(100*w[loc].sum())
  profiles[sid]=p
 for h in [1,3]:
  path=E/'out'/f'{k}-{h}h.npz';assert path.exists()
  with np.load(path)as z:fields={n:z[n]for n in METHODS[:6]};obs=z['pass2'] if 'pass2'in z else None;assert np.array_equal(gt,z['transform'])
  if fut is not None:
   fields['local']=fut[:4*h].sum(axis=0)
   # Existing blend includes exactly .5 global first hour and .5 HRRR first hour + HRRR remainder.
   fields['local_blend']=fields['blend']+.5*(fut[:4].sum(axis=0)-mov['forecast'][:4].sum(axis=0))
  mask=np.logical_and.reduce([np.isfinite(a)for a in fields.values()]+[np.isfinite(obs)])if len(fields)==8 and obs is not None else np.zeros(shape,bool)
  for sid,w in weights_by.items():
   old=oldrows[k,sid,h];r={x:old[x]for x in ['case','region','group','site','name','decision','horizon','area','imperv','slope','soil','q0','rise','peak_utc','gauge_first','gauge_last','eligible','quiet_both_horizons']};r['horizon']=h;r['v9_eligible']=r.pop('eligible')=='True';r.update(profiles[sid]);r['eligible']=float(w[mask].sum()*100)>=99;r['common_cov']=float(w[mask].sum()*100)
   for name,a in {**fields,'pass2':obs}.items():
    r[name+'_independent'],r[name+'_coverage']=basin(a,w)
    if r['eligible']:r[name]=basin(a,w,mask)[0]
   if r['eligible']:
    r['positive_residual']=r['pass2']-r['blend']>=.25;r['blend_ge025']=r['blend']>=.25
   rows.append(r)
  data=dict(transform=gt,**fields,common=mask,**envs,**sat)
  if obs is not None:data['pass2']=obs
  if loc is not None:data.update(local_coverage=loc,dx=dx,dy=dy)
  np.savez_compressed(O/f'{k}-{h}h.npz',**data)
 print(k,cl,'matched',sum(r['eligible']for r in rows if r['case']==k),flush=True)
write('basins.csv',rows);write('clocks.csv',clocks);write('tiles.csv',tiles)
metrics=[];strata=[]
for h in [1,3]:
 for g in ['all','development','new_event','new_control']+[c['id']for c in C]:
  z=[r for r in rows if r['horizon']==h and r['eligible']and(g=='all'or r['group']==g or r['case']==g)]
  if not z:continue
  n=Counter(r['case']for r in z);w=np.array([1/n[r['case']]for r in z]);w/=w.sum();o=np.array([r['pass2']for r in z])
  for m in METHODS:
   a=np.array([r[m]for r in z]);metrics.append(dict(horizon=h,group=g,method=m,n=len(z),cases=len(n),mae=float(w@abs(a-o)),bias=float(w@(a-o)),wet_n=int((o>=.5).sum()),wet_miss=int(((o>=.5)&(a<.5)).sum()),dry_heavy=int(((o<=.05)&(a>=.5)).sum())))
  for diag in ['env_screen','abi_screen']:
   for rain in [False,True]:
    for state in [True,False,None]:
     zz=[r for r in z if r['blend_ge025']==rain and r.get(diag)==state];nn=Counter(r['case']for r in zz)
     if zz:
      wt=np.array([1/nn[r['case']]for r in zz]);wt/=wt.sum();res=np.array([r['positive_residual']for r in zz]);strata.append(dict(horizon=h,group=g,diagnostic=diag,blend_ge025=rain,screen=state,n=len(zz),cases=len(nn),underforecast_n=int(res.sum()),case_weighted_fraction=float(wt@res),mean_residual=float(wt@np.array([r['pass2']-r['blend']for r in zz]))))
write('metrics.csv',metrics);write('diagnostic-strata.csv',strata)
