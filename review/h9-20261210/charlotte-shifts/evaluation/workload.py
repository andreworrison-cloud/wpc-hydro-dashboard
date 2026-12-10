"""Measure archive-eligible rain memory and active-warning footprint one minute at a time. Uses GDAL/NumPy."""
import csv,json,sys
from pathlib import Path
from functools import lru_cache
import numpy as np
from osgeo import gdal,osr,ogr
gdal.UseExceptions();osr.UseExceptions()
P=Path(__file__).resolve().parent;root=P.parent;sys.path.insert(0,str(root/'rain'))
from replay import Radar,sec,iso,W,E,S,N
BASE=('latest','age30','age60','h1','h3');NAMES=(*BASE,'duration_outside_age60','warning');COLS=(*NAMES,*(k+'_outside_warning' for k in NAMES[:-1]))
def rows(p):
 with (root/p).open() as f:return list(csv.DictReader(f))
def write(name,data,cols=None):
 with (P/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=cols or list(data[0]));w.writeheader();w.writerows(data)
def raster(polys,xx,yy):
 s=osr.SpatialReference();s.ImportFromEPSG(4326);s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
 g=gdal.GetDriverByName('MEM').Create('',len(xx),len(yy),1,gdal.GDT_Byte);g.SetGeoTransform((W,.01,0,N,0,-.01));g.SetProjection(s.ExportToWkt());ds=ogr.GetDriverByName('Memory').CreateDataSource('');l=ds.CreateLayer('polygons',srs=s)
 for poly in polys:
  f=ogr.Feature(l.GetLayerDefn());f.SetGeometry(poly);l.CreateFeature(f)
 if polys:assert gdal.RasterizeLayer(g,[1],l,burn_values=[1])==0
 return g.ReadAsArray().astype(bool)
def main():
 wpolys=json.loads((root/'impact/warnings.geojson').read_text())['features'];reports=rows('impact/reports.csv');checks=[];allmins=[];summ=[]
 for sh in rows('cohort/shifts.csv'):
  sid=sh['shift_id'];start=sec(sh['start_utc']);end=sec(sh['end_utc']);rad=Radar(sid);xx,yy=rad.lon,rad.lat;assert len(xx)*len(yy)==4225 and end-start==21600
  pp=[(sec(y['begin_utc']),sec(y['end_utc']),ogr.CreateGeometryFromJson(json.dumps(f['geometry']))) for f in wpolys if (y:=f['properties'])['shift_id']==sid];seen=set();toread={}; nr=0
  for r in sorted([r for r in reports if r['shift_id']==sid],key=lambda r:(r['impact_valid_utc'],r['report_id'])):
   x,y=float(r['lon']),float(r['lat']);t=sec(r['impact_valid_utc']);assert start<=t<end and t%60==0
   if (x,y) in seen or not (W<=x<E and S<y<=N):continue
   seen.add((x,y));nr+=1;pt=ogr.Geometry(ogr.wkbPoint);pt.AddPoint_2D(x,y)
   i,j=int(np.floor(round((N-y)*100,7))),int(np.floor(round((x-W)*100,7)));assert 0<=i<len(yy) and 0<=j<len(xx)
   for lag in [0,15]:
    s=t-lag*60
    row=dict(shift_id=sid,report_id=r['report_id'],impact_valid_utc=r['impact_valid_utc'],bulletin_issue_utc=r.get('bulletin_issue_utc',''),lag_min=lag,within_shift=int(s>=start),radar_valid=0,**{k:'' for k in NAMES});checks.append(row)
    if s>=start:toread.setdefault(s,[]).append((row,i,j,pt))
  @lru_cache(None)
  def warnmask(ix):return raster([pp[i][2] for i in ix],xx,yy)
  sm=[];ever={k:np.zeros((len(yy),len(xx)),bool) for k in NAMES};fresh=[]
  for n in range(360):
   t=start+n*60;d,ok,v=rad.at(t);ix=tuple(i for i,(a,b,_) in enumerate(pp) if a<=t<b);d['duration_outside_age60']=(d['h1']|d['h3'])&~d['age60'];d['warning']=warnmask(ix);row=dict(shift_id=sid,utc=iso(t),latest_valid_utc=v or '',usable_cells=int(ok.sum()));row.update({k:int((ok&d[k]).sum()) for k in NAMES});row.update({k+'_outside_warning':int((ok&d[k]&~d['warning']).sum()) for k in NAMES[:-1]});sm.append(row)
   for k in NAMES:ever[k]|=d[k]&ok
   for rec,i,j,pt in toread.get(t,[]):
    rec['warning']=int(any(pp[w][2].Intersects(pt) for w in ix));rec['radar_valid']=int(ok[i,j]);rec.update({k:int(d[k][i,j]) if ok[i,j] else '' for k in NAMES[:-1]})
   if ok.any():fresh.append(round((t-sec(v))/60,2))
  smrow=dict(shift_id=sid,reports=nr,usable_cell_minutes=sum(r['usable_cells'] for r in sm),possible_cell_minutes=360*4225,**{k:sum(r[k] for r in sm) for k in COLS},**{k+'_cells_ever':int(ever[k].sum()) for k in NAMES},max_usable_radar_age_min=max(fresh) if fresh else None);allmins.extend(sm);summ.append(smrow)
 write('minutes.csv',allmins);write('shift-workload.csv',summ);write('report-checks.csv',checks,['shift_id','report_id','impact_valid_utc','bulletin_issue_utc','lag_min','within_shift','radar_valid',*NAMES]);
 total={k:sum(s[k] for s in summ) for k in ('usable_cell_minutes','possible_cell_minutes','reports',*COLS)};total['coverage']={str(lag):dict(usable=sum(r['radar_valid'] for r in checks if r['lag_min']==lag),in_shift=sum(r['within_shift'] for r in checks if r['lag_min']==lag),**{k:sum(r[k] for r in checks if r['lag_min']==lag and r['radar_valid']) for k in NAMES}) for lag in (0,15)};(P/'workload.json').write_text(json.dumps(total,indent=2)+'\n');print(total)
if __name__=='__main__':main()
