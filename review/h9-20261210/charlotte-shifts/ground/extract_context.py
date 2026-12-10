"""Fixed antecedent ground context, independent of shift outcomes. 
Ordinary run reads bundled crops offline; --fetch recovers the original archive generations.
Dependencies: GDAL netCDF, NumPy, requests. The basin definitions and frozen shift manifest are local research inputs.
"""
import argparse,base64,csv,hashlib,json,math,sys
from datetime import datetime,timedelta,timezone
from pathlib import Path
from urllib.parse import quote
import numpy as np
from osgeo import gdal,ogr,osr
from source_static import get_raw
import requests
gdal.UseExceptions();ogr.UseExceptions();osr.UseExceptions()
sys.dont_write_bytecode=True
D=Path(__file__).resolve().parent
def digest(p):
 with Path(p).open('rb') as fh: return hashlib.file_digest(fh,'sha256').hexdigest()
def writecsv(file,rows):
 with file.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def iso(d):return d.strftime('%Y-%m-%dT%H:%M:%SZ')
def date(s):return datetime.fromisoformat(s.replace('Z','+00:00'))
def meta(valid):
 key=f'nwm.{valid:%Y%m%d}/analysis_assim/nwm.t{valid:%H}z.analysis_assim.land.tm00.conus.nc'
 url='https://storage.googleapis.com/storage/v1/b/national-water-model/o/'+quote(key,safe='')
 r=requests.get(url,timeout=35)
 if r.status_code==404:return dict(metadata_url=url,status='absent')
 r.raise_for_status();j=r.json()
 assert j['name']==key and j['bucket']=='national-water-model'
 return dict(metadata_url=url,status='present',generation=j['generation'],archive_created_utc=j['timeCreated'],archive_updated_utc=j['updated'],md5_base64=j['md5Hash'],size=int(j['size']),etag=j['etag'],url=j['mediaLink'])
def fetch(start,valid,shift_id,geos,cache,old=None):
 rec=None if old and old['status']=='available' else meta(valid)
 if old and old['status']=='available':
  # Pin provenance to the actual immutable historical generation, not the object at a later unversioned URL.
  rec={k:old[k] for k in ('metadata_url','generation','archive_created_utc','archive_updated_utc','md5_base64','size','etag','url')};rec['status']='present'
  assert ('generation='+str(rec['generation'])) in rec['url']
 rec.update(shift_start_utc=iso(start),analysis_valid_utc=iso(valid),shift_id=shift_id)
 if rec['status']=='absent' or date(rec['archive_created_utc'])>start:
  rec['status']=('not_archived_by_start' if rec['status']=='present' else 'absent')
  return rec
 full=cache/'temp-nwm-land.nc'
 try:
  md5=hashlib.md5();sha=hashlib.sha256();n=0
  with requests.get(rec['url'],timeout=(30,180),stream=True) as r:
   r.raise_for_status()
   with full.open('wb') as f:
    for b in r.iter_content(1<<20):f.write(b);md5.update(b);sha.update(b);n+=len(b)
  assert n==rec['size'] and base64.b64encode(md5.digest()).decode()==rec['md5_base64']
  if old:assert sha.hexdigest()==old['sha256_raw']
  ds=gdal.Open(f'NETCDF:"{full}":SOILSAT_TOP');band=ds.GetRasterBand(1);m=ds.GetMetadata()
  assert m['NC_GLOBAL#model_output_valid_time']==valid.strftime('%Y-%m-%d_%H:%M:%S')
  assert 'analysis' in m['NC_GLOBAL#model_configuration'] and ds.RasterCount==1
  assert abs(band.GetScale()-.001)<1e-9 and band.GetOffset()==0 and band.GetUnitType()=='1'
  assert int(band.GetMetadata()['NETCDF_DIM_time'])*60==int(valid.timestamp())
  assert ds.GetSpatialRef().IsProjected() and np.allclose([ds.GetGeoTransform()[1],ds.GetGeoTransform()[5]],[1000,-1000],atol=.01)
  win=window(ds,geos);arr=band.ReadAsArray(*win);ok=(arr>=0)&(arr<=1000);crop=D/'fields'/f'{shift_id}.tif'
  saveout(crop,ds,win,np.where(ok,arr,-9999),gdal.GDT_Int16,-9999,'permille')
  rec.update(status='available',nwm_version=m['NC_GLOBAL#NWM_version_number'],model_configuration=m['NC_GLOBAL#model_configuration'],model_init=m.get('NC_GLOBAL#model_initialization_time'),array_definition=band.GetMetadata().get('long_name'),crop_window=win,sha256_crop=digest(crop),sha256_raw=sha.hexdigest())
  ds=band=None
 finally:full.unlink(missing_ok=True)
 return rec
