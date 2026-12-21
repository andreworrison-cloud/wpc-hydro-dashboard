"""Inspect report-location rounding sensitivity around archive-time radar cues. Does not change primary counts."""
import csv,sys,json
from pathlib import Path
import numpy as np
from osgeo import ogr
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'rain'));from replay import Radar,sec
out=[];f=json.loads((P/'warnings.geojson').read_text())['features']
for r in csv.DictReader((P/'reports.csv').open()):
 sid=r['shift_id'];rad=Radar(sid);y,x=float(r['lat']),float(r['lon']);col=int(np.floor(round((x+90.59)*100,7)));row=int(np.floor(round((38.90-y)*100,7)));assert 1<=row<len(rad.lat)-1 and 1<=col<len(rad.lon)-1
 for lag in (15,0):
  t=sec(r['impact_valid_utc'])-lag*60;p=ogr.Geometry(ogr.wkbPoint);p.AddPoint_2D(x,y);active=[v['properties']['event'] for v in f if v['properties']['shift_id']==sid and sec(v['properties']['begin_utc'])<=t<sec(v['properties']['end_utc']) and ogr.CreateGeometryFromJson(json.dumps(v['geometry'])).Intersects(p)];d,good,valid=rad.at(t);assert good[row-1:row+2,col-1:col+2].all()
  ix=np.flatnonzero((rad.archive<=t)&(rad.valid<=t));i=ix[-1];tra=rad.mm[ix,row-1:row+2,col-1:col+2];med=np.median(tra,axis=(1,2));rr=dict(shift_id=sid,report_id=r['report_id'],location=r['location'],minutes_before_stated_impact=lag,latest_available_valid=valid,warning_numbers=';'.join(map(str,active)))
  for key,lim in [('latest',None),('age30',30),('age60',60)]:
   rr[key+'_cell']=int(d[key][row,col]);rr[key+'_flagged_of_9']=int(d[key][row-1:row+2,col-1:col+2].sum());codes=med[-1:] if lim is None else med[rad.valid[ix]>=t-lim*60];rr[key+'_3x3median']=int(np.any(codes>=6.35))
  out.append(rr)
with (P/'point-sensitivity.csv').open('w',newline='') as o:
 w=csv.DictWriter(o,list(out[0]));w.writeheader();w.writerows(out)
