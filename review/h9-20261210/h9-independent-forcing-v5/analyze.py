"""Independent H9 case checks; observations are later evidence, no historical receipts."""
from pathlib import Path
import sys,json,csv,collections,math,hashlib,importlib.util
from datetime import datetime,timedelta,timezone
from email.utils import parsedate_to_datetime
import numpy as np
from osgeo import gdal,ogr,osr
P=Path(__file__).resolve().parent;R=P/'raw';O=P/'publish';ROOT=P.parent
# Reuse preserved numerical helpers without executing previous build.
sys.path.insert(0,str(ROOT/'phase4'))
import acquire as ac
sys.path.insert(0,str(ROOT/'next'))
spec=importlib.util.spec_from_file_location('v3build',ROOT/'next/build.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b);b.R=R
read=b.read;sha=b.sha;utc=b.utc;iso=b.iso;H=b.H
D=read(ROOT/'phase5/publish/data.json')
def write(name,rs):
 if not rs:return
 with (O/name).open('w')as f:
  w=csv.DictWriter(f,list(dict.fromkeys(k for r in rs for k in r)),lineterminator='\n');w.writeheader();w.writerows(rs)
def verify(p):
 m=read(p.with_suffix(p.suffix+'.json'));assert sha(p)==m['sha256'];return m
def sr(n):
 s=osr.SpatialReference();s.ImportFromEPSG(n);s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);return s
WGS=sr(4326)
def geom(g):return ogr.CreateGeometryFromJson(json.dumps(g))
def inside(g,box):
 w,e,s,n=geom(g).GetEnvelope();return box[0]<=w<e<=box[2] and box[1]<=s<n<=box[3]
def projectmask(g,d,f=5):
 z=geom(g);dst=d.GetSpatialRef();dst.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);z.Transform(osr.CoordinateTransformation(WGS,dst));x,dx,_,y,_,dy=d.GetGeoTransform();w,e,s,n=z.GetEnvelope()
 i0=math.floor((w-x)/dx);i1=math.ceil((e-x)/dx);j0=math.floor((n-y)/dy);j1=math.ceil((s-y)/dy)
 if i1<=i0 or j1<=j0:return None,None
 mem=gdal.GetDriverByName('MEM').Create('',(i1-i0)*f,(j1-j0)*f,1,gdal.GDT_Byte);mem.SetGeoTransform((x+i0*dx,dx/f,0,y+j0*dy,0,dy/f));mem.SetProjection(d.GetProjection());ds=ogr.GetDriverByName('Memory').CreateDataSource('');l=ds.CreateLayer('g',dst,z.GetGeometryType());feat=ogr.Feature(l.GetLayerDefn());feat.SetGeometry(z);l.CreateFeature(feat);gdal.RasterizeLayer(mem,[1],l,burn_values=[1]);w=mem.ReadAsArray().reshape(j1-j0,f,i1-i0,f).mean(axis=(1,3));a=np.full(w.shape,np.nan)
 if not w.sum():return None,None
 w/=w.sum();i=max(0,i0);j=max(0,j0);ii=min(d.RasterXSize,i1);jj=min(d.RasterYSize,j1)
 if ii>i and jj>j:a[j-j0:jj-j0,i-i0:ii-i0]=d.GetRasterBand(1).ReadAsArray(i,j,ii-i,jj-j)
 return w,a
def tile(c,tag):
 z=np.load(R/c['id']/(tag+'.npz'));m=json.loads(z['meta'].item());assert sha(R/c['id']/(tag+'.gz'))==m['sha256']
 t=utc(c['start'])+int(tag[1:])*H/4 if tag.startswith('q') else utc(c['start']) if tag=='prior' else utc(c['end'])+(6*H if tag=='next6' else timedelta(0))
 assert utc(m['valid'])==t and m['product']==('RadarOnly_QPE_15M'if tag.startswith('q')else 'MultiSensor_QPE_06H_Pass2')
 return z['mm']/25.4,z['transform'],m
def rain(c):
 zz=[tile(c,f'q{i:02}')for i in range(1,25)];p2,gt,m=tile(c,'pass2');assert all(np.array_equal(v[1],gt) for v in zz);return np.stack([v[0]for v in zz]),p2,gt,[v[2]for v in zz],m
def pcell(a,gt,lon,lat):
 x,dx,_,y,_,dy=gt;ix=math.floor((lon-x)/dx);iy=math.floor((lat-y)/dy)
 if 0<=iy<a.shape[-2] and 0<=ix<a.shape[-1] and np.isfinite(a[...,iy,ix]).all():return float(a[...,iy,ix].sum())
 return None
