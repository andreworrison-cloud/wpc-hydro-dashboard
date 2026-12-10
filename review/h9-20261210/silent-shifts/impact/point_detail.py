"""Descriptive archived rainfall and geography at each preliminary impact; no cue thresholds changed."""
import csv,json,sys
from pathlib import Path
import numpy as np
from osgeo import ogr,osr
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'rain'));from replay import Radar,sec,iso

def rows(p):
 with (P/p).open() as f:return list(csv.DictReader(f))
def point(x,y):
 p=ogr.Geometry(ogr.wkbPoint);p.AddPoint_2D(float(x),float(y));return p
def srs(e):
 s=osr.SpatialReference();s.ImportFromEPSG(e);s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);return s
s4=osr.CoordinateTransformation(srs(4326),srs(32615))
def projected(geom):
 g=geom.Clone();g.Transform(s4);return g
geo=lambda f:json.loads((P/f).read_text())['features'];geom=lambda f:ogr.CreateGeometryFromJson(json.dumps(f['geometry']))
def km(a,b):return round(projected(a).Distance(projected(b))/1000,3)
def toinch(x):return round(float(x)/25.4,4)
reports=rows('reports.csv');warnings=geo('warnings.geojson');bas=geo('../rain/basins.geojson');sites=rows('../flow/stations.csv');ground={(r['shift_id'],r['site']):r for r in rows('../ground/context.csv')};rowsout=[]
for r in reports:
 sid=r['shift_id'];t=sec(r['impact_valid_utc']);rad=Radar(sid);x,y=float(r['lon']),float(r['lat']);p=point(x,y);col=int(np.floor(round((x+90.59)*100,7)));row=int(np.floor(round((38.90-y)*100,7)));assert 1<=row<len(rad.lat)-1 and 1<=col<len(rad.lon)-1
 ix=np.flatnonzero((rad.archive<=t)&(rad.valid<=t));assert len(ix)>=12 and np.all(np.diff(ix)==1);a=rad.mm[ix,row-1:row+2,col-1:col+2];assert np.isfinite(a).all();v=rad.valid[ix];found=np.flatnonzero(a[:,1,1]>=6.35);nq=np.any(a>=6.35,axis=(1,2));imax=int(np.argmax(a[:,1,1]));high=np.unravel_index(np.argmax(a),a.shape);sp=[(f['properties']['event'],geom(f)) for f in warnings if f['properties']['shift_id']==sid and sec(f['properties']['begin_utc'])<=t<sec(f['properties']['end_utc'])];nearest=min(((km(p,g.Boundary()),e,p.Intersects(g)) for e,g in sp), default=None);basin_ids=[f['properties']['site'] for f in bas if geom(f).Intersects(p)];basindist=sorted((km(p,geom(f).Boundary()),f['properties']['site'],f['properties']['name']) for f in bas);outletdist=sorted((km(p,point(s['lon'],s['lat'])),s['site'],s['name']) for s in sites)
 rr=dict(report_id=r['report_id'],location=r['location'],reported_valid=r['impact_valid_utc'],first_issued=r['bulletin_issue_utc'],reported_lon=x,reported_lat=y,native_center_lon=float(rad.lon[col]),native_center_lat=float(rad.lat[row]),earliest_examined_quarter_hour_end=iso(v[0]),latest_end=iso(v[-1]),latest_archived=iso(rad.archive[ix[-1]]),latest_15min_in=toinch(a[-1,1,1]),latest_neighborhood_max15_in=toinch(np.max(a[-1])),last_quarter_inch_time=(iso(v[found[-1]]) if len(found) else None),last_quarter_inch_age_min=(round((t-v[found[-1]])/60,2) if len(found) else None),max_examined_point15_in=toinch(a[imax,1,1]),first_max_examined_point15_end=iso(v[imax]),max_examined_3x3_15in=toinch(a[high]),first_max_3x3_end=iso(v[high[0]]),last_qualifying_3x3_end=iso(v[np.flatnonzero(nq)[-1]]) if nq.any() else None,native_recent_60min_qualifying_neighbors=int(np.any(a[v>=t-3600]>=6.35,axis=0).sum()),active_warnings_containing_point=[e for e,g in sp if p.Intersects(g)],nearest_active_warning_boundary_km=nearest[0] if nearest else None,nearest_active_warning_number=nearest[1] if nearest else None,inside_nearest_warning=bool(nearest[2]) if nearest else False,member_basins=[dict(site=i,name=ground[(sid,i)]['name'],pre_shift_sat_pct=float(ground[(sid,i)]['nwm_sat_pct']),impervious_pct=float(ground[(sid,i)]['imperv_pct'])) for i in basin_ids],nearest_basin_boundary=dict(km=basindist[0][0],site=basindist[0][1],name=basindist[0][2]),nearest_gauged_outlet=dict(site=outletdist[0][1],name=outletdist[0][2],km=outletdist[0][0],catchment_contains_point=outletdist[0][1] in basin_ids))
 for h in [1,3]:
  # Sum nonoverlapping original quarter-hours ending at latest valid analysis; capture spatial maxima over the same exact window, not totals of moving maxima.
  j=a[-h*4:];grid=j.sum(axis=0);rr[f'trailing_{h}h']=dict(start=iso(v[-1]-h*3600),end=iso(v[-1]),point_in=toinch(grid[1,1]),neighborhood_min_in=toinch(grid.min()),neighborhood_max_in=toinch(grid.max()))
 rowsout.append(rr)
(P/'point-detail.json').write_text(json.dumps(rowsout,indent=2)+'\n');print(json.dumps(rowsout,indent=2))
