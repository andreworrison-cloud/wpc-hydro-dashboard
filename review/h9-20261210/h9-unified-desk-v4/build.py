"""Unified H9 research desk. All inputs retrospective; no synthetic receipts."""
from pathlib import Path
import sys,json,csv,hashlib,math,collections
from datetime import datetime,timedelta,timezone
from email.utils import parsedate_to_datetime
import numpy as np
from osgeo import gdal,ogr,osr
P=Path(__file__).resolve().parent;ROOT=P.parent;R=P/'raw';O=P/'publish';PH=ROOT/'phase4';NX=ROOT/'next'
sys.path.insert(0,str(PH))
import acquire as ac
sys.path.insert(0,str(NX))
import importlib.util
spec=importlib.util.spec_from_file_location('v3build',NX/'build.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
# Running as __main__, imported build is next/build.py.
assert Path(b.__file__).parent==NX
read=b.read;sha=b.sha;utc=b.utc;iso=b.iso;H=b.H
D=read(NX/'data.json');D['schema']='h9-desk-v4'
def rows(p):return list(csv.DictReader(p.open()))
def fnum(x):return float(x) if x not in ('',None) else None
def verify(p,meta=None):
 m=read(meta or p.with_suffix(p.suffix+'.json'));assert sha(p)==m['sha256'];return m
def sg(f):return ogr.CreateGeometryFromJson(json.dumps(f['geometry']))
def gj(g):return json.loads(g.ExportToJson())
def sr(epsg):s=osr.SpatialReference();s.ImportFromEPSG(epsg);s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);return s
WGS=sr(4326);UTM=sr(6340)
def transform(g,src,dst):
 z=g.Clone();src=src.Clone();dst=dst.Clone();src.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);dst.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);z.Transform(osr.CoordinateTransformation(src,dst));return z
def projectmask(geom,d,factor=3):
 g=transform(sg({'geometry':geom}),WGS,d.GetSpatialRef());x,dx,_,y,_,dy=d.GetGeoTransform();w,e,s,n=g.GetEnvelope();i0=math.floor((w-x)/dx);i1=math.ceil((e-x)/dx);j0=math.floor((n-y)/dy);j1=math.ceil((s-y)/dy)
 # raster window may extend beyond mapped area; retain uncovered denominator.
 if i1<=i0 or j1<=j0:return None,None
 mem=gdal.GetDriverByName('MEM').Create('',(i1-i0)*factor,(j1-j0)*factor,1,gdal.GDT_Byte);mem.SetGeoTransform((x+i0*dx,dx/factor,0,y+j0*dy,0,dy/factor));mem.SetProjection(d.GetProjection());ds=ogr.GetDriverByName('Memory').CreateDataSource('');l=ds.CreateLayer('g',d.GetSpatialRef(),g.GetGeometryType());f=ogr.Feature(l.GetLayerDefn());f.SetGeometry(g);l.CreateFeature(f);gdal.RasterizeLayer(mem,[1],l,burn_values=[1]);w=mem.ReadAsArray().reshape(j1-j0,factor,i1-i0,factor).mean(axis=(1,3))
 if not w.sum():return None,None
 w/=w.sum();a=np.full(w.shape,np.nan);i=max(0,i0);j=max(0,j0);ii=min(d.RasterXSize,i1);jj=min(d.RasterYSize,j1)
 if ii>i and jj>j:a[j-j0:jj-j0,i-i0:ii-i0]=d.GetRasterBand(1).ReadAsArray(i,j,ii-i,jj-j)
 return w,a