def clean_usgs(k,code):
 p=R/(k+'-'+code)
 if not p.exists():return {}
 verify(p);d=read(p);assert not any(v.get('rel')=='next'for v in d['links'])
 g=collections.defaultdict(lambda:collections.defaultdict(list))
 for f in d['features']:
  v=f['properties'];g[v['monitoring_location_id']][utc(v['time'])].append(v)
 return g
def allowed(v,code,strict=True):
 if len(v)!=1:return None
 v=v[0];q=set(v['qualifier']or [])
 if v['value'] is None or v['approval_status'] not in ['Approved','Provisional']:return None
 if q-({'REVISED'} if code!='00045' else set()):return None
 if strict and v['approval_status']!='Approved':return None
 val=float(v['value']);return val if (code=='00065' or val>=0) and math.isfinite(val) else None
cases=read(P/'frozen.json');cases.insert(1,read(P/'extension.json'))
# USGS-approved data for Hermits; IEM historical DCP counters separately (approval unknown).
guagerows=[];gaugesummary=[];reports=[];firestat=[];fire_rain=[];firegeo={};case_data={}
for c in cases:
 k=c['id'];o,p2,gt,meta,m=rain(c);case_data[k]=(o,p2,gt,meta,m);start=utc(c['start']);end=utc(c['end']);city=k.split('-')[0]
 p=R/k/'reports.json';verify(p)
 for f in read(p)['features']:
  v=f['properties'];t=utc(v['valid']);lat,lon=v['lat'],v['lon']
  if start<=t<end and c['box'][0]<=lon<=c['box'][2] and c['box'][1]<=lat<=c['box'][3] and v['typetext'] in ['FLASH FLOOD','FLOOD','DEBRIS FLOW']:reports.append(dict(case=k,valid=iso(t),type=v['typetext'],lat=lat,lon=lon,city=v['city'],product=v['product_id'],remark=v['remark']))
 stations=[]
 if city!='kerr':
  net='co' if city=='grizzly'else'nm';p=R/(net+'-dcp');verify(p);loc={f['id']:f['geometry']['coordinates']for f in read(p)['features']}
  paths=[R/'grizzly-late-hads'] if k=='grizzly-20210730' else list(R.glob(city+'-hads-*'))
  for p in paths:
   if p.suffix=='.json' or not p.read_text().startswith('station,'):continue
   verify(p);r=list(csv.DictReader(p.open()))
   for station in sorted(set(v['station']for v in r)):
    rs=[v for v in r if v['station']==station];col='PCIRGZ' if city=='grizzly'else'PCIRGZZ'
    if col not in rs[0]:continue
    accum=collections.defaultdict(list)
    for v in rs:
     if v[col]!='':accum[utc(v['utc_valid'].replace(' ','T')+'Z')].append(float(v[col]))
    vals={t:v[0]for t,v in accum.items()if len(set(v))==1 and v[0]>=0}
    status='HADS archived counter; approval unknown'
    if station=='R17N5':status+='; withheld: incompatible with colocated approved USGS and apparent counter jump'
    if station=='GCFC2':status+='; alternate counter differs; primary PCIRGZ only'
    stations.append((station,loc[station],status,vals,'counter',5))
 if city!='grizzly':
  pp=R/(k+'-sites');verify(pp);loc={f['id']:f['geometry']['coordinates']for f in read(pp)['features']};g=clean_usgs(k,'00045')
  for sid,ser in g.items():
   try:pt=loc[sid]
   except KeyError:continue
   times=sorted(ser);diffs=collections.Counter(int((t-s).total_seconds()/60)for s,t in zip(times,times[1:]));cad=diffs.most_common(1)[0][0]
   assert all(v['unit_of_measure']=='in'for vs in ser.values()for v in vs)
   if cad not in [5,15]:continue
   status='Approved' if all(v['approval_status']=='Approved'for vs in ser.values()for v in vs)else'Provisional/mixed'
   vals={t:allowed(v,'00045',strict=False)for t,v in ser.items()}
   stations.append((sid,pt,'USGS interval; '+status,vals,'increment',cad))
 for sid,pt,status,vals,kind,cad in stations:
  for n in [1,2,4,12]:
   block=[]
   for j in range(n,25):
    en=start+j*H/4;lo=en-n*H/4;times=[lo+timedelta(minutes=i)for i in range(0,n*15+1,cad)]
    vv=[vals.get(t)for t in times] if kind=='counter'else [vals.get(t)for t in times[1:]]
    g=None
    if all(v is not None for v in vv) and (kind!='counter'or all(b>=a-1e-8 for a,b in zip(vv,vv[1:]))):g=round(vv[-1]-vv[0] if kind=='counter'else sum(vv),5)
    rad=pcell(o[j-n:j],gt,*pt);r=dict(case=k,station=sid,source=status,lon=pt[0],lat=pt[1],duration_min=n*15,end=iso(en),gauge_in=g if 'withheld:' not in status else None,raw_gauge_candidate_in=g,radar_in=rad);guagerows.append(r);block.append(r)
   v=[r for r in block if r['gauge_in'] is not None and r['radar_in'] is not None];gmax=max(v,key=lambda r:r['gauge_in'],default=None);rmax=max(v,key=lambda r:r['radar_in'],default=None)
   gaugesummary.append(dict(case=k,station=sid,source=status,lon=pt[0],lat=pt[1],duration_min=n*15,matched=len(v),expected=len(block),gauge_max=gmax['gauge_in']if gmax else None,gauge_max_end=gmax['end']if gmax else None,radar_at_gauge_max=gmax['radar_in']if gmax else None,radar_max=rmax['radar_in']if rmax else None,gauge_at_radar_max=rmax['gauge_in']if rmax else None,radar_max_end=rmax['end']if rmax else None))
