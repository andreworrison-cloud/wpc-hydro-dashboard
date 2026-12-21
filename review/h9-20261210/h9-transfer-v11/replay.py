"""Independent transfer of frozen v10 screen and baseline. No new fitting."""
from pathlib import Path
import csv,json,math,hashlib,datetime
from collections import Counter,defaultdict
import numpy as np
from scipy.ndimage import distance_transform_edt, maximum_filter
from osgeo import gdal,ogr
P=Path(__file__).resolve().parent;B=P.parent;R=P/'raw';O=P/'out'
s={'__file__':str(B/'synergy/replay.py')};st=(B/'synergy/replay.py').read_text();exec(st[:st.index('oldrows=')],s);s['P']=P
v=s['v'];v['R']=R;v['v']['R']=R
dt,iso,sha,read,weights,moving,basin,sample,local,env,satellite,mean=map(s.get,['dt','iso','sha','read','weights','moving','basin','sample','local','env','satellite','mean'])
H,M=s['H'],s['M'];C=read(P/'frozen.json')['cases'];G=read(P/'geometry.json')['features']
def verified(p):
 j=read(p.with_suffix(p.suffix+'.json'));assert sha(p)==j['sha256'];return j
def write(n,r):s['write'].__globals__['O']=O;s['write'](n,r)
def rad(c):
 home=R/c['id'];q={};gt=None
 for p in sorted(home.glob('q*.npz')):
  with np.load(p)as z:
   m=json.loads(z['meta'].item());assert sha(p.with_suffix('.gz'))==m['sha256'] and m['product']=='RadarOnly_QPE_15M';t=dt(m['valid']);assert t==dt(c['start'])+int(p.stem[1:])*M
   if gt is None:gt=z['transform']
   assert np.array_equal(gt,z['transform']);q[t]=(z['mm']/25.4,dt(m['modified']),m)
 return q,gt
def pass2(c,gt):
 arr=[]
 for h in range(1,4):
  p=R/c['id']/f'p{h}.npz'
  if not p.exists():arr.append(None);continue
  with np.load(p)as z:
   m=json.loads(z['meta'].item());assert sha(p.with_suffix('.gz'))==m['sha256'] and m['product']=='MultiSensor_QPE_01H_Pass2' and dt(m['valid'])==dt(c['decision'])+h*H and np.array_equal(z['transform'],gt);arr.append(z['mm']/25.4)
 return arr
def ffg(c,X,Y):
 t=dt(c['decision']);out={};status=[]
 for p in sorted((R/c['id']).glob('ffg-*.grib2.json'),reverse=True):
  j=read(p);r=dict(case=c['id'],file=p.name[:-5],archive=j.get('modified'),receipt=None,status='gap',error=j.get('error'))
  try:
   f=p.with_suffix('');assert sha(f)==j['sha256'];d=gdal.Open(str(f));bands={}
   for i in range(1,d.RasterCount+1):
    b=d.GetRasterBand(i);m=b.GetMetadata();assert m['GRIB_ELEMENT']=='FFLDG' and m['GRIB_UNIT']=='[kg/(m^2)]' and m['GRIB_SHORT_NAME']=='0-SFC';ref=datetime.datetime.fromtimestamp(int(m['GRIB_REF_TIME']),datetime.timezone.utc);h=(int(m['GRIB_VALID_TIME'])-int(m['GRIB_REF_TIME']))//3600;assert ref==dt(datetime.datetime.strptime(f.stem[4:],'%Y%m%d%H').replace(tzinfo=datetime.timezone.utc).isoformat());bands[h]=b
   assert 1 in bands and 3 in bands;r['reference']=iso(ref);r['status']='late archive' if dt(j['modified'])>t else 'qualified' if ref<=t and t-ref<=12*H else 'invalid age'
   if r['status']=='qualified'and not out:
    for h in (1,3):
     a=sample(d,bands[h],X,Y)/25.4;out[h]=np.where(a>0,a,np.nan)
  except Exception as e:r['error']=repr(e)
  status.append(r)
 return out,status
