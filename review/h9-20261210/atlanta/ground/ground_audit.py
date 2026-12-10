"""Compute numeric as-of antecedent context for Atlanta reports, WBD HUC12s and NLDI gauges.
Rebuild with python ground_audit.py --acquire (needs GDAL/OGR, numpy, requests, provenance.json).
"""
import argparse,csv,hashlib,json,math
from pathlib import Path
from datetime import datetime,timezone
import numpy as np
from osgeo import ogr,gdal,osr
gdal.UseExceptions();ogr.UseExceptions();osr.UseExceptions()
HERE=Path(__file__).resolve().parent
def digest(p):
 with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def acquire(c,src):
 import requests
 for name,info in src.items():
  p=c/name
  if p.is_file() and digest(p)==info['sha256']:continue
  r=requests.get(info['url'],timeout=120);r.raise_for_status()
  if hashlib.sha256(r.content).hexdigest()!=info['sha256']: raise ValueError('Data have changed: '+name)
  p.write_bytes(r.content)
def crs(epsg):
 s=osr.SpatialReference();s.ImportFromEPSG(epsg);s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);return s
WGS=crs(4326)
def transform(g,source,target):
 t=g.Clone();target.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
 t.Transform(osr.CoordinateTransformation(source,target));return t
class Field:
 def __init__(self,ds,key,prior=None):
  self.ds=ds;self.key=key;self.prior=prior
 def read(self,c,r,w,h):
  b=self.ds.GetRasterBand(1);ar=b.ReadAsArray(c,r,w,h).astype(float)
  if self.key=='nwm':
   assert b.GetUnitType()=='1' and abs(b.GetScale()-.001)<1e-9 and b.GetOffset()==0
   return np.where((ar>=0)&(ar<=1000),np.clip(ar*b.GetScale(),0,1)*100,np.nan)
  def valid(a,k):
   if k=='deep7':return np.where((a>=-100.01)&(a<=100.01),a,np.nan)
   return np.where((a>=0)&(a<=100.01),np.clip(a,0,100),np.nan)
  ar=valid(ar,self.key)
  if self.prior:
   assert self.prior.GetGeoTransform()==self.ds.GetGeoTransform() and self.ds.GetProjection()==self.prior.GetProjection()
   return ar-valid(self.prior.GetRasterBand(1).ReadAsArray(c,r,w,h),'shallow')
  return ar
 def where(self,poly):
  d=self.ds;cr=d.GetSpatialRef();g=transform(poly,WGS,cr)
  x0,x1,y0,y1=g.GetEnvelope()
  gt=d.GetGeoTransform();x,dx,_,y,_,dy=gt
  assert dx>0 and dy<0 and gt[2]==gt[4]==0
  c0=max(0,math.floor((x0-x)/dx));c1=min(d.RasterXSize,math.ceil((x1-x)/dx))
  r0=max(0,math.floor((y1-y)/dy));r1=min(d.RasterYSize,math.ceil((y0-y)/dy))
  assert c1>c0 and r1>r0
  w,h=c1-c0,r1-r0;n=2 if self.key=='imperv' else 8
  mem=ogr.GetDriverByName('Memory').CreateDataSource('');layer=mem.CreateLayer('g',srs=cr,geom_type=g.GetGeometryType())
  f=ogr.Feature(layer.GetLayerDefn());f.SetGeometry(g);layer.CreateFeature(f)
  mask=gdal.GetDriverByName('MEM').Create('',w*n,h*n,1,gdal.GDT_Byte);mask.SetProjection(cr.ExportToWkt())
  mask.SetGeoTransform((x+c0*dx,dx/n,0,y+r0*dy,0,dy/n));gdal.RasterizeLayer(mask,[1],layer,burn_values=[1])
  wt=mask.ReadAsArray().reshape(h,n,w,n).mean(axis=(1,3))
  if cr.IsGeographic():wt*=np.cos(np.deg2rad((y+(r0+np.arange(h)+.5)*dy)[:,None]))
  a=self.read(c0,r0,w,h);ok=np.isfinite(a)&(wt>0)
  area=round(float(100*wt[ok].sum()/wt.sum()),2)
  return (round(float(np.average(a[ok],weights=wt[ok])),2) if ok.any() else None,area)
 def at(self,point):
  d=self.ds;p=transform(point,WGS,d.GetSpatialRef());c,r=gdal.ApplyGeoTransform(gdal.InvGeoTransform(d.GetGeoTransform()),p.GetX(),p.GetY());v=self.read(math.floor(c),math.floor(r),1,1).item()
  return round(float(v),2) if np.isfinite(v) else None