write('gauge-intervals.csv',guagerows);write('gauge-summary.csv',gaugesummary);write('reports.csv',reports)
# Historical field validated severity. Hermits phases reproject to common UTM; conflicting classes are unknown.
for city,k in [('grizzly','grizzly-20210730'),('hermits','hermits-20220803')]:
 c=next(c for c in cases if c['id']==k);o,p2,gt,meta,m=case_data[k]
 verify(R/(city+'-basins'));verify(R/(city+'-sbs.zip'))
 files=sorted(R.glob(city+'-*.tif'));assert len(files)==(1 if city=='grizzly'else 3)
 ds=[gdal.Open(str(p))for p in files];d=ds[0]
 if city=='hermits':
  s=sr(26913);# transform frozen domain into same projected tiling
  pts=[osr.CoordinateTransformation(WGS,s).TransformPoint(x,y)for x in [c['box'][0],c['box'][2]]for y in [c['box'][1],c['box'][3]]]
  bounds=[math.floor(min(v[0]for v in pts)/30)*30-300,math.floor(min(v[1]for v in pts)/30)*30-300,math.ceil(max(v[0]for v in pts)/30)*30+300,math.ceil(max(v[1]for v in pts)/30)*30+300]
  zz=[gdal.Warp('',v,format='MEM',dstSRS='EPSG:26913',outputBounds=bounds,xRes=30,yRes=30,resampleAlg='near',dstNodata=0)for v in ds];arr=np.stack([z.ReadAsArray()for z in zz]);good=np.isin(arr,[1,2,3,4]);mn=np.min(np.where(good,arr,99),axis=0);mx=np.max(np.where(good,arr,0),axis=0);cl=np.where((mn==mx)&(mx>0),mx,0);d=gdal.GetDriverByName('MEM').Create('',zz[0].RasterXSize,zz[0].RasterYSize,1,gdal.GDT_Byte);d.SetGeoTransform(zz[0].GetGeoTransform());d.SetProjection(zz[0].GetProjection());d.GetRasterBand(1).WriteArray(cl);print(city,'phase conflict pixels',int(((mn!=mx)&good.any(axis=0)).sum()),flush=True)
 fs=read(R/(city+'-basins'))['features'];out=[]
 for f in fs:
  p=f['properties'];g=f['geometry'];sid=str(p['OBJECTID'])
  if not inside(g,c['box']):continue
  w,a=projectmask(g,d,3)
  if w is None:continue
  cov=float(w[np.isin(a,[1,2,3,4])].sum()*100);mh=float(w[np.isin(a,[3,4])].sum()*100) if cov>=90 else None
  area=b.geodarea(g);q=b.weights(g,gt,p2.shape,50);bf=b.rowmean(p2,q);rr=dict(fire=city,site=sid,area_mi2=area,coverage_pct=round(cov,3),moderate_high_pct=round(mh,3)if mh is not None else None,scenario=p['BP_Legend'],version=p['version'])
  firestat.append(rr);out.append(dict(type='Feature',geometry=json.loads(geom(g).SimplifyPreserveTopology(.00005).ExportToJson()),properties=rr))
  for n in [1,2,4,12]:
   v=[(b.rowmean(o[j-n:j].sum(axis=0),q)[0],j)for j in range(n,25)];peak=max((v for v in v if v[0]is not None),default=(None,None));fire_rain.append(dict(case=k,site=sid,duration_min=n*15,peak_in=peak[0],peak_end=iso(utc(c['start'])+peak[1]*H/4)if peak[1]else None,pass2_in=bf[0],pass2_cov=bf[1]))
 firegeo[city]=dict(type='FeatureCollection',features=out);print(city,'basins',len(out),'severity90',sum(f['properties']['moderate_high_pct'] is not None for f in out),flush=True)
 geo=O/(city+'-basins.geojson');geo.write_text(json.dumps(firegeo[city],separators=(',',':'))+'\n')
 # geo raster standalone file for reproducible map
 gdal.Translate(str(O/(city+'-severity.tif')),d)