def crs(code):
 s=osr.SpatialReference();s.ImportFromEPSG(code);s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);return s
wgs=crs(4326)
def geometry(f,ds):
 g=ogr.CreateGeometryFromJson(json.dumps(f['geometry']));s=ds.GetSpatialRef();s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);g.Transform(osr.CoordinateTransformation(wgs,s));return g
def window(ds,geo):
 ex=[geometry(f,ds).GetEnvelope() for f in geo];gt=ds.GetGeoTransform();x,dx,_,y,_,dy=gt
 assert dx>0 and dy<0 and gt[2]==gt[4]==0
 c0=math.floor((min(v[0] for v in ex)-x)/dx);c1=math.ceil((max(v[1] for v in ex)-x)/dx)
 r0=math.floor((max(v[3] for v in ex)-y)/dy);r1=math.ceil((min(v[2] for v in ex)-y)/dy)
 assert c0>=0 and r0>=0 and c1<=ds.RasterXSize and r1<=ds.RasterYSize
 return c0,r0,c1-c0,r1-r0
def saveout(path,ds,win,ar,dtype,missing,unit):
 c,r,w,h=win
 x,dx,_,y,_,dy=ds.GetGeoTransform()
 z=gdal.GetDriverByName('GTiff').Create(str(path),w,h,1,dtype,options=['COMPRESS=DEFLATE','TILED=YES'])
 z.SetGeoTransform([x+dx*c,dx,0,y+dy*r,0,dy]);z.SetProjection(ds.GetProjection());b=z.GetRasterBand(1);b.SetNoDataValue(missing);b.SetUnitType(unit);b.WriteArray(ar);z.FlushCache();b=z=None
