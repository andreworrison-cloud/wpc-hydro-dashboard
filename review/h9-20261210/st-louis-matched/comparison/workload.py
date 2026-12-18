"""Issue-time-aware desk cue footprint and event-time point check. Python with NumPy, GDAL/OGR."""
import csv,json
from datetime import datetime,timedelta,timezone
from functools import lru_cache
from pathlib import Path
from osgeo import ogr,gdal,osr
import numpy as np
ROOT=Path(__file__).resolve().parent.parent;OUT=ROOT/'comparison';P='RadarOnly_QPE_15M';T0=datetime(2022,7,26,tzinfo=timezone.utc)
def minute(s): return (datetime.fromisoformat(str(s).replace('Z','+00:00'))-T0).total_seconds()/60
def iso(t):return (T0+timedelta(minutes=t)).isoformat().replace('+00:00','Z')
def write(name,rows):
 with (OUT/name).open('w',newline='') as f:
  w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
def main():
 z=np.load(ROOT/'rain/native-crops.npz');xx=z['lon'];yy=z['lat'];xmin,xmax,ymin,ymax=-90.59,-90.07,38.40,38.90
 xi=np.where((xx>=xmin)&(xx<xmax))[0];yi=np.where((yy>=ymin)&(yy<ymax))[0];x=xx[xi];y=yy[yi];data=z[P][:,yi][:,:,xi].astype('f8');v=np.array(list(map(minute,z[P+'_valid'])));pub=np.array([minute(t) if t else np.inf for t in z[P+'_archive']]);assert np.all(np.diff(v)==15) and np.all(pub>=v);shape=data.shape[1:];cells=shape[0]*shape[1]
 lookup=json.loads((ROOT/'impact/warning_polygons.geojson').read_text())['features'];polys=[(minute(f['properties']['begin_utc']),minute(f['properties']['end_utc']),ogr.CreateGeometryFromJson(json.dumps(f['geometry']))) for f in lookup]
 @lru_cache(None)
 def mask(indices):
  ds=gdal.GetDriverByName('MEM').Create('',len(x),len(y),1,gdal.GDT_Byte);ds.SetGeoTransform((x[0]-.005,.01,0,y[0]+.005,0,-.01));s=osr.SpatialReference();s.ImportFromEPSG(4326);s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);ds.SetProjection(s.ExportToWkt());o=ogr.GetDriverByName('Memory').CreateDataSource('');l=o.CreateLayer('w',srs=s)
  for i in indices:
   f=ogr.Feature(l.GetLayerDefn());f.SetGeometry(polys[i][2]);l.CreateFeature(f)
  if indices:assert gdal.RasterizeLayer(ds,[1],l,burn_values=[1])==0
  return ds.ReadAsArray().astype(bool)
 def warnings(t):return tuple(i for i,(a,b,p) in enumerate(polys) if a<=t<b)
 def cues(t):
  latest=np.flatnonzero((pub<=t)&(v<=t));i=latest[-1];age=t-v[i];d={};goods=[]
  for key,lim in [('latest',None),('age30',30),('age60',60)]:
   ix=np.array([i]) if lim is None else np.where((v>=t-lim)&(v<=t))[0];ix=ix[pub[ix]<=t];a=data[ix];valid=np.isfinite(a).all(axis=0) if len(a) else np.zeros(shape,bool)
   # Require each expected frame between the earliest relevant and the latest archived field; allow a fresh pending update.
   if age>22 or (len(ix)>1 and np.any(np.diff(ix)>1)):valid[:]=False
   d[key]=np.any(a>=6.35,axis=0)&valid;goods.append(valid)
  return d,np.logical_and.reduce(goods),v[i]
 counts=[];by_min={};names=['latest','age30','age60','warning']
 for t in range(345,960):
  d,good,valid=cues(t);d['warning']=mask(warnings(t));by_min[t]=(d,good)
  if t<360:continue
  row=dict(utc=iso(t),radar_valid_utc=iso(valid),valid_cells=int(good.sum()));row.update({k:int((good&d[k]).sum()) for k in names});row.update({k+'_outside_warning':int((good&d[k]&~d['warning']).sum()) for k in names[:3]});counts.append(row)
 with (ROOT/'impact/reports.csv').open() as f:reports=list(csv.DictReader(f))
 reports=sorted(reports,key=lambda r:(r['impact_valid_utc'],r['bulletin_issue_utc'],r['report_id']));seen=set();rows=[]
 for r in reports:
  lon=float(r['lon']);lat=float(r['lat']);pt=(lat,lon);t=int(minute(r['impact_valid_utc']));
  if pt in seen or not (360<=t<960 and xmin<=lon<xmax and ymin<=lat<ymax):continue
  seen.add(pt);i=min(len(y)-1,max(0,int(np.floor((y[0]+.005-lat)*100+1e-9))));j=min(len(x)-1,max(0,int(np.floor((lon-x[0]+.005)*100+1e-9))));point=ogr.Geometry(ogr.wkbPoint);point.AddPoint_2D(lon,lat)
  row={k:r[k] for k in ('report_id','location','lon','lat','impact_valid_utc','bulletin_issue_utc')};row.update(grid_lon=x[j],grid_lat=y[i]);
  for lag in [0,15]:
   s=t-lag;d,good=by_min[s];assert good[i,j];suffix='_at' if lag==0 else '_15min_before';row.update({k+suffix:int(d[k][i,j]) for k in names[:3]});row['warning'+suffix]=int(any(polys[w][2].Intersects(point) for w in warnings(s)))
  rows.append(row)
 assert len(rows)>0 and len(counts)==600;write('minute-workload.csv',counts);write('report-cue-check.csv',rows)
 den=sum(r['valid_cells'] for r in counts); cols=names+[n+'_outside_warning' for n in names[:3]];summ=dict(bounds=[xmin,ymin,xmax,ymax],minutes=600,cells_per_minute=cells,usable_cell_minutes=den,maximum_possible=cells*600,report_locations=len(rows),cell_minutes={n:sum(r[n] for r in counts) for n in cols},reported_locations_highlighted={k:sum(row[k] for row in rows) for k in (n+s for s in ('_at','_15min_before') for n in names)})
 (OUT/'workload.json').write_text(json.dumps(summ,indent=2)+'\n');print(json.dumps(summ,indent=2))
if __name__=='__main__':main()