write('fire-ground.csv',firestat);write('fire-rain.csv',fire_rain)
# MS static and newly eligible Kerr basins.
kerr=cases[-1];o,p2,gt,meta,pm=case_data[kerr['id']];prior,pg,_=tile(kerr,'prior');nxt,ng,_=tile(kerr,'next6');assert np.array_equal(pg,gt)and np.array_equal(ng,gt)
x,dx,_,y,_,dy=gt;ny,nx=p2.shape;X,Y=np.meshgrid(x+(np.arange(nx)+.5)*dx,y+(np.arange(ny)+.5)*dy);hr=b.newmodel(kerr,'hrrr',X,Y);ff,refs,fc,receipt=b.newffg(kerr,X,Y);assert receipt is None
start=utc(kerr['start']);end=utc(kerr['end']);flow=clean_usgs(kerr['id'],'00060');stage=clean_usgs(kerr['id'],'00065');st=[];forecast=[];series=[];eligible=[];ex=[]
for f in read(R/'kerr-basins.geojson')['features']:
 s=f['properties'];g=f['geometry'];sid=s['id'];ar=b.geodarea(g)
 if not inside(g,kerr['box'])or abs(ar/s['area']-1)>.15:ex.append(dict(site=sid,reason='extent/area mismatch',geometry_area=ar,metadata_area=s['area']));continue
 verify(R/('basin-'+sid));eligible.append(f)
 w=b.weights(g,gt,p2.shape,80);r=dict(site=sid,name=s['name'],area_mi2=s['area'],cohort=s['cohort'],prior_in=b.rowmean(prior,w)[0],pass2_in=b.rowmean(p2,w)[0],following_in=b.rowmean(nxt,w)[0])
 for n in (1,2,4,12):
  z=[(b.rowmean(o[j-n:j].sum(axis=0),w)[0],j)for j in range(n,25)];pk=max((z for z in z if z[0] is not None),default=(None,None));r[f'peak_{15*n}m_in']=pk[0];r[f'peak_{15*n}m_end']=iso(start+pk[1]*H/4)if pk[1]else None
 for code,ss in [('00060',flow),('00065',stage)]:
  vs=ss.get(sid,{});assert all(v['unit_of_measure']==('ft^3/s'if code=='00060'else'ft') for vv in vs.values()for v in vv)
  for t,vv in sorted(vs.items()):
   for v in vv:series.append(dict(site=sid,code=code,time=iso(t),value=v['value'],approval=v['approval_status'],qualifiers=';'.join(v['qualifier']or []),eligible=allowed([v],code) is not None and len(vv)==1))
  clean={t:v for t,vv in vs.items()if (v:=allowed(vv,code))is not None}
  for label,lo,hi in [('shift',start,end),('next6',end,end+6*H)]:
   v=[(v,t)for t,v in clean.items()if lo<t<=hi];pk=max(v,default=(None,None));r[f'{code}_{label}_peak']=pk[0];r[f'{code}_{label}_peak_utc']=iso(pk[1])if pk[1]else None;r[f'{code}_{label}_n']=len(v)
  r[f'{code}_baseline']=clean.get(start);r[f'{code}_excluded']=len(vs)-len(clean)
  # Document excluded approved estimates and special qualifiers separately; never use to compute primary rises.
  for label,lo,hi in [('shift',start,end),('next6',end,end+6*H)]:
   xx=[(float(v['value']),t,';'.join(v['qualifier']or []))for t,vv in vs.items() if lo<t<=hi and len(vv)==1 for v in vv if v['approval_status']=='Approved' and v['value'] is not None and math.isfinite(float(v['value'])) and 'DAYUNKNOWN' not in (v['qualifier']or [])]
   pk=max(xx,default=(None,None,None));r[f'{code}_{label}_all_approved_peak']=pk[0];r[f'{code}_{label}_all_approved_peak_utc']=iso(pk[1])if pk[1]else None;r[f'{code}_{label}_all_approved_qual']=pk[2]

  if code=='00060':
   for n in [30,60]:
    z=[(v-clean[t-timedelta(minutes=n)],t)for t,v in clean.items()if start+timedelta(minutes=n)<=t<=end and all(t-timedelta(minutes=i) in clean for i in range(0,n+1,15))]
    pk=max(z,default=(None,None));r[f'peak_{n}m_rise_cfs_mi2']=max(pk[0],0)/s['area'] if pk[0] is not None else None;r[f'peak_{n}m_rise_end']=iso(pk[1])if pk[1] else None;r[f'valid_{n}m_pairs']=len(z)
 st.append(r)
 for n in [1,3,6]:
  for e in range(n,7):
   off=e-n;q=hr[0][off:e].sum(axis=0);mask=hr[1][off:e].all(axis=0);guid=ff[n];ob=o[4*off:4*e].sum(axis=0);common=mask&np.isfinite(ob);nom=common&np.isfinite(guid);pub=iso(max([hr[2][0]]+hr[2][off:e+1]));a,cv=b.rowmean(q,w,common);v,_=b.rowmean(ob,w,common);qf,ncov=b.rowmean(q,w,nom);fg,_=b.rowmean(guid,w,nom);rr,_=b.rowmean(ob,w,nom)
   z=dict(site=sid,duration=n,end_hour=e,from_utc=iso(start+off*H),to_utc=iso(start+e*H),hrrr_archive=pub,ffg_ref=refs[n],ffg_archive=fc,hrrr_in=a,radar_in=v,common_cov=cv,hrrr_nominal=qf,radar_nominal=rr,ffg_in=fg,nominal_cov=ncov,surplus=qf-fg if qf is not None and fg is not None else None)
   if n==6:z['pass2_on_common']=b.rowmean(p2,w,mask&np.isfinite(p2))[0]
   forecast.append(z)