def static(geom,k):
 d=baer[k];w,a=projectmask(geom,d,5)
 if w is None:cov=0;cl=[None]*4;mh=None
 else:
  ok=np.isin(a,[1,2,3,4]);cov=float(w[ok].sum()*100);cl=[round(float(w[a==i].sum()*100),3)for i in range(1,5)];mh=round(cl[2]+cl[3],3)if cov>=90 else None
 i,l=nlcd[k];w1,aa=projectmask(geom,i,3);w2,ll=projectmask(geom,l,3)
 ip=ic=None
 if w1 is not None and w2 is not None and w1.shape==w2.shape and np.allclose(w1,w2):
  known=np.isin(ll,[11,12,21,22,23,24,31,41,42,43,52,71,81,82,90,95]);land=known&(ll!=11)
  if w1[known].sum()>=.9 and w1[land].sum()>=.25:ip,ic=b.rowmean(np.where((aa>=0)&(aa<=100),aa,np.nan),w1*land/w1[land].sum())
 slw=b.weights(geom,slopegt,slope.shape,80);sl,sc=b.rowmean(np.where(slope>=0,slope*100,np.nan),slw)
 return dict(sbs=mh,sbsCoverage=round(cov,3),sbsFractions=cl,imperv=ip,impervCoverage=ic or 0,slope=sl,slopeCoverage=sc)
def display(g):return gj(g.SimplifyPreserveTopology(.000035))
def site(g,id,name,**p):
 pt=g.PointOnSurface();return dict(id=id,name=name,point=[pt.GetX(),pt.GetY()],area=b.geodarea(gj(g)),cohort='fire',geometry=display(g),**p)
baer={};nlcd={};sbsmeta={};orig={};sec={};regions={};full={};staticrows=[]
with np.load(NX/'raw/la-20261201/slope.npz')as z:slope=np.pad(z['data'].astype(float),((0,0),(0,12)),constant_values=np.nan);slopegt=z['transform']
for k,tag,prefix in [('eat2025','eat','eaton'),('pal2025','pal','palisades'),('brd2024','brd','bridge')]:
 import zipfile,re
 zip=R/(tag+'-sbs.zip');verify(zip);z=zipfile.ZipFile(zip);fn=next(n for n in z.namelist()if n.endswith('.tif'));assert (R/fn).read_bytes()==z.read(fn)
 md=z.read(next(n for n in z.namelist()if n.endswith('metadata.txt'))).decode(errors='replace');d=gdal.Open(str(R/fn));baer[k]=d
 sbsmeta[k]=dict(published=re.search(r'Publication Date: (\d{4}-\d{2}-\d{2})',md)[1],image=re.search(r'Post-Fire Imagery Date\s*: (\d{4}-\d{2}-\d{2})',md)[1],resolution=d.GetGeoTransform()[1],source=verify(zip)['url'],sha=sha(zip))
 ip=R/(k+'-imperv.tif');lp=R/(k+'-land.tif');verify(ip);verify(lp);nlcd[k]=(gdal.Open(str(ip)),gdal.Open(str(lp)))
 assert np.allclose(nlcd[k][0].GetGeoTransform(),nlcd[k][1].GetGeoTransform(),atol=.01,rtol=0)
 p=PH/'raw'/(k+'-layer2');verify(p);orig[k]={f['properties']['OBJECTID']:f for f in read(p)['features']}
q=PH/'publish/eaton-basin-reference.geojson'
for f in read(q)['features']:
 p=f['properties'];assert p['matched_geometry_and_category'];sec[p['official_object']]=p
labels={'eat2025':'Eaton','pal2025':'Palisades','brd2024':'Bridge'}
for k in orig:
 ss=[];full[k]={}
 for oid,f in orig[k].items():
  g=sg(f);p=f['properties'];s=static(f['geometry'],k);ref=sec.get(oid,{});sid='PF-'+str(oid);s.update(id=sid,fire=k,sbsMeta=sbsmeta[k],scenario=p['BP_Legend'],scenarioRate={'eat2025':40,'pal2025':24,'brd2024':34}[k],version=p['version'],assessment=iso(datetime.fromtimestamp(p['assessment_date']/1000,timezone.utc)),i15=ref.get('secondary_I15_50_mm_h'),i30=ref.get('secondary_I30_50_mm_h'),segment=ref.get('segment'))
  s.pop('id');x=site(g,sid,labels[k]+' · '+str(ref.get('segment',oid)),**s,postfire='USGS historical scenario; historical BAER severity. Secondary numerical I50 only where corroborated.');ss.append(x);full[k][sid]=f['geometry'];staticrows.append({a:v for a,v in x.items()if a not in ('geometry','point','sbsMeta','postfire','sbsFractions')})
 env=[sg(f).GetEnvelope()for f in orig[k].values()];box=[min(e[0]for e in env)-.015,min(e[2]for e in env)-.015,max(e[1]for e in env)+.015,max(e[3]for e in env)+.015];regions[k]=dict(name=labels[k]+' · postfire basins',box=box,sites=ss,postfire=True)
 print(k,len(ss),'severity90',sum(s['sbs']is not None for s in ss),flush=True)
