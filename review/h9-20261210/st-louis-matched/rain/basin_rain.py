"""Mean QPE over actual upstream polygons; missing QPE is never replaced with zero."""
from pathlib import Path
import argparse,csv,json
import numpy as np
from osgeo import gdal,ogr,osr
from fetch_radar import W,E,S,N,NC,NR,ROOT,q,r,m,o
gdal.UseExceptions()
def write(name,rows):
 if not rows:return
 with (ROOT/name).open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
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
def main():
 ap=argparse.ArgumentParser();ap.add_argument('basins',type=Path);ap.add_argument('--id',default='site');args=ap.parse_args()
 geo=json.loads(args.basins.read_text());series=[];sums=[];z=np.load(ROOT/'native-crops.npz');lat=z['lat']
 def timegrid(n,h):
  k=np.flatnonzero(z[n+'_valid']==f'2022-07-26T{h:02}:00:00Z');assert k.size==1;return z[n][k[0]]
 total=sum(timegrid(o,h) for h in (6,12,18));alternate=timegrid(m,12)+timegrid(o,18);frame_ends=z[q+'_valid'];archives=z[q+'_archive'];coords=[];qvals=z[q];qok=[i for i,t in enumerate(frame_ends) if '00:00:00Z'<str(t)[11:]<='18:00:00Z'];assert len(qok)==72
 for feature in geo['features']:
  props=feature['properties'];site=str(props[args.id]);w=polygon_weights(feature['geometry'],40,lat);wc=polygon_weights(feature['geometry'],20,lat);mean,coverage,_=sampling(total,w)
  alternate_mean,_,_=sampling(alternate,w);coarse_mean,_,_=sampling(total,wc);rval=[];covall=[];v15=[];m15=[]
  for i in qok:
   mm,cv,frac=sampling(qvals[i],w)
   v15.append(mm);m15.append(sampling(qvals[i],wc)[0]);covall.append(cv)
   series.append(dict(site=site,valid_utc=frame_ends[i],archive_utc=archives[i],upstream_mean_mm=round(mm,4),valid_area_fraction=round(cv,5),valid_area_fraction_above_quarter_in=round(frac,5)))
  k=int(np.nanargmax(v15));qsum,cvsum,_=sampling(np.sum(qvals[qok],axis=0),w)
  for v in z[r]:
   rv,_,_=sampling(v,w);rval.append(rv)
  sums.append(dict(site=site,pass2_00_18_in=round(mean/25.4,4),pass2_common_valid_area_fraction=round(coverage,5),peak_basin_mean_15min_in=round(v15[k]/25.4,4),peak_15min_valid_utc=frame_ends[qok[k]],peak_15min_archive_utc=archives[qok[k]],min_quarter_hour_valid_area_fraction=round(min(covall),5),valid_quarter_hours=sum(bool(np.isfinite(v)) for v in v15),sum_radar_q15_00_18_in=round(qsum/25.4,4),radar_sum_common_valid_area_fraction=round(cvsum,5),pass2_alt_12h_plus_6h_in=round(alternate_mean/25.4,4),rqi_hourly_min_upstream_mean=round(float(np.nanmin(rval)),4),pass2_depth_sensitivity_to_subpixels_in=round(abs(coarse_mean-mean)/25.4,5),peak_15min_sensitivity_to_subpixels_in=round(abs(np.nanmax(m15)-v15[k])/25.4,5)))
 write('basin-rain-series.csv',series);write('basin-exposure.csv',sums);print(sums)
if __name__=='__main__':main()