write('kerr-response.csv',st);write('kerr-forecast.csv',forecast);write('kerr-flow-stage.csv',series);write('kerr-exclusions.csv',ex)
q=hr[0].sum(axis=0);ok=hr[1].all(axis=0);np.savez_compressed(O/'kerr-maps.npz',qpf=np.where(ok,q,np.nan),ffg=ff[6],surplus=np.where(ok,q-ff[6],np.nan),pass2=p2,following=nxt,prior=prior,transform=gt)
(O/'kerr-eligible.geojson').write_text(json.dumps(dict(type='FeatureCollection',features=eligible),separators=(',',':'))+'\n')
print('kerr',len(eligible),'flow/rain records',len(series),len(forecast),flush=True)
# Recovered static fields: project native NLCD and slope, never replace missing with zero.
ground=[]
for city,gfs in [('ms',read(ROOT/'phase4/publish/ms-basins.geojson')['features']),('kerr',eligible)]:
 z=np.load(R/(city+'-slope.npz'));a=z['data'];gt=z['transform']
 for f in gfs:
  s=f['properties'];g=f['geometry'];sid=s['id'];w=b.weights(g,gt,a.shape,80);sl,sc=b.rowmean(np.where(a>=0,a*100,np.nan),w)
  ip,ic=None,0;p=R/(sid+'-imperv.tif');lp=R/(sid+'-land.tif')
  if p.exists()and lp.exists():
   verify(p);verify(lp);d=gdal.Open(str(p));l=gdal.Open(str(lp));assert np.allclose(d.GetGeoTransform(),l.GetGeoTransform(),atol=.01,rtol=0);w,aa=projectmask(g,d,3);w2,ll=projectmask(g,l,3)
   if w is not None and w2 is not None and w.shape==w2.shape and np.allclose(w,w2):
    known=np.isin(ll,[11,12,21,22,23,24,31,41,42,43,52,71,81,82,90,95]);land=known&(ll!=11)
    if w[known].sum()>=.9 and w[land].sum()>=.25:ip,ic=b.rowmean(np.where((aa>=0)&(aa<=100),aa,np.nan),w*land/w[land].sum())
  soil,soc=None,0
  if city=='kerr'and (R/'kerr-20250704-soil.tif').exists():
   p=R/'kerr-20250704-soil.tif';m=read(R/'kerr-20250704-soil.json');assert sha(p)==m['crop_sha256']and utc(m['timeCreated'])<=start;d=gdal.Open(str(p));w,a0=projectmask(g,d,10)
   if w is not None:soil,soc=b.rowmean(np.where((a0>=0)&(a0<=1000),a0*.1,np.nan),w)
  ground.append(dict(region=city,site=sid,imperv_pct=ip,imperv_cov=ic,slope_pct=sl,slope_cov=sc,nwm_soil_pct=soil,nwm_soil_cov=soc))
write('ground.csv',ground)
