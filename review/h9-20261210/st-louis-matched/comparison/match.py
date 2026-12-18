"""Enumerate pairs using fixed input-only rules; attach outlet outcomes only after ranking. Run with NumPy/OGR/GEOS."""
import csv,json,math,itertools
from pathlib import Path
from osgeo import ogr,osr
ROOT=Path(__file__).resolve().parent.parent; OUT=ROOT/'comparison'
def csvrows(path):
 with (ROOT/path).open() as f:return list(csv.DictReader(f))
def write(name,rows):
 with (OUT/name).open('w',newline='') as f:
  w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
def ratio(a,b):return max(a,b)/min(a,b)
def upstream_geo():
 def srs(code):
  s=osr.SpatialReference();s.ImportFromEPSG(code);s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);return s
 tf=osr.CoordinateTransformation(srs(4326),srs(5070));out={}
 for f in json.loads((ROOT/'gauges/basins.geojson').read_text())['features']:
  g=ogr.CreateGeometryFromJson(json.dumps(f['geometry']));g.Transform(tf)
  if not g.IsValid():g=g.MakeValid()
  out[f['properties']['site']]=g
 return out
def main():
 geo=upstream_geo();q={r['site']:r for r in csvrows('gauges/response.csv')};rain={r['site']:r for r in csvrows('rain/basin-exposure.csv')};pairs=[]; eligible=[s for s in sorted(q) if q[s]['eligible']=='1' and s in geo and s in rain and float(rain[s]['pass2_common_valid_area_fraction'])>=.90 and float(rain[s]['min_quarter_hour_valid_area_fraction'])>=.90 and int(rain[s]['valid_quarter_hours'])==72 and float(rain[s]['peak_basin_mean_15min_in'])>0]; wet=[s for s in eligible if float(rain[s]['pass2_00_18_in'])>=2];
 for a,b in itertools.combinations(wet,2):
  A,B=geo[a],geo[b];overlap=A.Intersection(B).GetArea()/min(A.GetArea(),B.GetArea()) if A.Intersects(B) else 0
  area=ratio(float(q[a]['area_mi2']),float(q[b]['area_mi2']));depth=ratio(float(rain[a]['pass2_00_18_in']),float(rain[b]['pass2_00_18_in']));burst=ratio(float(rain[a]['peak_basin_mean_15min_in']),float(rain[b]['peak_basin_mean_15min_in']));score=math.log(area*depth*burst);strict=overlap<.01 and depth<=1.25 and burst<=1.30 and area<=2;relax=overlap<.01 and depth<=1.4 and burst<=1.5 and area<=3
  pairs.append(dict(site_a=a,site_b=b,strict=int(strict),relaxed=int(relax),input_distance=round(score,7),overlap_fraction=round(overlap,7),area_ratio=round(area,5),storm_depth_ratio=round(depth,5),max_15min_ratio=round(burst,5)))
 assert pairs;pairs.sort(key=lambda x:(x['input_distance'],x['site_a'],x['site_b']));strict=[p for p in pairs if p['strict']];selected=strict[0] if strict else None
 for p in pairs:
  a,b=p['site_a'],p['site_b'];qa,qb=[float(q[s]['peak_increment_cfs_mi2']) for s in (a,b)];p.update(featured=int(p is selected),increment_a_cfs_mi2=qa,increment_b_cfs_mi2=qb,response_larger_over_smaller=round(ratio(qa,qb),4) if min(qa,qb)>0 else None)
 write('pairs.csv',pairs);result=dict(eligible_sites=eligible,wet_sites=wet,total_pairs_tested=len(pairs),strict_pair_count=len(strict),relaxed_pair_count=sum(p['relaxed'] for p in pairs),featured=selected,strict_unique_sites=sorted({p[k] for p in strict for k in ['site_a','site_b']}));(OUT/'match.json').write_text(json.dumps(result,indent=2)+'\n');return result
if __name__=='__main__':print(json.dumps(main(),indent=2))