# Measured sediment belongs to grouped modified study polygon, not each component.
ds=ogr.Open(str(R/'USGS_Eaton_Basin_Modified_6340.shp'));l=ds.GetLayer();groups=collections.defaultdict(list);thresholdcheck=[]
secBySeg={int(r['segment']):r for r in sec.values()}
for f in l:
 v=f.items();i=int(v['Segment_ID']);p=secBySeg[i]
 assert abs(v['I15_50']-p['secondary_I15_50_mm_h'])<1e-8 and abs(v['I30_50']-p['secondary_I30_50_mm_h'])<1e-8
 g=f.GetGeometryRef().Clone();og=transform(sg(orig['eat2025'][p['official_object']]),WGS,UTM)
 inter=g.Intersection(og).GetArea();iou=inter/(g.GetArea()+og.GetArea()-inter)
 thresholdcheck.append(dict(segment=i,official_object=p['official_object'],study_db_id=v['DB_ID'],iou=round(iou,6),I15_50=v['I15_50'],I30_50=v['I30_50']))
 if v['DB_ID'] is not None:groups[v['DB_ID']].append((i,g))
b.save=lambda name,rs:write(name,rs)
def write(name,rs):
 if not rs:return
 with (O/name).open('w')as f:
  w=csv.DictWriter(f,list(dict.fromkeys(k for r in rs for k in r)),lineterminator='\n');w.writeheader();w.writerows(rs)
write('study-segment-crosswalk.csv',thresholdcheck)
study=[];full['study']={};joins=[]
for r in rows(PH/'publish/eaton-20250213-lidar.csv'):
 id=int(r['study_drainage_id']);members=groups[id];g=members[0][1].Clone()
 for i,z in members[1:]:g=g.Union(z)
 ar=g.GetArea()/1e6;rel=ar/float(r['area_km2'])-1;assert abs(rel)<.15
 geo=transform(g,UTM,WGS);sid='DB-'+str(id);p=static(gj(geo),'eat2025');single=len(members)==1;pr=secBySeg[members[0][0]] if single else None
 # Do not assign threshold to any modified geometry, even single segment. Show references of original assessment separately.
 s=site(geo,sid,r['name'],**p,sbsMeta=sbsmeta['eat2025'],study=True,fire='eat2025',i15=None,i30=None,segment=None,postfire='Modified study catchment; no transfer of segment threshold.',studySegments=[i for i,z in members],studyArea=float(r['area_km2']),volume=fnum(r['storm_deposited_m3']),volumeUncertainty=fnum(r['volume_uncertainty_m3']),discrepancy=fnum(r['reported_minus_component_sum_m3']))
 full['study'][sid]=gj(geo);study.append(s);joins.append(dict(study_id=id,name=r['name'],segments=';'.join(map(str,s['studySegments'])),modified_area_km2=ar,reported_area_km2=s['studyArea'],area_difference_pct=rel*100,reported_volume_m3=s['volume'],component_discrepancy_m3=s['discrepancy']))
