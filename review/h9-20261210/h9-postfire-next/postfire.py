"""Evaluate archival CDEC endpoint differences and USGS/secondary basin references. No receipts."""
from pathlib import Path
import sys
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'next'))
sys.path.insert(0,str(P))
from datetime import datetime,timedelta,timezone
from zoneinfo import ZoneInfo
import csv,json,hashlib,collections,zipfile,io,xml.etree.ElementTree as ET
import numpy as np
from osgeo import ogr
from acquire import *
import build as b
R=P/'raw';OUT=P/'publish'
read=lambda p:json.loads(p.read_text())
def geom(f):return ogr.CreateGeometryFromJson(json.dumps(f['geometry']))
def source(k):
 p=R/k;j=read(R/(k+'.json'));assert hashlib.sha256(p.read_bytes()).hexdigest()==j['sha256'];return read(p)
def num(x):return round(float(x),5)
official={k:source(k+'-layer2')['features'] for k in ('eat2025','pal2025','brd2024')}
secondary=source('data-layer-fc656c1fff824253b1b5ebe6c4de4613')['features']
copies=source('data-layer-8cb9796b507f458cbbd4cf82d06a2971')['features']
assert {x['properties']['Segment_ID'] for x in secondary}=={x['properties']['Segment_ID'] for x in copies}
for k in official:assert all(f['properties']['fire_id']==k for f in official[k])
# compare geometries using actual intersection; degree-area ratios are local unitless overlap measures
official_geoms={k:[geom(f) for f in fs] for k,fs in official.items()}
home=P.parent/'next/raw/la-20261201';start=utc('2026-12-01T12:00:00Z');end=start+6*H;obs=[];gt=None
for j in range(1,25):
 k=f'q{j:02}'
 with np.load(home/(k+'.npz')) as d:
  m=json.loads(d['meta'].item());assert m['sha256']==b.sha(home/(k+'.gz')) and utc(m['valid'])==start+j*H/4 and m['product']=='RadarOnly_QPE_15M'
  if gt is None:gt=d['transform']
  assert np.array_equal(gt,d['transform']);obs.append(d['mm'])
obs=np.array(obs);ny,nx=obs.shape[1:];x,dx,_,y,_,dy=gt
rows=[];matches={};polys=[]
for f in secondary:
 p=f['properties'];g=geom(f);hits=[]
 for o,og in zip(official['eat2025'],official_geoms['eat2025']):
  if not g.Intersects(og):continue
  i=g.Intersection(og).GetArea();u=g.GetArea()+og.GetArea()-i;hits.append((i/u,o))
 iou,o=max(hits,key=lambda a:a[0]);op=o['properties'];match=iou>=.98 and p['P_40mmh_LG']==op['BP_Legend'];sid=p['Segment_ID']
 w=b.weights(f['geometry'],gt,(ny,nx),120);nn=int((w>0).sum());eff=1/np.sum(w*w) if nn else None;row=dict(segment=sid,official_object=op['OBJECTID'],iou=num(iou),probability_40_match=p['P_40mmh_LG']==op['BP_Legend'],matched_geometry_and_category=match,official_version=op['version'],official_probability_at_40mmh=op['BP_Legend'],secondary_I15_50_mm_h=p['I15_50'],secondary_I30_50_mm_h=p['I30_50'],secondary_I15_75_mm_h=p['I15_75'],secondary_I30_75_mm_h=p['I30_75'],area_km2=p['Area_km2'],burn_ratio=p['BurnRatio'],radar_cells=nn,effective_cells=num(eff)if eff else None)
 for n in (1,2,4,12):
  a=[(b.rowmean(obs[j-n+1:j+1].sum(axis=0),w),j) for j in range(n-1,24)]
  vals=[(v[0],j,v[1]) for v,j in a if v[0] is not None];pk=max(vals,default=(None,None,None));row[f'radar_peak_{n*15}m_mm']=pk[0];row[f'radar_peak_{n*15}m_mm_h']=num(pk[0]*4/n)if pk[0] is not None else None;row[f'radar_peak_{n*15}m_end']=iso(start+(pk[1]+1)*H/4)if pk[1] is not None else None;row[f'radar_peak_{n*15}m_coverage_pct']=pk[2];row[f'radar_valid_{n*15}m_windows']=len(vals)
  if n in (1,2):row[f'ratio_{n*15}m_secondary_I50']=num(pk[0]*4/n/p[f'I{n*15}_50'])if pk[0] is not None and match else None
 rows.append(row);matches[op['OBJECTID']]=(sid,match,p);polys.append(dict(type='Feature',geometry=f['geometry'],properties=row))
