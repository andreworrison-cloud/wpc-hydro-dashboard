"""Fixed antecedent ground context, independent of shift outcomes. 
Ordinary run reads bundled crops offline; --fetch recovers the original archive generations.
Dependencies: GDAL netCDF, NumPy, requests. Reference is the preceding St. Louis research bundle.
"""
import argparse,base64,csv,hashlib,importlib.util,json,os,sys
from datetime import datetime,timedelta,timezone
from pathlib import Path
from urllib.parse import quote
import numpy as np
from osgeo import gdal
import requests
gdal.UseExceptions()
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
def fetch(start,valid,shift_id,ref,geos,cache,old=None):
 rec=meta(valid)
 if old:
  assert rec.get('generation')==old.get('generation'), 'source generation differs; review before reuse'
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
  win=ref.window(ds,geos);arr=band.ReadAsArray(*win);ok=(arr>=0)&(arr<=1000);crop=D/'fields'/f'{shift_id}.tif'
  ref.saveout(crop,ds,win,np.where(ok,arr,-9999),gdal.GDT_Int16,-9999,'permille')
  rec.update(status='available',nwm_version=m['NC_GLOBAL#NWM_version_number'],model_configuration=m['NC_GLOBAL#model_configuration'],model_init=m.get('NC_GLOBAL#model_initialization_time'),array_definition=band.GetMetadata().get('long_name'),crop_window=win,sha256_crop=digest(crop),sha256_raw=sha.hexdigest())
  ds=band=None
 finally:full.unlink(missing_ok=True)
 return rec
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--fetch',action='store_true');ap.add_argument('--reference',type=Path,default=D.parents[1]/'st-louis-matched');ap.add_argument('--cache',type=Path,default=Path('/tmp/stl-pilot-soils'));args=ap.parse_args();r=args.reference.resolve()
 (D/'fields').mkdir(exist_ok=True);args.cache.mkdir(exist_ok=True,parents=True);shifts=D.parent/'cohort'/'shifts.csv'
 files=['ground/replay_ground.py','ground/impervious-2019-pct.tif','ground/basin_context.csv','gauges/basins.geojson']
 expected=dict(zip(files,['b4a11d177a6d4321e298b01018184a909e1d217df1a4eada7d867685771a11cc','81d1a8dfb73d10705a29d3b9ba616613f9abd5ee6fea837da2a14c1f9a7b03e5','54ecb31ffefc5d2484a63c918b6f6c7a4937be13a26be137a018c52952400c8f','9fda2899123ddf40d58409e6343640c6e2003664241208ddff3654eaa1431441']));assert all(digest(r/f)==h for f,h in expected.items()),'Use the pinned St. Louis reference'
 spec=importlib.util.spec_from_file_location('ref_ground',r/files[0]);ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref)
 geos=[f for f in json.loads((r/files[3]).read_text())['features'] if f['properties']['eligible']==1];assert len(geos)==10
 with (r/files[2]).open() as f:legacy={x['site']:x for x in csv.DictReader(f) if x['eligible']=='1'}
 # Recalculate static values on the pinned polygons rather than merely copying an earlier table.
 imp={f['properties']['site']:ref.summarize(gdal.Open(str(r/files[1])),f,4,1,100) for f in geos}
 for site,(mean,coverage) in imp.items(): assert mean==float(legacy[site]['imperv_pct']) and coverage==float(legacy[site]['imperv_valid_pct'])
 prev=json.loads((D/'sources.json').read_text()) if (D/'sources.json').exists() else {};recs={};out=[];diff=[]
 with shifts.open() as f: cohort=list(csv.DictReader(f))
 if prev:assert prev['shifts_sha256']==digest(shifts)
 for sh in cohort:
  sid=sh['shift_id'];start=date(sh['start_utc']);valid=start-timedelta(hours=2)
  rec=(fetch(start,valid,sid,ref,geos,args.cache,prev.get('objects',{}).get(sid)) if args.fetch else prev['objects'][sid]);recs[sid]=rec
  assert rec['analysis_valid_utc']==iso(valid) and rec['shift_start_utc']==iso(start)
  if rec['status']=='available':
   assert date(rec['archive_created_utc'])<=start
   crop=D/'fields'/f'{sid}.tif';assert digest(crop)==rec['sha256_crop'];ds=gdal.Open(str(crop))
  for f in geos:
   p=f['properties'];site=p['site'];soil=cover=None
   if rec['status']=='available':
    soil,cover=ref.summarize(ds,f,16,10,1000)
    small,_=ref.summarize(ds,f,8,10,1000)
    if soil is not None and small is not None:diff.append(abs(small-soil))
   out.append(dict(shift_id=sid,site=site,name=p['name'],nwm_sat_pct=soil,nwm_valid_pct=cover,imperv_pct=imp[site][0],imperv_valid_pct=imp[site][1],analysis_valid_utc=iso(valid),archive_created_utc=rec.get('archive_created_utc'),available_at_shift_start=int(rec['status']=='available')))
  print(sid,rec['status'],rec.get('archive_created_utc'),flush=True)
 assert len(out)==len(cohort)*10
 src=dict(pre_shift_lag_hours=2,shifts_sha256=digest(shifts),reference_sha256=expected,objects=recs,max_sat_mean_change_pp_8_vs_16_subcells=round(max(diff),4) if diff else None)
 (D/'sources.json').write_text(json.dumps(src,indent=2)+'\n');writecsv(D/'context.csv',out)
if __name__=='__main__':main()