assert len(study)==25;regions['study']=dict(name='Eaton · measured sediment catchments',box=regions['eat2025']['box'],sites=study,study=True,postfire=True);write('study-outcome-crosswalk.csv',joins);write('fire-ground.csv',staticrows)
# Load prior source bytes / numerical forecast groups, with same validated methods.
def obs(home,c):
 a=[];gt=None;meta=[]
 for name in [f'q{j:02}'for j in range(1,25)]+['pass2']:
  d=np.load(home/(name+'.npz'));m=json.loads(d['meta'].item());assert sha(home/(name+'.gz'))==m['sha256'];assert utc(m['valid'])==utc(c['start'])+(6*H if name=='pass2'else int(name[1:])*H/4);assert m['product']==('MultiSensor_QPE_06H_Pass2'if name=='pass2'else 'RadarOnly_QPE_15M')
  if gt is None:gt=d['transform']
  assert np.array_equal(gt,d['transform']);a.append(d['mm']/25.4);meta.append(m)
 return np.array(a[:-1]),a[-1],gt,meta
la=next(c for c in D['cases']if c['id']=='la-20261201');lac=read(NX/'publish/frozen.json')[0];assert lac['id']==la['id']
# Widen LA crop east to include entire Bridge assessment, from verified full MRMS bytes.
o,p2,gt,meta=obs(NX/'raw/la-20261201',lac)
a=[]
for j,name in enumerate([f'q{i:02}'for i in range(1,25)]+['pass2']):
 d=gdal.Open('/vsigzip/'+str(NX/'raw/la-20261201'/(name+'.gz')));band=d.GetRasterBand(1);w0,r0,w,h=meta[j]['window'];z=band.ReadAsArray(w0,r0,w+10,h).astype(float);z[(z<0)|~np.isfinite(z)|(z==band.GetNoDataValue())]=np.nan;a.append(z/25.4)
o=np.stack(a[:-1]);p2=a[-1];b.R=NX/'raw';ny,nx=p2.shape;x,dx,_,y,_,dy=gt;X,Y=np.meshgrid(x+(np.arange(nx)+.5)*dx,y+(np.arange(ny)+.5)*dy);h=b.newmodel(lac,'hrrr',X,Y);r=b.newmodel(lac,'rrfs',X,Y);g,refs,fc,receipt=b.newffg(lac,X,Y)
def group(rain,pass2,gt,meta,start,reg,c,models=None,original=None):
 ss=regions[reg]['sites'];weights={s['id']:b.weights(full[reg][s['id']],gt,pass2.shape,80)for s in ss};bas={}
 for s in ss:
  w=weights[s['id']];v={str(n):[[None,0]if j<n-1 else b.rowmean(rain[j-n+1:j+1].sum(axis=0),w) for j in range(24)]for n in (1,2,4,12)}
  bas[s['id']]=dict(soil=None,soilCoverage=0,values=v,prior=[None,0],pass2=b.rowmean(pass2,w),flow={},effectiveCells=round(float(1/np.sum(w*w)),2))
 a=dict(id=c['id']+'-'+reg,city=reg,start=c['start'],end=c['end'],kind=c.get('kind','Historical postfire case'),group='postfire',basis=c['basis'],offset=1,quarters=[dict(valid=j['valid'],published=iso(parsedate_to_datetime(j['modified'])),sha=j['sha256'],url=j['url'])for j in meta[:-1]],priorSource={'valid':None,'published':None},soilSource={'valid':None,'created':None},pass2Source=dict(valid=meta[-1]['valid'],published=iso(parsedate_to_datetime(meta[-1]['modified']))),pass2tile=dict(grid=list(gt),shape=list(pass2.shape),image=b.png(pass2,D['palette']['qcuts'],D['palette']['qcolors'])),basins=bas,reports=original['reports']if original else [],gauges=[],forecastGroup=None,rrfsGroup=None,pairedGroup=None)
 if models:
  hr,rr,ff,ref,fc,rec=models
  for mk,fk in [('hrrr','forecastGroup'),('rrfs','rrfsGroup'),('paired','pairedGroup')]:
   src=original[fk];wins={}
   for key,v in src['windows'].items():
    n,e=map(int,key.split('-'));st=e-n;aa=hr[0][st:e].sum(axis=0);bb=rr[0][st:e].sum(axis=0);m1=hr[1][st:e].all(axis=0);m2=rr[1][st:e].all(axis=0);guid=ff[n];nom=m1&m2&np.isfinite(guid);cat=np.where(nom,(aa>guid).astype(int)+2*(bb>guid).astype(int),np.nan);br={}
    if mk=='paired':
     for k,w in weights.items():
      q,cov=b.rowmean(aa,w,m1&m2);z,_=b.rowmean(bb,w,m1&m2);dd,_=b.rowmean(bb-aa,w,m1&m2);_,sc=b.rowmean(guid,w,nom);br[k]=dict(hrrr=q,rrfs=z,delta=dd,coverage=cov,nominal_coverage=sc,fractions=[b.rowmean((cat==j).astype(float),w,nom)[0]for j in range(4)])
    else:
     q,m=(aa,m1)if mk=='hrrr'else(bb,m2);valid=m&np.isfinite(guid)
     for k,w in weights.items():
      qm,qc=b.rowmean(q,w,m);sm,sc=b.rowmean(q-guid,w,valid);fq,_=b.rowmean(guid,w,valid);qp,_=b.rowmean(q,w,valid);fr,_=b.rowmean((q>guid).astype(float),w,valid);br[k]=dict(qpf=qm,qcoverage=qc,qpaired=qp,ffg=fq,surplus=sm,scoverage=sc,fraction_positive=fr)
    wins[key]={**v,'basins':br}
   a[fk]={**src,'windows':wins}
 return a
