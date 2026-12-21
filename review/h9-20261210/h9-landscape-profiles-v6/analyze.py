"""Retrospective only. The frozen case selection is separate from outcomes."""
from pathlib import Path
from collections import defaultdict,Counter
from datetime import datetime,timedelta,timezone
import csv,json,math,hashlib,sys,importlib.util
import numpy as np
from osgeo import gdal,ogr,osr
P=Path(__file__).resolve().parent;ROOT=P.parent;R=P/'raw';O=P/'out';O.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'inputs/v5/phase4'));import acquire as ac
sys.path.insert(0,str(ROOT/'inputs/v5/next'));spec=importlib.util.spec_from_file_location('oldbuild',ROOT/'inputs/v5/next/build.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b);b.R=R
read=b.read;sha=b.sha;utc=b.utc;iso=b.iso;H=b.H
C=read(P/'frozen.json')['cases']
# Import only the tested raster weighting helpers; avoid executing the prior case analysis.
prior=(ROOT/'inputs/v5/phase6/analyze.py').read_text();exec(prior[prior.index('def sr('):prior.index('def tile(')])
def write(name,rows):
 if not rows:return
 with (O/name).open('w') as f:
  w=csv.DictWriter(f,list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n');w.writeheader();w.writerows(rows)
def verify(p):
 m=read(p.with_suffix(p.suffix+'.json'));assert sha(p)==m['sha256'];return m
def tile(c,tag):
 p=R/c['id']/(tag+'.npz')
 if not p.exists():return None
 z=np.load(p);m=json.loads(z['meta'].item());assert sha(R/c['id']/(tag+'.gz'))==m['sha256']
 t=utc(c['start'])+int(tag[1:])*H/4 if tag.startswith('q') else utc(c['start']) if tag=='prior' else utc(c['end'])+(6*H if tag=='next6' else timedelta(0))
 assert utc(m['valid'])==t and m['product']==('RadarOnly_QPE_15M' if tag.startswith('q')else 'MultiSensor_QPE_06H_Pass2')
 return z['mm']/25.4,z['transform'],m
def timeseries(k,code):
 p=R/(k+'-'+code);verify(p);d=read(p);assert not any(x.get('rel')=='next'for x in d['links'])
 out=defaultdict(lambda:defaultdict(list))
 for f in d['features']:
  v=f['properties'];out[v['monitoring_location_id']][utc(v['time'])].append(v)
 return out
def good(v,code,provisional=False):
 if len(v)!=1:return None
 v=v[0];q=set(v['qualifier']or []);a=v['approval_status'];p=v['value']
 if a!='Approved' and not(provisional and a=='Provisional'):return None
 if p is None or q-({'REVISED'} if code!='00045' else set()):return None
 assert v['unit_of_measure']=={'00045':'in','00060':'ft^3/s','00065':'ft'}[code]
 p=float(p);return p if math.isfinite(p)and (p>=0 or code=='00065') else None
def getground(f,region):
 g=f['geometry'];sid=f['properties']['id'];z=np.load(R/(region+'-slope.npz'));sl=z['data'];w=b.weights(g,z['transform'],sl.shape,80);s,sc=b.rowmean(np.where(sl>=0,100*sl,np.nan),w)
 ip,ic=None,0;p=R/(sid+'-imperv.tif');l=R/(sid+'-land.tif')
 if p.exists()and l.exists():
  verify(p);verify(l);a=gdal.Open(str(p));d=gdal.Open(str(l));assert np.allclose(a.GetGeoTransform(),d.GetGeoTransform(),atol=.01,rtol=0)
  w,aa=projectmask(g,a,3);w2,ll=projectmask(g,d,3)
  if w is not None and w2 is not None and w.shape==w2.shape and np.allclose(w,w2):
   valid=np.isin(ll,[11,12,21,22,23,24,31,41,42,43,52,71,81,82,90,95]);land=valid&(ll!=11)
   if w[valid].sum()>=.9 and w[land].sum()>=.25:ip,ic=b.rowmean(np.where((aa>=0)&(aa<=100),aa,np.nan),w*land/w[land].sum())
 return dict(imperv=ip,imperv_cov=ic,slope=s,slope_cov=sc)
def soil(c,g):
 p=R/(c['id']+'-soil.tif')
 if not p.exists():return None,0,None,None
 m=read(R/(c['id']+'-soil.json'));assert sha(p)==m['crop_sha256']and utc(m['valid'])<utc(c['start'])and utc(m['timeCreated'])<=utc(c['start'])
 w,z=projectmask(g,gdal.Open(str(p)),10)
 if w is None:return None,0,m['valid'],m['timeCreated']
 v,cv=b.rowmean(np.where((z>=0)&(z<=1000),z*.1,np.nan),w);return v,cv,m['valid'],m['timeCreated']
def point(a,gt,lon,lat):
 x,dx,_,y,_,dy=gt;i=math.floor((lon-x)/dx);j=math.floor((lat-y)/dy)
 if 0<=i<a.shape[-1]and 0<=j<a.shape[-2]and np.isfinite(a[...,j,i]).all():return float(a[...,j,i].sum())
 return None
def fmtpeak(z):
 z=[(v,t)for v,t in z if v is not None];return max(z,default=(None,None))
def gt_extent(gt,shape):return [gt[0],gt[0]+shape[1]*gt[1],gt[3]+shape[0]*gt[5],gt[3]]
def files():
 f=read(P/'basin-status.json');return {region:[r['feature']for r in f if r['status']=='eligible'and r['region']==region]for region in ['stl','ky']}
features=files();ground={f['properties']['id']:getground(f,k)for k,fs in features.items()for f in fs}
rows=[];quarters=[];flows=[];reports=[];gauges=[];fore=[];gaps=[];spatial=[]
for c in C:
 k=c['id'];S=utc(c['start']);E=utc(c['end']);fs=features[c['region']];print(k,len(fs),flush=True)
 arr=[tile(c,f'q{i:02}') for i in range(1,25)];ref=next((x for x in arr if x is not None),None)
 if ref is None:gaps.append(dict(case=k,source='MRMS',reason='all quarters missing'));continue
 gt=ref[1];shape=ref[0].shape
 assert all(x is None or np.array_equal(x[1],gt) for x in arr)
 A=np.stack([x[0]if x is not None else np.full(shape,np.nan)for x in arr]);p2s={tag:tile(c,tag)for tag in ['prior','pass2','next6']};assert all(x is None or np.array_equal(x[1],gt)for x in p2s.values())
 F=timeseries(k,'00060');SS=timeseries(k,'00065');G=timeseries(k,'00045');loc={x['id']:x['geometry']['coordinates']for x in read(R/(c['region']+'-sites'))['features']}
 p=R/k/'reports.json';verify(p);rr=[]
 for f in read(p)['features']:
  v=f['properties'];t=utc(v['valid']);x,y=v['lon'],v['lat']
  if S-3*H<=t<E+6*H and c['box'][0]<=x<=c['box'][2] and c['box'][1]<=y<=c['box'][3] and v['typetext'] in ['FLASH FLOOD','FLOOD','DEBRIS FLOW']:
   pt=ogr.Geometry(ogr.wkbPoint);pt.AddPoint(x,y);ids=[f['properties']['id']for f in fs if geom(f['geometry']).Intersects(pt)]
   rr.append(dict(case=k,valid=iso(t),phase='evaluation' if S<=t<E else 'context' if t<S else 'following',type=v['typetext'],lon=x,lat=y,city=v['city'],product=v['product_id'],remark=v['remark'],intersected_sites=';'.join(ids)))
 reports.extend(rr)
 for sid,ser in G.items():
  if sid not in loc:continue
  t=sorted(ser);cad=Counter(int((z-a).total_seconds()/60)for a,z in zip(t,t[1:])).most_common(1)
  if not cad or cad[0][0] not in [5,15]:continue
  cad=cad[0][0];xx,yy=loc[sid]
  for n in (1,2,4,12):
   for j in range(n,25):
    end=S+j*H/4;start=end-n*H/4;vs=[ser.get(start+timedelta(minutes=i),[])for i in range(cad,n*15+1,cad)]
    v=[good(x,'00045',True)for x in vs];gauge=sum(v)if all(x is not None for x in v)else None;a=point(A[j-n:j],gt,xx,yy)
    flag='approved'if gauge is not None and all(x[0]['approval_status']=='Approved'for x in vs)else'provisional/mixed'if gauge is not None else 'missing or qualified'
    gauges.append(dict(case=k,site=sid,duration=15*n,end=iso(end),lon=xx,lat=yy,gauge=gauge,radar=a,status=flag))
 # Native radar maps plus rainfall means preserve spatial support, independent of model.
 np.savez_compressed(O/(k+'-maps.npz'),transform=gt,prior=p2s['prior'][0]if p2s['prior']else np.full(shape,np.nan),pass2=p2s['pass2'][0]if p2s['pass2']else np.full(shape,np.nan),next6=p2s['next6'][0]if p2s['next6']else np.full(shape,np.nan),peak15=np.max(A,axis=0))
 h=ff=None
 try:
  cc=dict(c,init=iso(S.replace(hour=0)),ffg=iso(S.replace(hour=0)));x,dx,_,y,_,dy=gt;X,Y=np.meshgrid(x+(np.arange(shape[1])+.5)*dx,y+(np.arange(shape[0])+.5)*dy)
  h=b.newmodel(cc,'hrrr',X,Y);ff,refs,fc,receipt=b.newffg(cc,X,Y);assert receipt is None
 except Exception as exc:gaps.append(dict(case=k,source='forecast/FFG',reason=repr(exc)));h=None
 for f in fs:
  g=f['geometry'];s=f['properties'];sid=s['id'];area=s['area'];w=b.weights(g,gt,shape,80)
  st,sc,sv,sp=soil(c,g);r=dict(case=k,region=c['region'],role=c['role'],site=sid,name=s['name'],area=area,start=c['start'],end=c['end'],soil=st,soil_cov=sc,soil_valid=sv,soil_created=sp,**ground[sid],sbs=None,sbs_cov=0,report_hits=sum(sid in v['intersected_sites'].split(';')and v['phase']=='evaluation'for v in rr))
  for name,tag in [('prior','prior'),('pass2','pass2'),('following','next6')]:
   z=p2s[tag];num,cov=b.rowmean(z[0],w)if z else (None,0);r[name]=num;r[name+'_cov']=cov;r[name+'_published']=z[2].get('modified')if z else None
  for n in [1,2,4,12]:
   vals=[]
   for j in range(n,25):
    v,cv=b.rowmean(A[j-n:j].sum(axis=0),w);t=iso(S+j*H/4);vals.append((v,t));quarters.append(dict(case=k,site=sid,duration_min=15*n,end=t,amount=v,coverage=cv))
   pk,t=fmtpeak(vals);r[f'peak{n*15}']=pk;r[f'peak{n*15}_end']=t;r[f'count{n*15}']=sum(x is not None for x,_ in vals);r[f'expected{n*15}']=25-n
  for code,allser,label in [('00060',F,'flow'),('00065',SS,'stage')]:
   ss=allser.get(sid,{});clean={t:z for t,v in ss.items()if (z:=good(v,code))is not None}
   for t,vv in sorted(ss.items()):
    for v in vv:flows.append(dict(case=k,site=sid,code=code,time=iso(t),value=v['value'],approval=v['approval_status'],qualifiers=';'.join(v['qualifier']or []),eligible=good(vv,code) is not None))
   r[label+'_baseline']=clean.get(S);r[label+'_excluded']=len(ss)-len(clean)
   for n,lo,hi in [('shift',S,E),('following',E,E+6*H)]:
    x=[(v,t)for t,v in clean.items()if lo<t<=hi];val,t=fmtpeak(x);r[label+'_'+n+'_peak']=val;r[label+'_'+n+'_time']=iso(t)if t else None;r[label+'_'+n+'_n']=len(x)
   if code=='00060':
    # Retain 15-minute endpoint chain: no interpolated rise, no later max mixed with this one.
    for n in [30,60]:
     x=[((v-clean[t-timedelta(minutes=n)])/area,t)for t,v in clean.items()if S+timedelta(minutes=n)<=t<=E and all(t-timedelta(minutes=j)in clean for j in range(0,n+1,15))]
     val,t=fmtpeak(x);r[f'rise{n}']=max(0,val)if val is not None else None;r[f'rise{n}_end']=iso(t)if t else None;r[f'rise{n}_pairs']=len(x)
  r['response_status']='approved within-shift exact-pair response'if r['rise60']is not None else 'no approved exact-pair response'
  rows.append(r)
  if h is not None:
   for n in [1,3,6]:
    for j in range(n,7):
     off=j-n;q=h[0][off:j].sum(axis=0);m=h[1][off:j].all(axis=0);fg=ff[n];obs=A[off*4:j*4].sum(axis=0)if n!=6 else p2s['pass2'][0]if p2s['pass2']else np.full(shape,np.nan);nom=m&np.isfinite(q)&np.isfinite(fg);common=nom&np.isfinite(obs);aa,c1=b.rowmean(q,w,nom);gg,_=b.rowmean(fg,w,nom);bb,c2=b.rowmean(q,w,common);oo,_=b.rowmean(obs,w,common);gg2,_=b.rowmean(fg,w,common);frac,_=b.rowmean((q>fg).astype(float),w,nom)
     fore.append(dict(case=k,site=sid,duration=n,end_hour=j,qpf=aa,ffg=gg,surplus=aa-gg if aa is not None and gg is not None else None,positive_fraction=frac,nominal_cov=c1,common_qpf=bb,common_ffg=gg2,common_obs=oo,common_cov=c2,archive_modified=iso(max([h[2][0]]+h[2][off:j+1])),guidance_ref=refs[n],guidance_modified=fc,actual_receipt=None))
 for f in fs:spatial.append(dict(type='Feature',geometry=f['geometry'],properties=dict(region=c['region'],**f['properties'])))
write('new-basins.csv',rows);write('new-quarters.csv',quarters);write('new-flow-stage.csv',flows);write('new-reports.csv',reports);write('new-gauges.csv',gauges);write('new-forecast.csv',fore);(O/'gaps.json').write_text(json.dumps(gaps,indent=2)+'\n');(O/'new-geometry.json').write_text(json.dumps(dict(type='FeatureCollection',features=list({(x['properties']['region'],x['properties']['id']):x for x in spatial}.values())),separators=(',',':'))+'\n')
print('rows',len(rows),'reports',len(reports),'gauge intervals',len(gauges),'forecast',len(fore),'gaps',gaps)