def glm(c):
 home=R/c['id']/'glm';j=read(home/'selection.json');t=dt(c['decision']);start=dt(j['start']);end=dt(j['end']);entries=sorted(j['entries'],key=lambda x:x['start']);assert len(entries)==60 and end-start==datetime.timedelta(minutes=20)
 arr=[[],[]];total=[0,0];src=[];bad=[];mid=start+(end-start)/2
 for i,e in enumerate(entries):
  p=home/e['key'].split('/')[-1];ex=start+datetime.timedelta(seconds=20*i)
  try:
   assert dt(e['start'])==ex and dt(e['end'])==ex+datetime.timedelta(seconds=20) and e['qualifies'] and dt(e['created'])<=t and dt(e['modified'])<=t
   z=verified(p);assert dt(z['modified'])==dt(e['modified'])
   d=gdal.OpenEx(str(p),gdal.OF_MULTIDIM_RASTER);g=d.GetRootGroup();attrs={a.GetName():a.Read()for a in g.GetAttributes()};assert attrs['dataset_name']==p.name and abs((dt(attrs['time_coverage_start'])-ex).total_seconds())<=.1 and abs((dt(attrs['time_coverage_end'])-dt(e['end'])).total_seconds())<=.1 and abs((dt(attrs['date_created'])-dt(e['created'])).total_seconds())<=.1
   xx=[g.OpenMDArray(k).ReadAsArray()for k in ['flash_lat','flash_lon','flash_quality_flag','flash_id']];assert len({len(x)for x in xx})==1 and len(set(xx[3]))==len(xx[3]);lat,lon,flag,_=xx
   valid=(flag==0)&np.isfinite(lat)&np.isfinite(lon)&(abs(lat)<=90)&(abs(lon)<=180);i1=0 if ex<mid else 1;total[i1]+=int(valid.sum());box=c['box'];sel=valid&(lon>=box[0]-.4)&(lon<=box[2]+.4)&(lat>=box[1]-.4)&(lat<=box[3]+.4);arr[i1].extend(zip(lon[sel].tolist(),lat[sel].tolist()));src.append(dict(file=p.name,sha256=z['sha256'],archive=e['modified'],retrieved=z['retrieved_utc'],count_quality0=int(valid.sum())))
  except Exception as err:bad.append(dict(file=p.name,error=repr(err)))
 rec=dict(case=c['id'],start=j['start'],end=j['end'],decision=c['decision'],n_good=len(src),n_expected=60,raw_quality0=total,sources=src,gaps=bad,receipt=None)
 (O/(c['id']+'-glm.json')).write_text(json.dumps(rec,indent=2)+'\n')
 return ([np.array(x).reshape(-1,2)for x in arr] if not bad else None),rec
def glm_counts(arr,w,gt):
 if arr is None:return {}
 # Distances to rasterized basin footprint (approximate km), 20km neighborhood.
 shape=w.shape;sx=111195*gt[1]*math.cos(math.radians(gt[3]+shape[0]*gt[5]/2));sy=111195*abs(gt[5]);d=distance_transform_edt(w<=0,sampling=(sy,sx));counts=[]
 for a in arr:
  ix=np.floor((a[:,0]-gt[0])/gt[1]).astype(int);iy=np.floor((a[:,1]-gt[3])/gt[5]).astype(int);ok=(ix>=0)&(ix<shape[1])&(iy>=0)&(iy<shape[0]);counts.append(int((d[iy[ok],ix[ok]]<=20000).sum()))
 return dict(glm_earlier=counts[0],glm_latest=counts[1],glm_screen=counts[1]>=3 and counts[1]>counts[0])
