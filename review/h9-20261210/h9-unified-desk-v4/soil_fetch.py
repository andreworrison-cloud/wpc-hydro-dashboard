"""Recover original timestamped NWM analysis soil top field; save cropped raw integer plus source hashes."""
from pathlib import Path
import sys,json,base64,hashlib,math
from osgeo import gdal,ogr,osr
P=Path(__file__).resolve().parent;R=P/'raw'
sys.path.insert(0,str(P.parent/'phase4'))
import acquire as a
from concurrent.futures import ThreadPoolExecutor
boxes={}
for c in a.cases:boxes[c['id']]=(c['start'],c['box'])
for c in json.loads((P/'frozen.json').read_text()):boxes[c['id']]=(c['start'],c['box'])
boxes['la-20261201']=('2026-12-01T12:00:00Z',[-119.2,33.85,-117.55,34.85])
def one(item):
 k,(start,box)=item;t=a.utc(start)-2*a.H;obj=f'nwm.{t:%Y%m%d}%2Fanalysis_assim%2Fnwm.t{t:%H}z.analysis_assim.land.tm00.conus.nc';p=R/(k+'-nwm-meta.json');tmp=R/(k+'-nwm.nc')
 try:
  b,j=a.whole(p,'https://storage.googleapis.com/storage/v1/b/national-water-model/o/'+obj);m=json.loads(b);assert a.utc(m['timeCreated'])<=a.utc(start);assert int(m['size'])<180<<20
  b,j=a.whole(tmp,'https://storage.googleapis.com/download/storage/v1/b/national-water-model/o/'+obj+'?generation='+m['generation']+'&alt=media',180<<20);assert len(b)==int(m['size']) and base64.b64encode(hashlib.md5(b).digest()).decode()==m['md5Hash'];del b
  d=gdal.Open(f'NETCDF:"{tmp}":SOILSAT_TOP');z=d.GetRasterBand(1);assert d.GetMetadata()['NC_GLOBAL#model_output_valid_time']==t.strftime('%Y-%m-%d_%H:00:00') and int(z.GetMetadata()['NETCDF_DIM_time'])*60==t.timestamp();assert z.GetUnitType()=='1' and abs(z.GetScale()-.001)<1e-9 and z.GetOffset()==0
  w,s,e,n=box;g=ogr.CreateGeometryFromWkt(f'POLYGON(({w} {s},{w} {n},{e} {n},{e} {s},{w} {s}))');src=osr.SpatialReference();src.ImportFromEPSG(4326);src.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);dst=d.GetSpatialRef();dst.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);g.Transform(osr.CoordinateTransformation(src,dst));W,E,S,N=g.GetEnvelope();x,dx,_,y,_,dy=d.GetGeoTransform();i=math.floor((W-x)/dx)-4;r=math.floor((N-y)/dy)-4;ww=math.ceil((E-x)/dx)-i+4;hh=math.ceil((S-y)/dy)-r+4
  zdata=z.ReadAsArray(i,r,ww,hh);out=gdal.GetDriverByName('GTiff').Create(str(R/(k+'-soil.tif')),ww,hh,1,gdal.GDT_Int32);out.SetProjection(d.GetProjection());out.SetGeoTransform([x+dx*i,dx,0,y+dy*r,0,dy]);out.GetRasterBand(1).WriteArray(zdata);out=None
  (R/(k+'-soil.json')).write_text(json.dumps(dict(**j,valid=a.iso(t),generation=m['generation'],timeCreated=m['timeCreated'],md5Hash=m['md5Hash'],crop_sha256=hashlib.sha256((R/(k+'-soil.tif')).read_bytes()).hexdigest()),indent=2)+'\n');print(k,'complete',flush=True)
 except Exception as ex:print(k,repr(ex),flush=True)
 finally:tmp.unlink(missing_ok=True)
with ThreadPoolExecutor(2)as p:list(p.map(one,boxes.items()))
