"""Check frozen published geometries with an independent ellipsoidal area calculation and distance/support audit."""
from pathlib import Path
import hashlib,json,csv,math,itertools
from osgeo import ogr,osr
from pyproj import Geod
P=Path(__file__).resolve().parent;G=Geod(ellps='GRS80');ogr.UseExceptions();osr.UseExceptions()
def srs(n):
 s=osr.SpatialReference();s.ImportFromEPSG(n);s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);return s
tr=osr.CoordinateTransformation(srs(4326),srs(26917));rows=[];gs={}
features=json.loads((P/'basins.geojson').read_text())['features'];assert len(features)==10
for f in features:
 p=f['properties'];geom=f['geometry'];pieces=[geom['coordinates']] if geom['type']=='Polygon' else geom['coordinates'];area=sum(sum((1 if i==0 else -1)*abs(G.polygon_area_perimeter(*zip(*ring))[0])/2589988.110336 for i,ring in enumerate(poly)) for poly in pieces);assert .8<=area/p['area_mi2']<=1.2 and abs(area-p['polygon_area_mi2'])<.002
 g=ogr.CreateGeometryFromJson(json.dumps(geom));g.Transform(tr);pt=ogr.Geometry(ogr.wkbPoint);pt.AddPoint_2D(p['lon'],p['lat']);pt.Transform(tr);dist=g.Distance(pt);outlet_edge=g.Boundary().Distance(pt);gs[p['site']]=g
 rows.append(dict(site=p['site'],geodesic_area_mi2=round(area,5),distance_outside_polygon_m=round(dist,1),distance_to_boundary_m=round(outlet_edge,1)))
ov=[(a,b,gs[a].Intersection(gs[b]).Area()/min(gs[a].Area(),gs[b].Area()) if gs[a].Intersects(gs[b]) else 0) for a,b in itertools.combinations(gs,2)];assert max(p[2] for p in ov)<.01
out=dict(n_pairs=len(ov),maximum_fractional_overlap=max(p[2] for p in ov),max_distance_outside_m=max(r['distance_outside_polygon_m'] for r in rows),stations=rows,sources_sha256={n:hashlib.sha256((P/n).read_bytes()).hexdigest() for n in ['stations.csv','inventory.csv','select.py','basins.geojson','sources.json']});(P/'checks.json').write_text(json.dumps(out,indent=1)+'\n');print(out['maximum_fractional_overlap'],out['max_distance_outside_m'],max(r['distance_to_boundary_m'] for r in rows))