def summarize(ds,feature,n,divisor,hi):
 c,r,w,h=window(ds,[feature]);gt=ds.GetGeoTransform(); x,dx,_,y,_,dy=gt
 v=ds.GetRasterBand(1).ReadAsArray(c,r,w,h).astype(float)
 mem=ogr.GetDriverByName('Memory').CreateDataSource('m');g=geometry(feature,ds)
 ly=mem.CreateLayer('basin',srs=ds.GetSpatialRef(),geom_type=g.GetGeometryType()); ft=ogr.Feature(ly.GetLayerDefn());ft.SetGeometry(g);ly.CreateFeature(ft)
 z=gdal.GetDriverByName('MEM').Create('',w*n,h*n,1,gdal.GDT_Byte)
 z.SetProjection(ds.GetProjection());z.SetGeoTransform([x+c*dx,dx/n,0,y+r*dy,0,dy/n]);gdal.RasterizeLayer(z,[1],ly,burn_values=[1]);wt=z.ReadAsArray().reshape(h,n,w,n).mean(axis=(1,3))
 if ds.GetSpatialRef().IsGeographic():wt*=np.cos(np.deg2rad((y+(r+.5+np.arange(h))*dy)[:,None]))
 ok=(v>=0)&(v<=hi)&(wt>0);coverage=wt[ok].sum()/wt.sum()*100;return (round(float(np.average(v[ok],weights=wt[ok])/divisor),3) if coverage>=50 else None,round(float(coverage),2))
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--fetch',action='store_true');ap.add_argument('--cache',type=Path,default=Path('/tmp/clt-pilot-soils'));args=ap.parse_args()
 (D/'fields').mkdir(exist_ok=True);args.cache.mkdir(exist_ok=True,parents=True);shifts=D.parent/'cohort'/'shifts.csv';polys=D.parent/'basins'/'basins.geojson'
 geos=json.loads(polys.read_text())['features'];sites=[f['properties']['site'] for f in geos];assert len(sites)==len(set(sites)) and len(sites)>1
 prev=json.loads((D/'sources.json').read_text()) if (D/'sources.json').exists() else {};recs={};out=[];diff=[];idiff=[]
 if prev:assert prev['shifts_sha256']==digest(shifts) and prev['basins_sha256']==digest(polys)
 staticpath=D/'impervious-2019-pct.tif'
 if args.fetch:
  raw,irec=get_raw(args.cache,prev.get('static'));ds=gdal.Open(str(raw));win=window(ds,geos);arr=ds.GetRasterBand(1).ReadAsArray(*win);saveout(staticpath,ds,win,np.where((arr>=0)&(arr<=100),arr,255),gdal.GDT_Byte,255,'percent');ds=None
  irec.update(sha256_crop=digest(staticpath),crop_window=list(win),product='legacy 2019 NLCD percent developed imperviousness',crs='EPSG:5070',resolution_m=30)
 else:irec=prev['static']
 assert irec['sha256_crop']==digest(staticpath)
 static_ds=gdal.Open(str(staticpath));imp={}
 for f in geos:
  site=f['properties']['site'];imp[site]=summarize(static_ds,f,4,1,100);small,cv=summarize(static_ds,f,2,1,100);idiff.append(abs(imp[site][0]-small))
 with shifts.open() as f:cohort=list(csv.DictReader(f))
 for sh in cohort:
  sid=sh['shift_id'];start=date(sh['start_utc']);valid=start-timedelta(hours=2)
  rec=(fetch(start,valid,sid,geos,args.cache,prev.get('objects',{}).get(sid)) if args.fetch else prev['objects'][sid]);recs[sid]=rec
  assert rec['analysis_valid_utc']==iso(valid) and rec['shift_start_utc']==iso(start)
  if rec['status']=='available':
   assert date(rec['archive_created_utc'])<=start
   crop=D/'fields'/f'{sid}.tif';assert digest(crop)==rec['sha256_crop'];ds=gdal.Open(str(crop))
  for f in geos:
   p=f['properties'];site=p['site'];soil=cover=None
   if rec['status']=='available':
    soil,cover=summarize(ds,f,16,10,1000)
    small,_=summarize(ds,f,8,10,1000)
    if soil is not None and small is not None:diff.append(abs(small-soil))
   out.append(dict(shift_id=sid,site=site,name=p['name'],nwm_sat_pct=soil,nwm_valid_pct=cover,imperv_pct=imp[site][0],imperv_valid_pct=imp[site][1],analysis_valid_utc=iso(valid),archive_created_utc=rec.get('archive_created_utc'),available_at_shift_start=int(rec['status']=='available')))
  print(sid,rec['status'],rec.get('archive_created_utc'),flush=True)
 assert len(out)==len(cohort)*len(geos)
 src=dict(pre_shift_lag_hours=2,shifts_sha256=digest(shifts),basins_sha256=digest(polys),static=irec,max_impervious_mean_change_pp_2_vs_4_subcells=round(max(idiff),4),objects=recs,max_sat_mean_change_pp_8_vs_16_subcells=round(max(diff),4) if diff else None)
 (D/'sources.json').write_text(json.dumps(src,indent=2)+'\n');writecsv(D/'context.csv',out)
if __name__=='__main__':main()
