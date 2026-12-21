"""Reported-location table; true as-available latest to 3h cues at occurrence and 15 min earlier. Descriptive only."""
import csv,json,sys
from pathlib import Path
import numpy as np
from osgeo import ogr,osr
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'rain'));from replay import W,E,S,N,sec,iso,Radar
T=('latest','age30','age60','h1','h3');cr=lambda n:list(csv.DictReader((P/n).open()));ge=lambda n:json.loads((P/n).read_text())['features'];ogrgeo=lambda f:ogr.CreateGeometryFromJson(json.dumps(f['geometry']))
def crs(e):s=osr.SpatialReference();s.ImportFromEPSG(e);s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);return s
trans=osr.CoordinateTransformation(crs(4326),crs(32617));warn=ge('warnings.geojson');bas=ge('../basins/basins.geojson');times={q['shift_id']:sec(q['start_utc']) for q in cr('../cohort/shifts.csv')};out=[]
def projected(g):v=g.Clone();v.Transform(trans);return v
def distance(p,g):return round(p.Distance(projected(g))/1000,3)
for r in cr('reports.csv'):
 if r['location_ordinal']!='1':continue
 sid=r['shift_id'];rad=Radar(sid);t=sec(r['impact_valid_utc']);x,y=float(r['lon']),float(r['lat']);p=ogr.Geometry(ogr.wkbPoint);p.AddPoint_2D(x,y);pm=projected(p);j=int(np.floor(round((x-W)*100,7)));i=int(np.floor(round((N-y)*100,7)));assert 0<=i<len(rad.lat) and 0<=j<len(rad.lon);bi=[(f['properties']['site'],ogrgeo(f)) for f in bas];memb=[site for site,g in bi if p.Intersects(g)];db,site=min((distance(pm,g.Boundary()),s) for s,g in bi)
 for l in [0,15]:
  ti=t-l*60;d,ok,v=rad.at(ti);vals,_,_=rad.depths(ti);adj=(slice(max(0,i-1),min(len(rad.lat),i+2)),slice(max(0,j-1),min(len(rad.lon),j+2)));ws=[(str(f['properties']['wfo'])+'-'+str(f['properties']['event']),ogrgeo(f)) for f in warn if f['properties']['shift_id']==sid and sec(f['properties']['begin_utc'])<=ti<sec(f['properties']['end_utc'])];dw=min((distance(pm,g.Boundary()) for e,g in ws),default=None);seen=list(np.flatnonzero((rad.archive<=ti)&(rad.valid<=ti)));burst=[k for k in seen if round(float(rad.mm[k,i,j]),5)>=6.35];inside=[k for k,g in ws if p.Intersects(g)];row=dict(shift_id=sid,report_id=r['report_id'],location=r['location'],impact_utc=r['impact_valid_utc'],bulletin_issue_utc=r['bulletin_issue_utc'],lag_min=l,within_shift=int(ti>=times[sid]),last_radar_end=v,grid_lon=rad.lon[j],grid_lat=rad.lat[i],valid_cell=int(ok[i,j]),warning=int(bool(inside)),inside_warning=';'.join(inside),nearest_warning_edge_km=dw,basins=';'.join(memb),nearest_basin_edge_km=db,nearest_edge_basin=site,minutes_since_quarter_in=round((ti-rad.valid[burst[-1]])/60,2) if burst else None,**{k+'_in':round(float(vals[k][i,j]),4) if np.isfinite(vals[k][i,j]) else None for k in ['latest','h1','h3']},**{k:int(d[k][i,j]) if ok[i,j] else None for k in T},**{k+'_adjacent_on_of_usable':f'{(d[k][adj]&ok[adj]).sum()}/{ok[adj].sum()}' for k in T});out.append(row)
cols='shift_id report_id location impact_utc bulletin_issue_utc lag_min within_shift last_radar_end grid_lon grid_lat valid_cell warning inside_warning nearest_warning_edge_km basins nearest_basin_edge_km nearest_edge_basin minutes_since_quarter_in latest_in h1_in h3_in'.split()+list(T)+[k+'_adjacent_on_of_usable' for k in T]
with (P/'point-check.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows(out)
print(len(out),'point/lag rows')