def flow(c):
 p=R/c['id']/'00060.json';verified(p);d=read(p);assert not any(l['rel']=='next'for l in d['links']);series=defaultdict(lambda:defaultdict(list))
 for f in d['features']:
  a=f['properties'];assert a['parameter_code']=='00060';series[a['monitoring_location_id']][dt(a['time'])].append(a)
 return series
def static(c,f):
 k=c['region'];geo=f['geometry'];r={}
 p=R/(k+'-slope.npz')
 if p.exists():
  with np.load(p)as z:
   a=z['data'].astype(float)*100;w=weights(geo,z['transform'],a.shape,10);r['slope'],r['slope_cov']=mean(np.where(a>=0,a,np.nan),w)
 p=R/(k+'-imperv.tif')
 if p.exists():
  try:
   verified(p);ds=gdal.Open(str(p));w,z=v['projectmask'](geo,ds,4);ok=(z>=0)&(z<=100)&np.isfinite(z);r['imperv'],r['imperv_cov']=mean(np.where(ok,z,np.nan),w)
  except Exception as e:r['imperv_gap']=repr(e)
 return r
rows=[];clocks=[];ffgs=[];reports=[];points=[];methods=['stationary','motion','hrrr','blend','local','local_blend']
for c in C:
 k=c['id'];t=dt(c['decision']);q,gt=rad(c);cl=dict(case=k,decision=c['decision'],receipt=None);qshape=next(iter(q.values()))[0].shape;X,Y=np.meshgrid(gt[0]+gt[1]*(np.arange(qshape[1])+.5),gt[3]+gt[5]*(np.arange(qshape[0])+.5));mov,gap=moving(q,t);cl['motion_gap']=gap
 try:mods,mc=v['model'](c,gt,qshape);cl['model_archive']=iso(mc)
 except Exception as e:mods=None;cl['model_gap']=repr(e)
 envs={};sat={}
 try:envs,cl['env_archive']=env(c,X,Y)
 except Exception as e:cl['env_gap']=repr(e)
 try:sat,j=satellite(c,X,Y,mov);cl.update(abi_latest_end=j['latest']['end'],abi_latest_archive=j['latest']['modified'],abi_older_end=j['older']['end'],abi_older_archive=j['older']['modified'])
 except Exception as e:cl['abi_gap']=repr(e)
 try:flashes,gl=glm(c);cl['glm_complete']=gl['n_good'];cl['glm_expected']=60
 except Exception as e:flashes=None;cl['glm_gap']=repr(e)
 guidance,fg=ffg(c,X,Y);ffgs.extend(fg);cl['ffg_qualified']=bool(guidance)
 ps=pass2(c,gt);fl=flow(c);features=[f for f in G if f['properties']['region']==c['region']];profiles={};ws={}
 if mov:
  fut,loc,dx,dy,patch=local(q,mov,t);cl.update(radar_archive=iso(mov['clock']),radar_last=iso(mov['last']),global_dx=mov['motion'][1],global_dy=mov['motion'][0],global_boundary=bool(max(abs(mov['motion'][0]),abs(mov['motion'][1]))>=8),local_grid_pct=float(loc.mean()*100))
  # Eight preceding quarters, same decision cutoff.
  last=mov['last'];hist=[last-i*M for i in range(8)];prior=np.stack([q[u][0]for u in hist]).sum(0)if all(u in q and u<=q[u][1]<=t for u in hist)else None
 else:prior=None
 for f in features:
  sid=f['properties']['id'];w=weights(f['geometry'],gt,qshape,80);ws[sid]=w;p=static(c,f);p['area']=f['properties']['area'];p['name']=f['properties']['name'];p['prior2h'],p['prior2h_cov']=basin(prior,w);p['soil']=None;p['burn']=None
  for key,a in envs.items():p[key],p[key+'_cov']=mean(a,w)
  if all(p.get(x)is not None for x in ['pw','cape','ascent','mfc']):p['env_screen']=p['pw']>=35 and p['cape']>=250 and (p['ascent']>0 or p['mfc']>0)
  if sat:
   sx=abs(111195*gt[1]*np.cos(np.deg2rad(Y.mean())));sy=abs(111195*gt[5]);near=distance_transform_edt(w<=0,sampling=(sy,sx))<=20000;pair=near&np.isfinite(sat['bt'])&np.isfinite(sat['cool']);cov=100*pair.sum()/near.sum();p['abi_cov']=cov
   if cov>=90:p['abi_frac']=float(((sat['bt']<235)&(sat['cool']>=5)&pair).sum()/pair.sum());p['abi_screen']=p['abi_frac']>=.1
  p.update(glm_counts(flashes,w,gt));profiles[sid]=p
 for h in [1,3]:
  fields={}
  if mods is not None:fields['hrrr']=mods[:h].sum(0)
  if mov:
   fields.update(stationary=mov['latest']*4*h,motion=mov['forecast'][:4*h].sum(0),local=fut[:4*h].sum(0))
   if mods is not None:
    rest=mods[1:h].sum(0);fields.update(blend=.5*mov['forecast'][:4].sum(0)+.5*mods[0]+rest,local_blend=.5*fut[:4].sum(0)+.5*mods[0]+rest)
  obs=np.stack(ps[:h]).sum(0)if all(a is not None for a in ps[:h])else None;mask=np.logical_and.reduce([np.isfinite(a)for a in fields.values()]+[np.isfinite(obs)])if len(fields)==len(methods)and obs is not None else np.zeros(qshape,bool)
  for sid,w in ws.items():
   p=profiles[sid];r=dict(case=k,region=c['region'],role=c['role'],site=sid,decision=c['decision'],horizon=h,**p);r['common_cov']=float(w[mask].sum()*100);r['eligible']=r['common_cov']>=99;r.update(v['outcome'](fl.get(sid,{}),t,h,p['area'])or{})
   for name,a in {**fields,'pass2':obs}.items():
    r[name+'_independent'],r[name+'_coverage']=basin(a,w)
    if r['eligible']:r[name]=basin(a,w,mask)[0]
   if r['eligible']:r['residual_ge025']=r['pass2']-r['blend']>=.25;r['blend_ge025']=r['blend']>=.25
   if h in guidance and 'blend'in fields:
    gm=np.isfinite(guidance[h])&np.isfinite(fields['blend']);r['ffg'],r['ffg_cov']=basin(guidance[h],w,gm);r['surplus'],_=basin(fields['blend']-guidance[h],w,gm)
   rows.append(r)
  d=dict(transform=gt,**fields,common=mask,**envs,**sat);d.update(pass2=obs)if obs is not None else None
  if h in guidance:d['ffg']=guidance[h];d['surplus']=fields['blend']-guidance[h] if 'blend'in fields else np.full(qshape,np.nan)
  if flashes is not None:d.update(glm_previous=flashes[0],glm_latest=flashes[1])
  if mov:d.update(dx=dx,dy=dy,local_coverage=loc)
  np.savez_compressed(O/f'{k}-{h}h.npz',**d)
 # later report/gauge corroboration, only exact within period. Point gauges not basin estimates.
 try:
  p=R/k/'reports.json';verified(p)
  for f in read(p)['features']:
   a=f['properties'];tm=dt(a['valid']);w,s1,e,n=c['box']
   if t-H<=tm<=t+3*H and w<=a['lon']<=e and s1<=a['lat']<=n and a['typetext'] in ['FLOOD','FLASH FLOOD','DEBRIS FLOW']:reports.append(dict(case=k,phase='future'if tm>t else 'prior',valid=a['valid'],type=a['typetext'],lon=a['lon'],lat=a['lat'],product=a['product_id']))
 except Exception as e:cl['lsr_gap']=repr(e)
 try:
  p=R/k/'00045.json';verified(p);d=read(p);assert not any(l['rel']=='next'for l in d['links']);ser=defaultdict(lambda:defaultdict(list));coords={}
  for f in d['features']:
   a=f['properties'];assert a['parameter_code']=='00045';sid=a['monitoring_location_id'];ser[sid][dt(a['time'])].append(a);coords[sid]=f['geometry']['coordinates']
  for sid,q1 in ser.items():
   ts=sorted(q1)
   if len(ts)<2:continue
   cad=Counter(int((b-a).total_seconds()/60)for a,b in zip(ts,ts[1:])).most_common(1)[0][0]
   if cad not in [5,15,60]:continue
   lon,lat=coords[sid];i=int((lon-gt[0])/gt[1]);j=int((lat-gt[3])/gt[5])
   for h in [1,3]:
    vv=[q1.get(t+datetime.timedelta(minutes=d),[])for d in range(cad,h*60+1,cad)];ok=all(len(x)==1 and x[0]['approval_status']=='Approved'and not x[0]['qualifier']and x[0]['unit_of_measure']=='in'and float(x[0]['value'])>=0 for x in vv);obs=np.stack(ps[:h]).sum(0)if all(a is not None for a in ps[:h])else None
    points.append(dict(case=k,site=sid,horizon=h,cadence=cad,approved_complete=ok,gauge_in=sum(float(x[0]['value'])for x in vv)if ok else None,pass2_point_in=float(obs[j,i])if obs is not None and 0<=i<qshape[1]and 0<=j<qshape[0]and np.isfinite(obs[j,i])else None))
 except Exception as e:cl['precip_gap']=repr(e)
 cl['basins']=len(features);clocks.append(cl);print(k,cl,flush=True)
 # interim save
 write('basins.csv',rows);write('clocks.csv',clocks);write('ffg-clocks.csv',ffgs);write('reports.csv',reports);write('point-gauges.csv',points)
