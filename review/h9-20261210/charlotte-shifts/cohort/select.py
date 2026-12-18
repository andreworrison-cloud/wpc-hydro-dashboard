"""Freeze Charlotte's six-hour areal rainfall sample, without importing any outcome data. Requires GDAL/OGR and NumPy."""
from pathlib import Path
from datetime import datetime,timezone,timedelta
from email.utils import parsedate_to_datetime
from urllib.request import Request,urlopen
from urllib.error import HTTPError
import numpy as np
from osgeo import gdal,ogr,osr
import sys,time,gzip,hashlib,json,csv,argparse,math
from concurrent.futures import ThreadPoolExecutor
P=Path(__file__).resolve().parent;SITE=P.parent/'basins'/'basins.geojson';BASE='https://noaa-mrms-pds.s3.amazonaws.com';PRODUCT='MultiSensor_QPE_06H_Pass2';START=datetime(2025,4,1,tzinfo=timezone.utc);STOP=datetime(2025,7,1,tzinfo=timezone.utc);W,E,S,N=-81.3,-80.2,34.75,35.75;NC,NR=round((E-W)*100),round((N-S)*100);gdal.UseExceptions();gdal.SetCacheMax(48<<20)
def iso(t):return t.strftime('%Y-%m-%dT%H:%M:%SZ')
def hash(b):return hashlib.sha256(b).hexdigest()
def fetch(t,cache):
 fn=cache/f'{t:%Y%m%d%H}.npz';meta=fn.with_suffix('.json');key=f'CONUS/{PRODUCT}_00.00/{t:%Y%m%d}/MRMS_{PRODUCT}_00.00_{t:%Y%m%d-%H%M%S}.grib2.gz';url=BASE+'/'+key
 if fn.exists() and meta.exists():return fn,json.loads(meta.read_text())
 for n in range(5):
  try:
   with urlopen(Request(url,headers={'User-Agent':'WPC-archived-hydrology-research'}),timeout=50) as f:
    raw=f.read();h=f.headers;assert len(raw)==int(h['Content-Length']);posted=parsedate_to_datetime(h['Last-Modified']);assert posted>=t
   break
  except HTTPError as exc:
   if exc.code==404:return None,{'url':url,'archive_status':404,'valid_utc':iso(t)}
   if n==4:raise
   time.sleep(1+n)
  except Exception:
   if n==4:raise
   time.sleep(1+n)
 mem=f'/vsimem/cohort{t:%Y%m%d%H}.grib2';gdal.FileFromMemBuffer(mem,gzip.decompress(raw));d=gdal.Open(mem);b=d.GetRasterBand(1);m=b.GetMetadata();assert (m['GRIB_ELEMENT'],m['GRIB_UNIT'],int(m['GRIB_VALID_TIME']))==(PRODUCT,'[mm]',int(t.timestamp()));assert np.allclose(d.GetGeoTransform(),[-130,.01,0,55,0,-.01]);a=b.ReadAsArray(round((W+130)*100),round((55-N)*100),NC,NR).astype('f4');a[a<0]=np.nan;b=d=None;gdal.Unlink(mem);np.savez_compressed(fn,mm=a);j={'url':url,'valid_utc':iso(t),'archive_utc':iso(posted),'source_sha256':hash(raw),'source_bytes':len(raw),'etag':h['ETag'].strip('"'),'crop_sha256_f32_le':hash(a.astype('<f4').tobytes())};meta.write_text(json.dumps(j));return fn,j

def polygon_weights(geometry,scale,lat):
 geom=ogr.CreateGeometryFromJson(json.dumps(geometry));x0,x1,y0,y1=geom.GetEnvelope()
 # Pad a single native cell; do not allocate a huge full-grid oversampled mask.
 if x0<W-1e-7 or x1>E+1e-7 or y0<S-1e-7 or y1>N+1e-7:raise ValueError(f'Partial basin: {geom.GetEnvelope()} outside {(W,E,S,N)}')
 c0,c1=max(0,int(np.floor((x0-W)*100))-1),min(NC,int(np.ceil((x1-W)*100))+1)
 r0,r1=max(0,int(np.floor((N-y1)*100))-1),min(NR,int(np.ceil((N-y0)*100))+1)
 s=osr.SpatialReference();s.ImportFromEPSG(4326);s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
 ds=ogr.GetDriverByName('Memory').CreateDataSource('');l=ds.CreateLayer('basin',srs=s,geom_type=geom.GetGeometryType());feature=ogr.Feature(l.GetLayerDefn());feature.SetGeometry(geom);l.CreateFeature(feature)
 dst=gdal.GetDriverByName('MEM').Create('',(c1-c0)*scale,(r1-r0)*scale,1,gdal.GDT_Byte)
 dst.SetGeoTransform((W+c0*.01,.01/scale,0,N-r0*.01,0,-.01/scale));dst.SetProjection(s.ExportToWkt());assert gdal.RasterizeLayer(dst,[1],l,burn_values=[1])==0
 weights=np.zeros((NR,NC),'f8');weights[r0:r1,c0:c1]=dst.ReadAsArray().reshape(r1-r0,scale,c1-c0,scale).mean((1,3))*np.cos(np.deg2rad(lat[r0:r1]))[:,None]; assert weights.sum()>0
 return weights