def main(c,output):
 data=json.loads((HERE/'provenance.json').read_text())
 for name,info in data['raster_inputs'].items():assert digest(c/name)==info['sha256'],name
 full=json.loads((HERE/'geometry_inputs.geojson').read_text())
 sites=list(csv.DictReader((HERE/'locations.csv').open()))
 nwm=gdal.Open(f'NETCDF:"{c}/nwm.nc":SOILSAT_TOP');m=nwm.GetMetadata()
 assert m['NC_GLOBAL#model_output_valid_time']=='2026-12-04_12:00:00' and datetime.fromtimestamp(int(nwm.GetRasterBand(1).GetMetadata()['NETCDF_DIM_time'])*60,timezone.utc).isoformat()=='2026-12-04T12:00:00+00:00'
 shall=gdal.Open(str(c/'shallow_asof.tif'));pr=gdal.Open(str(c/'old_shallow_asof.tif'))
 sets={'nwm_pct':Field(nwm,'nwm'),'shallow_pct':Field(shall,'shallow'),'shallow24_pp':Field(shall,'shallow24',pr),'deep7_pp':Field(gdal.Open(str(c/'deep_7d_asof.tif')),'deep7')}
 out=[];points=[];geoms={};urbans={}
 for f in full['features']:
  z=f['properties'];uid=z['id'];g=ogr.CreateGeometryFromJson(json.dumps(f['geometry']));urbans[uid]=Field(gdal.Open(str(c/(uid+'-2025.tif'))),'imperv');geoms[uid]=g
  row=dict(z)
  for k,field in {**sets,'imperv_pct':urbans[uid]}.items():
   cov=k.split('_')[0]+'_cov';val,row[cov]=field.where(g)
   row[k]=val if row[cov]>=50 else None
   if row[cov]<50 and val is not None:row[k+'_valid_subset']=val
  feature={'type':'Feature','properties':row,'geometry':json.loads(g.SimplifyPreserveTopology(.00065).ExportToJson())}
  out.append(feature)
 for row in sites:
  pt=ogr.Geometry(ogr.wkbPoint);pt.AddPoint_2D(float(row['lon']),float(row['lat']))
  contained=[i for i,g in geoms.items() if len(i)==12 and g.Intersects(pt)];assert len(contained)==1
  huc=contained[0];row['huc12']=huc
  pr=crs(5070);dist=transform(geoms[huc],WGS,pr).Boundary().Distance(transform(pt,WGS,pr));row['rounded_point_to_huc_edge_m']=round(dist)
  for k,f in sets.items():row[k]=f.at(pt)
  # 500m support around rounded LSR point; independent static urban context, not "drainage area".
  circle=transform(transform(pt,WGS,crs(5070)).Buffer(500,48),crs(5070),WGS)
  row['imperv_500m_pct'],row['imperv_500m_cov']=urbans[huc].where(circle)
  points.append(row)
 for pp,clip in [('huc12_basins.geojson','HUC12'),('gauged_basins.geojson','USGS upstream')]:
  (output/pp).write_text(json.dumps({'type':'FeatureCollection','features':[f for f in out if f['properties']['support']==clip]},separators=(',',':'))+'\n')
 with (output/'site_values.csv').open('w',newline='') as outcsv:
  w=csv.DictWriter(outcsv,fieldnames=list(points[0]));w.writeheader();w.writerows(points)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--cache',type=Path,default=Path('cache'));p.add_argument('--out',type=Path,default=HERE);p.add_argument('--acquire',action='store_true');a=p.parse_args();a.cache.mkdir(exist_ok=True,parents=True);a.out.mkdir(exist_ok=True)
 if a.acquire:acquire(a.cache,json.loads((HERE/'provenance.json').read_text())['raster_inputs'])
 main(a.cache,a.out)