for r in rows:
 pair=[x for x in rows if x['case']==r['case']and x['site']==r['site']];r['quiet']=r['role'].startswith('calendar') and len(pair)==2 and all(x.get('prior2h')is not None and x['prior2h']<=.05 and x.get('pass2_independent')is not None and x['pass2_independent']<=.05 for x in pair)
write('basins.csv',rows)
metrics=[];strata=[]
for h in [1,3]:
 for label in ['all','event','comparison','quiet']+[c['id']for c in C]:
  z=[r for r in rows if r['horizon']==h and r['eligible']and(label=='all'or label==r['case']or label=='event'and r['role']=='documented event'or label=='comparison'and r['role'].startswith('calendar')or label=='quiet'and r['quiet'])]
  if not z:continue
  n=Counter(r['case']for r in z);w=np.array([1/n[r['case']]for r in z]);w/=w.sum();o=np.array([r['pass2']for r in z])
  for m in methods:
   a=np.array([r[m]for r in z]);metrics.append(dict(horizon=h,group=label,method=m,n=len(z),cases=len(n),mae=float(w@abs(a-o)),bias=float(w@(a-o)),wet_n=int((o>=.5).sum()),wet_miss=int(((o>=.5)&(a<.5)).sum())))
  for diag in ['env_screen','abi_screen','glm_screen']:
   for rain in [False,True]:
    for state in [True,False,None]:
     zz=[r for r in z if r['blend_ge025']==rain and r.get(diag)==state];nn=Counter(r['case']for r in zz)
     if zz:
      wt=np.array([1/nn[r['case']]for r in zz]);wt/=wt.sum();res=np.array([r['residual_ge025']for r in zz]);strata.append(dict(horizon=h,group=label,diagnostic=diag,blend_ge025=rain,screen=state,n=len(zz),cases=len(nn),underforecast_n=int(res.sum()),case_weighted_fraction=float(wt@res)))
write('metrics.csv',metrics);write('diagnostic-strata.csv',strata)
