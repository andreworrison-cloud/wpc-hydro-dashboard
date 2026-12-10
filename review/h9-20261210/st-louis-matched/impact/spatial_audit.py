"""Associate rounded report points with basin boundaries and active FFW revisions.
Run from this directory: /usr/bin/python3 spatial_audit.py  (GDAL/OGR with GEOS).
"""
import csv,json
from pathlib import Path
from osgeo import ogr,osr
o=Path(__file__).resolve().parent
def openfc(p):return json.loads(p.read_text())['features']
def rd(p):return list(csv.DictReader(p.open()))
def save(name,rows):
 with (o/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def geo(geom):return ogr.CreateGeometryFromJson(json.dumps(geom))
def gproj(n):
 s=osr.SpatialReference();s.ImportFromEPSG(n);s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);return s
trans=osr.CoordinateTransformation(gproj(4326),gproj(5070))
def project(g): h=g.Clone();h.Transform(trans);return h
def shape(f):return dict(f['properties'],g=project(geo(f['geometry'])))
basins=[shape(f) for f in openfc(o.parent/'gauges'/'basins.geojson')]
warns=[shape(f) for f in openfc(o/'warning_polygons.geojson')]
eligible={v['site']:v['eligible'] for v in rd(o.parent/'gauges'/'response.csv')};pts=rd(o/'reports.csv');out=[]
for r in pts:
 x,y=float(r['lon']),float(r['lat']);p=project(geo({'type':'Point','coordinates':[x,y]})); b=[b for b in basins if p.Intersects(b['g'])];s=r['impact_valid_utc'];j=r['bulletin_issue_utc']; active=lambda t:[w for w in warns if w['begin_utc']<=t<w['end_utc'] and p.Intersects(w['g'])]
 dist=[(p.Distance(z['g'].Boundary()),z['site']) for z in basins]
 out.append(dict(report_id=r['report_id'],inside_rain_domain=int(-91.3<=x< -89.6 and 38.0<y<=39.3),sites=';'.join(z['site'] for z in b),eligible_sites=';'.join(z['site'] for z in b if eligible[z['site']]=='1'),within_750m_of_any_basin_boundary=int(min(dist)[0]<=750),events_at_impact=';'.join(str(w['event']) for w in active(s)),events_at_first_bulletin=';'.join(str(w['event']) for w in active(j)),emergency_at_impact=int(any(w['emergency'] for w in active(s)))))
save('report_spatial.csv',out)
cuts=['07:04','08:00','08:09','08:36','09:37','10:00','12:00','14:26','16:00']
br=[]
for b in basins:
 seen={r['report_id'] for r in out if b['site'] in r['sites'].split(';')}
 selected=[r for r in pts if r['report_id'] in seen];wrows=[]
 for cut in cuts:
  t='2022-07-26T'+cut+':00Z';wa=[w for w in warns if w['begin_utc']<=t<w['end_utc'] and b['g'].Intersects(w['g'])]
  def frac(ws):
   if not ws:return 0
   g=ws[0]['g'].Clone()
   for v in ws[1:]:g=g.Union(v['g'])
   return round(100*g.Intersection(b['g']).GetArea()/b['g'].GetArea(),2)
  wrows.append(dict(site=b['site'],eligible=eligible[b['site']],desk_utc=t,n_retro_report_records=len(selected),n_retro_report_coords=len({(r['lon'],r['lat']) for r in selected}),n_report_records_already_issued=sum(r['bulletin_issue_utc']<=t for r in selected),n_report_coords_already_issued=len({(r['lon'],r['lat']) for r in selected if r['bulletin_issue_utc']<=t}),pct_basin_currently_warned=frac(wa),pct_basin_currently_emergency=frac([w for w in wa if w['emergency']])))
 br.extend(wrows)
save('basin_benchmarks.csv',br)
sm=[t for t,r in zip(out,pts) if t['inside_rain_domain']];smids={r['report_id'] for r in sm};subset=[r for r in pts if r['report_id'] in smids]
print('Full rain domain reports, coordinates, spatial intersection',len(sm),len({(r['lon'],r['lat']) for r in subset}),sum(bool(r['sites']) for r in sm))
print('In eligible basins',sum(bool(r['eligible_sites']) for r in sm));print('Full rain domain in active FFW at impact, in emergency',sum(bool(r['events_at_impact']) for r in sm),sum(r['emergency_at_impact'] for r in sm))
for c in cuts:
 t='2022-07-26T'+c+':00Z';print(c,'reports valid/issued',sum(r['impact_valid_utc']<=t for r in subset),sum(r['bulletin_issue_utc']<=t for r in subset))
