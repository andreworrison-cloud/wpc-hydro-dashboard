from pathlib import Path
import json,csv,hashlib,datetime
from email.utils import parsedate_to_datetime
import numpy as np
from osgeo import gdal,osr
P=Path(__file__).resolve().parent;B=P.parent;R=P/'raw';O=P/'out';s={'__file__':str(B/'transfer11/replay.py')};st=(B/'transfer11/replay.py').read_text();exec(st[:st.index('rows=[];clocks=[];ffgs=[]')],s);dt,sha,read,mean=s['dt'],s['sha'],s['read'],s['mean'];H=s['H'];v=s['v'];sample=s['sample'];C=read(P/'frozen.json')['cases'];G=read(P/'geometry.json')['features'];rows=[];grids={}
def safe_sample(d,X,Y):
 src=osr.SpatialReference();src.ImportFromEPSG(4326);src.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);dst=d.GetSpatialRef();dst.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);tx=osr.CoordinateTransformation(src,dst);p=np.array(tx.TransformPoints(np.column_stack([X.ravel(),Y.ravel()])));gg=d.GetGeoTransform();ix=np.floor((p[:,0]-gg[0])/gg[1]).astype(int);iy=np.floor((p[:,1]-gg[3])/gg[5]).astype(int);ok=(ix>=0)&(ix<d.RasterXSize)&(iy>=0)&(iy<d.RasterYSize);out=np.full(len(ix),np.nan);a=d.GetRasterBand(1).ReadAsArray();out[ok]=a[iy[ok],ix[ok]];return out.reshape(X.shape)
for c in C:
 k=c['id'];t=dt(c['decision']);p=R/(k+'-soil.tif');j=read(R/(k+'-soil.json'));assert sha(p)==j['crop_sha256'] and dt(j['valid'])==t-6*H and dt(j['timeCreated'])<=dt(c['start']);d=gdal.Open(str(p));
 for f in G:
  a=f['properties'];
  if a['region']!=c['region']:continue
  w,z=v['projectmask'](f['geometry'],d,10);val,cov=mean(np.where((z>=0)&(z<=1000),z*.1,np.nan),w);rows.append(dict(case=k,site=a['id'],soil_top_saturation_pct=val,coverage_pct=cov,source_valid=j['valid'],source_created=j['timeCreated'],source_generation=j['generation'],source_sha256=j['sha256'],crop_sha256=j['crop_sha256'],actual_receipt=None))
 with np.load(O/f'{k}-1h.npz')as z:
  gt=z['transform'];shape=z['hrrr'].shape;X,Y=np.meshgrid(gt[0]+gt[1]*(np.arange(shape[1])+.5),gt[3]+gt[5]*(np.arange(shape[0])+.5));ar=safe_sample(d,X,Y);ar=np.where((ar>=0)&(ar<=1000),ar*.1,np.nan)
  imp=gdal.Open(str(R/(c['region']+'-imperv.tif')));i=safe_sample(imp,X,Y);i=np.where((i>=0)&(i<=100),i,np.nan);sl=np.load(R/(c['region']+'-slope.npz'));a=sl['data']*100;g=sl['transform'];ix=np.floor((X-g[0])/g[1]).astype(int);iy=np.floor((Y-g[3])/g[5]).astype(int);ok=(ix>=0)&(ix<a.shape[1])&(iy>=0)&(iy<a.shape[0]);slope=np.full(shape,np.nan);slope[ok]=a[iy[ok],ix[ok]];slope[slope<0]=np.nan
  np.savez_compressed(O/f'{k}-landscape.npz',transform=gt,soil=ar,imperv=i,slope=slope)
# Leave original baseline intact, join landscape in distinct output.
lookup={(x['case'],x['site']):x for x in rows};flow={(x['case'],x['site'],x['horizon']):x for x in csv.DictReader(open(O/'flow-status.csv'))};bas=list(csv.DictReader(open(O/'persistence-basins.csv')));out=[]
for r in bas:
 a=lookup.get((r['case'],r['site']));b=flow.get((r['case'],r['site'],r['horizon']));r.update({key:a[key]if a else None for key in ['soil_top_saturation_pct','coverage_pct','source_valid','source_created']});r.update(flow_status=b['status']if b else 'v11 archive; see v11 status',provisional_inclusive_rise=b['provisional_inclusive_rise']if b else None);out.append(r)
for name,data in [('soil-context.csv',rows),('joined-basins.csv',out)]:
 with open(O/name,'w')as f:
  w=csv.DictWriter(f,list(dict.fromkeys(k for x in data for k in x)),lineterminator='\n');w.writeheader();w.writerows(data)
ffg=[]
for c in C:
 p=R/'source-audit'/(c['id']+'-mirror-ffg.grib2');m=read(p.with_suffix('.grib2.json'));a=dict(case=c['id'],file=p.name,decision=c['decision'],status='gap',archive=m.get('modified'),receipt=None)
 try:
  assert sha(p)==m['sha256'];d=gdal.Open(str(p));ref=[];durations=[]
  for i in range(1,d.RasterCount+1):
   md=d.GetRasterBand(i).GetMetadata();assert md['GRIB_ELEMENT']=='FFLDG' and md['GRIB_UNIT']=='[kg/(m^2)]';r=dt(c['decision'])-6*H;assert int(md['GRIB_REF_TIME'])==int(r.timestamp());durations.append((int(md['GRIB_VALID_TIME'])-int(md['GRIB_REF_TIME']))//3600)
  assert 1 in durations and 3 in durations;assert dt(m['modified'])>dt(c['decision']);a.update(reference=r.isoformat(),durations=durations,status='late archive; no decision-time receipt',delay_hours=(dt(m['modified'])-dt(c['decision'])).total_seconds()/3600,sha256=m['sha256'])
 except Exception as e:a.update(error=repr(e))
 ffg.append(a)
(O/'ffg-mirror-audit.json').write_text(json.dumps(ffg,indent=2)+'\n')
print('soil rows',len(rows),'matched',sum(x['soil_top_saturation_pct'] is not None for x in rows),'mirror',ffg)
