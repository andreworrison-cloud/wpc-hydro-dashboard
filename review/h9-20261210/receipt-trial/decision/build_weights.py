"""Rebuild the 20 preselected upstream-basin masks from the sibling replay packages."""
from pathlib import Path
import argparse, hashlib, json, numpy as np
from osgeo import gdal,ogr,osr
P=Path(__file__).resolve().parent
GEOM={'charlotte':(-81.15,-80.50,34.90,35.55),'st_louis':(-90.59,-90.07,38.40,38.90)}
def weight(geometry,edges):
 w,e,s,n=edges; h=round((n-s)*100); cols=round((e-w)*100);geom=ogr.CreateGeometryFromJson(json.dumps(geometry))
 x0,x1,y0,y1=geom.GetEnvelope()
 if x0<w-1e-7 or x1>e+1e-7 or y0<s-1e-7 or y1>n+1e-7:raise ValueError('partial catchment')
 c0,c1=max(0,int(np.floor((x0-w)*100))-1),min(cols,int(np.ceil((x1-w)*100))+1)
 r0,r1=max(0,int(np.floor((n-y1)*100))-1),min(h,int(np.ceil((n-y0)*100))+1)
 crs=osr.SpatialReference();crs.ImportFromEPSG(4326);crs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
 ds=ogr.GetDriverByName('Memory').CreateDataSource('');layer=ds.CreateLayer('basin',srs=crs,geom_type=geom.GetGeometryType());ft=ogr.Feature(layer.GetLayerDefn());ft.SetGeometry(geom);layer.CreateFeature(ft)
 scale=40; dst=gdal.GetDriverByName('MEM').Create('',(c1-c0)*scale,(r1-r0)*scale,1,gdal.GDT_Byte);dst.SetGeoTransform((w+c0*.01,.01/scale,0,n-r0*.01,0,-.01/scale));dst.SetProjection(crs.ExportToWkt());assert gdal.RasterizeLayer(dst,[1],layer,burn_values=[1])==0
 lat=n-(np.arange(h)+.5)*.01;a=np.zeros((h,cols),'f4');a[r0:r1,c0:c1]=dst.ReadAsArray().reshape(r1-r0,scale,c1-c0,scale).mean((1,3))*np.cos(np.deg2rad(lat[r0:r1]))[:,None];assert a.sum()>0
 return a
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--charlotte',type=Path,default=P.parents[1]/'charlotte-shifts/basins/basins.geojson');parser.add_argument('--st-louis',type=Path,default=P.parents[1]/'silent-shifts/rain/basins.geojson');args=parser.parse_args()
 out={};meta={};domains=json.loads((P.parent/'evidence/domains.json').read_text());gdal.UseExceptions()
 for mode,path in [('charlotte',args.charlotte),('st_louis',args.st_louis)]:
  d=path.read_bytes(); geo=json.loads(d);sites=sorted(f['properties']['site'] for f in geo['features']);assert len(sites)==10 and set(sites)==set(domains[mode.replace('_','-')]['sites'])
  for f in geo['features']:
   site=f['properties']['site'];out[site]=weight(f['geometry'],GEOM[mode])
  meta[mode]=dict(sites=sites,geometry_sha256=hashlib.sha256(d).hexdigest(),edges_wesn=GEOM[mode],scale=40)
 np.savez_compressed(P/'weights.npz',**out);(P/'weights.json').write_text(json.dumps(meta,indent=2)+'\n')