for k in orig:
 c=group(o,p2,gt,meta,utc(lac['start']),k,{**lac,'kind':'Dec 1 2026 · documented flooding'},None,la)
 gs=b.cgroup(c,[dict(s,geometry=full[k][s['id']])for s in regions[k]['sites']],gt,o,p2,h,r,g,refs,fc,receipt,utc(lac['init']),'old')
 for mk,fk in [('hrrr','forecastGroup'),('rrfs','rrfsGroup'),('paired','pairedGroup')]:c[fk]=gs[mk]
 D['cases'].append(c);print(c['id'],flush=True)
for v in read(P/'frozen.json'):
 oo,pp,gg,mm=obs(R/v['id'],v)
 for k in ('eat2025','study'):
  c=group(oo,pp,gg,mm,utc(v['start']),k,v);c['kind']='Feb 13 · measured sediment (storm-integrated)' if '20250213'in v['id']else 'Jan 26 · minor storm comparison';D['cases'].append(c);print(c['id'],flush=True)
# Add MS previously frozen results from original byte inputs, use same exact v3 cgroup.
b.R=PH/'raw';f=read(PH/'publish/ms-basins.geojson')['features'];ms=[]
for s in f:
 p=s['properties'];ms.append(dict(**p,geometry=display(sg(s)),cohort='large',imperv=None,impervCoverage=0,slope=None,slopeCoverage=0,postfire='No verified postfire assignment.'))
regions['ms']=dict(name='Mississippi / Alabama',box=read(PH/'publish/frozen.json')[0]['box'],sites=ms)
for c in read(PH/'publish/frozen.json'):
 oo,pp,gg,mm=obs(PH/'raw'/c['id'],c);x,dx,_,y,_,dy=gg;ny,nx=pp.shape;X,Y=np.meshgrid(x+(np.arange(nx)+.5)*dx,y+(np.arange(ny)+.5)*dy);hh=b.newmodel(c,'hrrr',X,Y);rr=b.newmodel(c,'rrfs',X,Y);ff,ref,fc,rec=b.newffg(c,X,Y)
 full['ms']={s['properties']['id']:s['geometry']for s in f};a=group(oo,pp,gg,mm,utc(c['start']),'ms',c);a['id']=c['id'];a['kind']='Documented flash flood'if '1204'in c['id']else 'Fixed dry comparison';a['reports']=[j for j in rows(PH/'publish/ms-reports.csv')if j['case']==c['id']];a['group']='operational-era research'
 groups=b.cgroup(a,[dict(s,geometry=full['ms'][s['id']])for s in ms],gg,oo,pp,hh,rr,ff,ref,fc,rec,utc(c['init']),'new')
 for mk,fk in [('hrrr','forecastGroup'),('rrfs','rrfsGroup'),('paired','pairedGroup')]:a[fk]=groups[mk]
 for row in rows(PH/'publish/ms-rises.csv'):
  if row['case']==a['id']:a['basins'][row['site']]['flow']=dict(status='provisional',provisionalRise=fnum(row['peak_60m_rise_cfs_mi2']),provisionalRise30=fnum(row['peak_30m_rise_cfs_mi2']),baseline=fnum(row['baseline_cfs']),shiftPeak=fnum(row['shift_peak_cfs']),nextPeak=fnum(row['next6_peak_cfs']))
 D['cases'].append(a);print(a['id'],flush=True)
