"""Rebuild native numerical windows and geometry checks from the pinned input receipt."""
import argparse,hashlib,json,math,sys
from pathlib import Path
import numpy as np, requests
from osgeo import gdal,osr
gdal.UseExceptions()
HERE=Path(__file__).resolve().parent
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def get(path,u,expected):
 if not path.exists() or digest(path)!=expected:
  r=requests.get(u,timeout=60); r.raise_for_status()
  if hashlib.sha256(r.content).hexdigest()!=expected:raise ValueError('Source changed: '+u)
  path.write_bytes(r.content)
def build(cache):
 cfg=json.loads((HERE/'inputs.json').read_text())
 rr={}
 for k,v in cfg['fields'].items():
  p=cache/(v['sha256']+'.tif')
  get(p,v['url'],v['sha256'])
  f=gdal.Open(str(p));gt=f.GetGeoTransform();crs=f.GetSpatialRef()
  if (f.RasterXSize,f.RasterYSize)!=(1929,929) or crs.GetAuthorityCode(None)!='4326':raise ValueError(k+' grid')
  if not np.allclose(gt,(-124.94,.03,0,52.93,0,-.03),rtol=0,atol=1e-9):raise ValueError(k+' transform')
  rr[k]=f
 for name,code in cfg['wbd']['ids'].items():
  obj=json.loads((HERE/'geometries'/(name+'.geojson')).read_text());f=obj['features'][0]
  if f['geometry']['type']!='Polygon' or f['properties']['huc8']!=code:raise ValueError(name+' geometry')
  xy=np.array(f['geometry']['coordinates'][0]);x0=math.floor((xy[:,0].min()-gt[0])/gt[1])-1;x1=math.ceil((xy[:,0].max()-gt[0])/gt[1])+1
  y0=math.floor((xy[:,1].max()-gt[3])/gt[5])-1;y1=math.ceil((xy[:,1].min()-gt[3])/gt[5])+1
  if x0<0 or y0<0 or x1>1929 or y1>929:raise ValueError('Basin outside source coverage')
  t=(gt[0]+x0*gt[1],gt[1],0,gt[3]+y0*gt[5],0,gt[5])
  a={k:s.ReadAsArray(x0,y0,x1-x0,y1-y0) for k,s in rr.items()}
  np.savez_compressed(HERE/'windows'/(name+'-sport.npz'),transform=t,**a)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--cache',type=Path,default=HERE/'cache');args=p.parse_args()
 args.cache.mkdir(exist_ok=True);build(args.cache)