def sampling(grid,w):
 valid=np.isfinite(grid)&(w>0);frac=w[valid].sum()/w.sum()
 if frac<.9 or not valid.any():return float('nan'),float(frac),float('nan')
 return float(np.average(grid[valid],weights=w[valid])),float(frac),float(w[valid & (grid>=6.35)].sum()/w[valid].sum())

def write(n,rs,fields=None):
 with (P/n).open('w',newline='') as f:
  w=csv.DictWriter(f,fields or list(rs[0]),lineterminator='\n');w.writeheader();w.writerows(rs)
def run(cache,offline=False):
 cache.mkdir(exist_ok=True,parents=True);fees=json.loads(SITE.read_text())['features'];lat=N-(np.arange(NR)+.5)*.01;weights={f['properties']['site']:polygon_weights(f['geometry'],40,lat) for f in fees};selected=[];screen=[];basin=[];src=[];ret=[];ends=[];t=START;last=None; archive=np.load(P/'screen-fields.npz') if offline else None; prior=json.loads((P/'qpe-sources.json').read_text()) if offline else None
 while t<STOP and len(selected)<6:
  end=t+timedelta(hours=6);row=dict(shift_id=t.strftime('%Y%m%dT%HZ'),start_utc=iso(t),end_utc=iso(end));entry={**row,'status':'inside_48h_spacing','usable_basins':'','wet_basins':'','max_basin_in':''}
  if last is None or t-last>=timedelta(hours=48):
   if offline:
    meta=prior['objects'][len(src)];assert meta['valid_utc']==iso(end);m=None if meta.get('archive_status')==404 else archive[row['shift_id']];
   else:
    fn,meta=fetch(end,cache);m=np.load(fn)['mm'] if fn else None
   src.append(meta);totals={};wet=0
   if m is not None:
    assert hash(m.astype('<f4').tobytes())==meta['crop_sha256_f32_le'];ret.append(m);ends.append(row['shift_id'])
    for sid,w in weights.items():
     mm,cv,_=sampling(m,w);totals[sid]=mm if np.isfinite(mm) and cv>=.90 else None;yes=totals[sid] is not None and mm>=.40*25.4;wet+=int(yes);basin.append(dict(shift_id=row['shift_id'],site=sid,raw_coverage=round(cv,7),mean_in=round(mm/25.4,6) if totals[sid] is not None else '',meets_rain_floor=int(yes)))
   valid=[v for v in totals.values() if v is not None];entry.update(usable_basins=len(valid),wet_basins=wet,max_basin_in=round(max(valid)/25.4,6) if valid else '',status='insufficient_coverage' if len(valid)<max(2,math.ceil(.8*len(weights))) else ('selected' if wet else 'below_rain_floor'))
   if entry['status']=='selected':selected.append(row);last=t;print('selected',len(selected),row['shift_id'],entry['max_basin_in'],flush=True)
  screen.append(entry);t=end
 write('shifts.csv',selected,['shift_id','start_utc','end_utc']);write('screen.csv',screen);write('screen-basins.csv',basin); assert len(selected)==6 or t==STOP
 if not offline:
  np.savez_compressed(P/'screen-fields.npz',**dict(zip(ends,ret)));(P/'qpe-sources.json').write_text(json.dumps(dict(crop_w_e_s_n=[W,E,S,N],cell_size_deg=.01,units='mm',objects=src),indent=1)+'\n')
 freeze={'period_start_utc':iso(START),'period_end_exclusive_utc':iso(STOP),'stopped_utc':iso(t),'total_possible_slots':int((STOP-START).total_seconds()/21600),'visited_slots':len(screen),'queried_slots':len(src),'not_examined_after_cap':int((STOP-t).total_seconds()/21600),'status_counts':{k:sum(e['status']==k for e in screen) for k in sorted({e['status'] for e in screen})},'sha256':{x:hash((P/x).read_bytes()) for x in ['protocol.md','select.py','../basins/basins.geojson','screen-basins.csv','screen.csv','shifts.csv','qpe-sources.json','screen-fields.npz']}};fp=P/'freeze.json'
 if offline:assert json.loads(fp.read_text())==freeze
 else:fp.write_text(json.dumps(freeze,indent=2)+'\n')
 print(freeze['status_counts'])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--cache',type=Path,default=Path('/tmp/charlotte-cohort'));p.add_argument('--rebuild',action='store_true');args=p.parse_args();run(args.cache,not args.rebuild)
