"""Reconstruct St Louis July 2022 urban and antecedent catchment context.
Normal: python replay_ground.py; full input audit: python replay_ground.py --rebuild --cache /path/to/downloads
Requires GDAL (GRIB/netCDF/GTiff), NumPy, Python 3.11+, requests for new downloads.
"""
import argparse, csv, hashlib, json, math, gzip
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
import numpy as np
from osgeo import gdal,osr,ogr
gdal.UseExceptions();ogr.UseExceptions();osr.UseExceptions()
ROOT=Path(__file__).resolve().parent
BASINS=ROOT.parent/'gauges'/'basins.geojson'
def digest(path):
 with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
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
def rebuild(cache,geo,src):
 import requests
 cache.mkdir(parents=True,exist_ok=True)
 for name,rec in src.items():
  f=cache/name
  if not f.exists() or digest(f)!=rec['sha256']:
   r=requests.get(rec['url'],timeout=160);r.raise_for_status()
   assert hashlib.sha256(r.content).hexdigest()==rec['sha256'],f'Source changed: {name}; do not mix generations'
   f.write_bytes(r.content)
 cutoff=datetime(2022,7,26,6,tzinfo=timezone.utc)
 z=gdal.Open(f'NETCDF:"{cache}/nwm.nc":SOILSAT_TOP');b=z.GetRasterBand(1);m=z.GetMetadata()
 assert (m['NC_GLOBAL#NWM_version_number'],m['NC_GLOBAL#model_output_valid_time'],m['NC_GLOBAL#model_configuration'])==('v2.2','2022-07-26_00:00:00','analysis_and_assimilation')
 assert parsedate_to_datetime(src['nwm.nc']['last_modified'])<cutoff and abs(b.GetScale()-.001)<1e-9 and b.GetOffset()==0 and b.GetUnitType()=='1'
 assert int(b.GetMetadata()['NETCDF_DIM_time'])*60==1658793600
 win=window(z,geo);a=b.ReadAsArray(*win)
 saveout(ROOT/'nwm-saturation-permille.tif',z,win,np.where((a>=0)&(a<=1000),a,-9999),gdal.GDT_Int16,-9999,'permille')
 rain=[]
 for d in range(22,27):
  name=f'qpe{d}.gz';r=src[name]
  assert parsedate_to_datetime(r['last_modified'])<cutoff
  z=gdal.Open('/vsigzip/'+str((cache/name).resolve()));b=z.GetRasterBand(1);m=b.GetMetadata()
  assert (m['GRIB_ELEMENT'],m['GRIB_UNIT'])==('MultiSensor_QPE_24H_Pass2','[mm]') and int(m['GRIB_VALID_TIME'])==int(datetime(2022,7,d,tzinfo=timezone.utc).timestamp())
  if rain:assert grid==(z.GetGeoTransform(),z.GetProjection(),z.RasterXSize,z.RasterYSize)
  grid=(z.GetGeoTransform(),z.GetProjection(),z.RasterXSize,z.RasterYSize);win=window(z,geo);a=b.ReadAsArray(*win);rain.append(np.where(a>=0,a,np.nan))
 a=np.sum(rain,axis=0)
 saveout(ROOT/'antecedent-5d-mm.tif',z,win,np.where(np.isfinite(a),a,-9999),gdal.GDT_Float32,-9999,'mm')
 z=gdal.Open(str(cache/'impervious.tif'));assert z.GetSpatialRef().GetAuthorityCode(None)=='5070' and abs(z.GetGeoTransform()[1]-30)<.01 and abs(z.GetGeoTransform()[5]+30)<.01
 win=window(z,geo);a=z.GetRasterBand(1).ReadAsArray(*win)
 saveout(ROOT/'impervious-2019-pct.tif',z,win,np.where((a>=0)&(a<=100),a,255),gdal.GDT_Byte,255,'percent')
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
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--cache',type=Path,default=Path('cache'));ap.add_argument('--rebuild',action='store_true');args=ap.parse_args()
 geo=json.loads(BASINS.read_text())['features']
 if args.rebuild:rebuild(args.cache,geo,json.loads((ROOT/'sources.json').read_text())['inputs'])
 rows=[]
 for f in geo:
  p=f['properties'];row={k:p[k] for k in ['site','name','eligible']};rows.append(row)
  for name,val,cov,n,div,hi in [('nwm-saturation-permille.tif','nwm_sat_pct','nwm_valid_pct',16,10,1000),('antecedent-5d-mm.tif','antecedent_5d_in','qpe_valid_pct',16,25.4,1e4),('impervious-2019-pct.tif','imperv_pct','imperv_valid_pct',4,1,100)]:
   row[val],row[cov]=summarize(gdal.Open(str(ROOT/name)),f,n,div,hi)
 with (ROOT/'basin_context.csv').open('w',newline='') as fh:
  w=csv.DictWriter(fh,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
if __name__=='__main__':main()