b.save('eaton-basin-reference.csv',rows)
(OUT/'eaton-basin-reference.geojson').write_text(json.dumps(dict(type='FeatureCollection',features=polys),separators=(',',':'))+'\n')
# CDEC observed counter values only; no synthetic zero or interpolation. Local PST converted by IANA zone.
inv={r[0]:r for r in read(OUT/'cdec-inventory.json')};grows=[];gsummary=[];stationjoins=[]
for st,fk in [('XWP','eat2025'),('XFA','pal2025'),('XKZ','brd2024')]:
 r=inv[st];lon,lat=map(float,r[4:6]);pt=ogr.Geometry(ogr.wkbPoint);pt.AddPoint_2D(lon,lat)
 hit=[]
 for f,g in zip(official[fk],official_geoms[fk]):
  if g.Intersects(pt):hit.append(f)
 for f in hit:
  prop=f['properties'];z=matches.get(prop['OBJECTID']);stationjoins.append(dict(station=st,fire=fk,official_object=prop['OBJECTID'],version=prop['version'],scenario_probability=prop['BP_Legend'],secondary_segment=z[0]if z and z[1] else None,secondary_I15_50=z[2]['I15_50']if z and z[1] else None,secondary_I30_50=z[2]['I30_50']if z and z[1] else None))
 if not hit:stationjoins.append(dict(station=st,fire=fk,reason='No official basin contains gauge; no threshold attribution'))
 p=R/f'gauge-{st}-E';j=read(R/(p.name+'.json'));assert b.sha(p)==j['sha256'];vals={}
 with p.open() as ff:
  for a in csv.DictReader(ff):
   assert a['STATION_ID']==st and a['SENSOR_NUMBER']=='2' and a['UNITS']=='INCHES' and a['DURATION']=='E'
   t=datetime.strptime(a['DATE TIME'],'%Y%m%d %H%M').replace(tzinfo=ZoneInfo('America/Los_Angeles')).astimezone(timezone.utc)
   try:v=float(a['VALUE'])
   except ValueError:v=None
   vals.setdefault(t,[]).append((v,a['DATA_FLAG'].strip()))
 vals={t:v[0] if len(set(v))==1 else (None,'conflict') for t,v in vals.items()}
 iy=int(np.floor((lat-y)/dy));ix=int(np.floor((lon-x)/dx));assert 0<=iy<ny and 0<=ix<nx
 for n in (1,2,4,12,24):
  rr=[]
  for q in range(n,25):
   t=start+q*H/4;s=t-n*H/4;seq=sorted((tt,v) for tt,v in vals.items() if s<=tt<=t);flags=any(v[0] is None or v[1] for tt,v in seq);reset=any(a[1][0] is not None and bb[1][0] is not None and bb[1][0]<a[1][0] for a,bb in zip(seq,seq[1:]));amount=None;gap=max(((bb[0]-a[0]).total_seconds()/60 for a,bb in zip(seq,seq[1:])),default=None)
   if s in vals and t in vals and not flags and not reset:amount=num(vals[t][0]-vals[s][0])
   radar=obs[q-n:q,iy,ix].sum()/25.4;row=dict(station=st,fire=fk,lon=lon,lat=lat,duration_m=n*15,from_utc=iso(s),end_utc=iso(t),gauge_in=amount,radar_point_in=num(radar) if np.isfinite(radar) else None,largest_counter_gap_m=gap,exact_endpoints=s in vals and t in vals,flag_or_conflict=flags,reset=reset,approval='not supplied by archive',official_containing_basins=len(hit));grows.append(row);rr.append(row)
  vv=[r for r in rr if r['gauge_in'] is not None];peak=max(vv,key=lambda r:r['gauge_in'])if vv else None;gsummary.append(dict(station=st,fire=fk,duration_m=n*15,valid_pairs=len(vv),possible_pairs=len(rr),largest_sampled_gauge_in=peak['gauge_in']if peak else None,ending_utc=peak['end_utc']if peak else None,radar_point_same_interval_in=peak['radar_point_in']if peak else None,radar_point_max_in=max((rrr['radar_point_in'] for rrr in rr if rrr['radar_point_in'] is not None),default=None),official_containing_basins=len(hit)))
for k,z in [('cdec-intervals.csv',grows),('cdec-summary.csv',gsummary),('cdec-basin-join.csv',stationjoins)]:b.save(k,z)
# Official categories, source version inventory (not numeric threshold).
(OUT/'official-basin-inventory.json').write_text(json.dumps([dict(fire=k,count=len(fs),versions=sorted({f['properties']['version'] for f in fs}),probability_categories=dict(collections.Counter(f['properties']['BP_Legend'] for f in fs))) for k,fs in official.items()],indent=2)+'\n')
print('matched',sum(r['matched_geometry_and_category'] for r in rows),'of',len(rows),'min iou',min(r['iou']for r in rows));print('station joins',stationjoins);print('gauge summary',gsummary)
