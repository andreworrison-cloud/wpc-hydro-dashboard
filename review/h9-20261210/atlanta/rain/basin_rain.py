"""Fractional raster footprint weighting of point-independent upstream areas."""
import argparse,json,csv
from osgeo import gdal,ogr,osr
import numpy as np
from pathlib import Path
from rain_replay import OUT,NAMES
from summarize_rain import write
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--basins',type=Path,required=True);a=parser.parse_args()
 feats=json.loads(a.basins.read_text())['features'];z=np.load(OUT/'rainfall-native-crops.npz');rows=[]
 for f in feats:
  geom=ogr.CreateGeometryFromJson(json.dumps(f['geometry']));x0,x1,y0,y1=geom.GetEnvelope()
  assert -85<=x0<x1<=-83.8 and 33.3<=y0<y1<=34.5
  s=osr.SpatialReference();s.ImportFromEPSG(4326);s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
  mem=ogr.GetDriverByName('Memory').CreateDataSource('');l=mem.CreateLayer('basin',srs=s,geom_type=geom.GetGeometryType());ft=ogr.Feature(l.GetLayerDefn());ft.SetGeometry(geom);l.CreateFeature(ft)
  n=16; raster=gdal.GetDriverByName('MEM').Create('',120*n,120*n,1,gdal.GDT_Byte);raster.SetGeoTransform([-85,.01/n,0,34.5,0,-.01/n]);raster.SetProjection(s.ExportToWkt())
  assert gdal.RasterizeLayer(raster,[1],l,burn_values=[1])==0
  W=raster.ReadAsArray().reshape(120,n,120,n).mean(axis=(1,3))*np.cos(np.deg2rad(z['lat']))[:,None]
  for field in NAMES:
   for k,grid in enumerate(z[field]):
    ok=np.isfinite(grid)&(W>0);w=W[ok];g=grid[ok];area=w.sum()/W.sum()
    rows.append(dict(site=f['properties']['site'],name=f['properties']['name'],valid_utc=z[field+'_valid'][k],available_utc=z[field+'_archive'][k],product=field,native_unit=NAMES[field][1],mean_valid_area=round(float(np.average(g,weights=w)),3) if w.size else '',valid_area_fraction=round(area,4),fraction_area_at_or_above_quarter_in_15min=round(float(w[g>=6.35].sum()/W.sum()),4) if field=='RadarOnly_QPE_15M' else '',fraction_area_at_or_above_1_in_h_rate=round(float(w[g>=25.4].sum()/W.sum()),4) if field=='PrecipRate' else ''))
 write('upstream-rainfall.csv',rows)
if __name__=='__main__':main()