# Historical gauge evidence only, no original receipts.
gs=rows(PH/'publish/cdec-intervals.csv');join=rows(PH/'publish/cdec-basin-join.csv')
for c in D['cases']:
 if not c['id'].startswith('la-20261201-'):continue
 for j in join:
  if j['fire']!=c['city']:continue
  sid='PF-'+j['official_object'];c['postGauges']=[dict(station=j['station'],site=sid,duration=int(a['duration_m']),start=a['from_utc'],end=a['end_utc'],gauge=fnum(a['gauge_in']),radar=fnum(a['radar_point_in']),lon=float(a['lon']),lat=float(a['lat']),gap=fnum(a['largest_counter_gap_m']))for a in gs if a['station']==j['station']]
# Independent historical cases summary on modified geometry, do not transfer thresholds.
summary=[];forig=[]
for c in D['cases']:
 if c['city'] not in ('study','eat2025','pal2025','brd2024'):continue
 for s in regions[c['city']]['sites']:
  q=c['basins'][s['id']];row=dict(case=c['id'],site=s['id'],name=s['name'],pass2_in=q['pass2'][0],pass2_cov=q['pass2'][1],effective_cells=q['effectiveCells'])
  for n in (1,2,4,12):
   z=[(v[0],i)for i,v in enumerate(q['values'][str(n)])if v[0]is not None];p=max(z,default=(None,None));row[f'peak_{n*15}m_in']=p[0];row[f'peak_{n*15}m_end']=c['quarters'][p[1]]['valid']if p[1]is not None else None
  if c['city']=='study':
   row.update(study_id=s['id'],sediment_m3=s['volume']if '20250213'in c['id']else None,volume_discrepancy_m3=s['discrepancy']if '20250213'in c['id']else None);summary.append(row)
  else:forig.append(row)
write('study-rain.csv',summary);write('fire-rain.csv',forig)
soilrows=[]
for c in D['cases']:
 if c['city'] not in full:continue
 key='la-20261201' if c['id'].startswith('la-20261201-') else c['id'].rsplit('-',1)[0] if c['id'].startswith('eaton-') else c['id']
 p=R/(key+'-soil.tif');m=read(R/(key+'-soil.json'));assert sha(p)==m['crop_sha256'] and utc(m['timeCreated'])<=utc(c['start']) and utc(m['valid'])==utc(c['start'])-2*H
 d=gdal.Open(str(p));c['soilSource']=dict(valid=m['valid'],created=m['timeCreated'],sha=m['sha256'],crop_sha=m['crop_sha256'],url=m['url'])
 for sid,geom in full[c['city']].items():
  w,a=projectmask(geom,d,10);v,cov=b.rowmean(np.where((a>=0)&(a<=1000),a*.1,np.nan),w) if w is not None else (None,0)
  c['basins'][sid].update(soil=v,soilCoverage=cov)
  soilrows.append(dict(case=c['id'],site=sid,soil_pct=v,coverage_pct=cov,valid=m['valid'],created=m['timeCreated'],raw_sha256=m['sha256']))
write('soil-basin.csv',soilrows)
D['regions'].update(regions);D['default']='la-20261201-eat2025' 
# remove preceding assignment if notes is not dict
(O/'data.json').write_text(json.dumps(D,separators=(',',':'),allow_nan=False)+'\n')
print('TOTAL',len(D['cases']),len(D['regions']),sum(len(r['sites'])for r in D['regions'].values()),flush=True)
