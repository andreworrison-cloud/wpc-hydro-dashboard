"""Independent check of fractional basin means against exact native-cell polygon intersections (no quadrature).
Computes exact weights in the NWM grid's native projected coordinates, compared to the 16x16 sampling results.
"""
import csv,json,math
from pathlib import Path
from osgeo import gdal,ogr,osr
import numpy as np
P=Path(__file__).resolve().parent;gdal.UseExceptions();osr.UseExceptions();ogr.UseExceptions()
def boxgt(gt,r,c):
 x=gt[0]+gt[1]*c;y=gt[3]+gt[5]*r;w,h=gt[1],gt[5];a=ogr.Geometry(ogr.wkbLinearRing)
 for xp,yp in ((x,y),(x+w,y),(x+w,y+h),(x,y+h),(x,y)):a.AddPoint_2D(xp,yp)
 z=ogr.Geometry(ogr.wkbPolygon);z.AddGeometry(a);return z
def main():
 with (P/'context.csv').open() as f:reports=list(csv.DictReader(f))
 ss=sorted({x['shift_id'] for x in reports});ff=json.loads((P.parent/'basins'/'basins.geojson').read_text())['features'];source=osr.SpatialReference();source.ImportFromEPSG(4326);source.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);files={sid:gdal.Open(str(P/'fields'/f'{sid}.tif')) for sid in ss if (P/'fields'/f'{sid}.tif').is_file()};ds=next(iter(files.values()));crs=ds.GetSpatialRef();crs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);tr=osr.CoordinateTransformation(source,crs);ref=ds.GetGeoTransform();shape=(ds.RasterYSize,ds.RasterXSize);assert all(f.GetGeoTransform()==ref and (f.RasterYSize,f.RasterXSize)==shape for f in files.values());grid={s:d.ReadAsArray() for s,d in files.items()};lookup={(r['shift_id'],r['site']):r for r in reports};rows=[]
 for f in ff:
  sid=f['properties']['site'];geo=ogr.CreateGeometryFromJson(json.dumps(f['geometry']));geo.Transform(tr);geo=geo.MakeValid() if not geo.IsValid() else geo;lo,hi,bt,tp=geo.GetEnvelope();wt=np.zeros(shape);rows_rng=range(max(0,math.floor((tp-ref[3])/ref[5])),min(shape[0],math.ceil((bt-ref[3])/ref[5])));cols_rng=range(max(0,math.floor((lo-ref[0])/ref[1])),min(shape[1],math.ceil((hi-ref[0])/ref[1])));
  for i in rows_rng:
   for j in cols_rng:
    cell=boxgt(ref,i,j);wt[i,j]=geo.Intersection(cell).GetArea() if geo.Intersects(cell) else 0
  assert abs(wt.sum()/geo.GetArea()-1)<1e-6
  for shift,v in grid.items():
   ok=(wt>0)&(v>=0)&(v<=1000);den=wt[ok].sum();pct=100*den/wt.sum();exact=np.average(v[ok],weights=wt[ok])/10 if pct>=50 else None;refrow=lookup[(shift,sid)];rows.append(dict(shift_id=shift,site=sid,native_cells_intersected=int((wt>0).sum()),valid_area_exact_pct=round(pct,5),saturation_exact_pct=round(exact,5) if exact is not None else None,absolute_error_pp=round(abs(exact-float(refrow['nwm_sat_pct'])),5) if exact is not None else None))
 with (P/'exact-weight-check.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
 print('Maximum absolute difference, percentage points:',max(r['absolute_error_pp'] for r in rows if r['absolute_error_pp'] is not None))
if __name__=='__main__':main()
