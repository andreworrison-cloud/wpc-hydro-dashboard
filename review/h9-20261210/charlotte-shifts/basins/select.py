"""Freeze ten disjoint metropolitan catchments via streamgage metadata, not outcome magnitudes. Python GDAL/OGR and pyproj."""
from pathlib import Path
import csv,json,datetime,concurrent.futures,hashlib,time,sys,argparse
from urllib import request,parse,error
from osgeo import ogr,osr
from pyproj import Geod
D=Path(__file__).resolve().parent; W,S,E,N=-81.15,34.90,-80.50,35.55;outletbox='-81.02,35.03,-80.62,35.39'; START='2025-04-01T00:00:00';END='2025-07-01T00:00:00';center=(-80.8431,35.2271);geod=Geod(ellps='GRS80');ogr.UseExceptions();osr.UseExceptions()
def srs(n):
 s=osr.SpatialReference();s.ImportFromEPSG(n);s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);return s
ct=osr.CoordinateTransformation(srs(4326),srs(5070))
def sha(b):return hashlib.sha256(b).hexdigest()
def cv(path,rows):
 with path.open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('--cache',required=True,type=Path);args=a.parse_args();cache=args.cache;cache.mkdir(parents=True,exist_ok=True);log={}
 def get(fn,url):
  path=cache/fn
  if not path.exists():
   for n in range(4):
    try:
     with request.urlopen(request.Request(url,headers={'User-Agent':'hydro-research-basin-screen/1.0'}),timeout=35) as r: raw=r.read()
     path.write_bytes(raw);break
    except error.HTTPError as e:
     if e.code in (404,422,400):log[fn]=dict(url=url,http_status=e.code);return None
     if n==3:raise
    except OSError:
     if n==3:raise
    time.sleep(n+1)
  b=path.read_bytes();log[fn]=dict(url=url,sha256=sha(b));return json.loads(b)
 base='https://api.waterdata.usgs.gov/ogcapi/v0/collections/'
 def features(name,**q):
  url=base+name+'/items?'+parse.urlencode(dict(f='json',bbox=outletbox,limit=10000,**q));res=get(name+'.json',url);assert len(res['features'])==res['numberReturned'] and not any(l['rel']=='next' for l in res['links']);return res['features']
 with concurrent.futures.ThreadPoolExecutor(2) as pool:
  s0=pool.submit(features,'monitoring-locations',site_type_code='ST');m0=pool.submit(features,'time-series-metadata',parameter_code='00060',computation_period_identifier='Points');ss,mm=s0.result(),m0.result()
 meta={}
 for f in mm:
  p=f['properties'];site=p['monitoring_location_id'][5:]
  if p['computation_identifier']=='Instantaneous' and p['unit_of_measure']=='ft^3/s' and p['primary']=='Primary' and p['begin']<=START and p['end']>=END:meta.setdefault(site,[]).append(p['id'])
 inventory=[]; candidates=[];areas={};geometries={}
 for f in ss:
  if not f['id'].startswith('USGS-'):continue
  p=f['properties'];site=f['id'][5:];lon,lat=f['geometry']['coordinates'][:2];a=p.get('drainage_area');d=geod.inv(*center,lon,lat)[2]/1000
  row=dict(site=site,name=p['monitoring_location_name'],lon=lon,lat=lat,area_mi2=a,km_from_center=round(d,6),q_series_id=';'.join(meta.get(site,[])),polygon_area_mi2='',polygon_area_ratio='',polygon_in_map='',overlap_with='',max_overlap_smaller_fraction='',selected=0,exclusion='');inventory.append(row)
  if a is None or not (5<=float(a)<=200):row['exclusion']='unknown or outside 5–200 mi²'
  elif len(meta.get(site,[]))!=1:row['exclusion']='no unique qualifying primary discharge series spanning period'
  else:candidates.append(row)
 def geo(row):
  site=row['site'];url=f'https://api.water.usgs.gov/nldi/linked-data/nwissite/USGS-{site}/basin?f=json&simplified=false';res=get(site+'.json',url)
  if not res or not res.get('features'):row['exclusion']='no NLDI polygon';return
  assert len(res['features'])==1;g0=res['features'][0]['geometry'];g=ogr.CreateGeometryFromJson(json.dumps(g0));env=g.GetEnvelope();inside=W<=env[0]<=env[1]<=E and S<=env[2]<=env[3]<=N;g.Transform(ct)
  if not g.IsValid():g=g.MakeValid()
  a=g.GetArea()/2589988.110336;ratio=a/float(row['area_mi2']);row.update(polygon_area_mi2=round(a,5),polygon_area_ratio=round(ratio,6),polygon_in_map=int(inside));geometries[site]=g0;areas[site]=g
  if not .8<=ratio<=1.2:row['exclusion']='polygon differs from published area by >20%'
  elif not inside:row['exclusion']='polygon outside fixed radar bounds'
 with concurrent.futures.ThreadPoolExecutor(6) as pool:list(pool.map(geo,candidates))
 chosen=[]
 for row in sorted(candidates,key=lambda r:(r['km_from_center'],r['site'])):
  if row['exclusion']:continue
  sid=row['site'];g=areas[sid];overlaps=[]
  for v in chosen:
   h=areas[v['site']];o=(g.Intersection(h).GetArea()/min(g.GetArea(),h.GetArea())) if g.Intersects(h) else 0;overlaps.append((o,v['site']))
  amount,other=max(overlaps,default=(0,''));row.update(overlap_with=other if amount else '',max_overlap_smaller_fraction=round(amount,8));
  if amount>=.01:row['exclusion']='overlaps selected upstream basin by ≥1% of smaller polygon'
  elif len(chosen)>=10:row['exclusion']='first ten eligible already selected'
  else:row['selected']=1;chosen.append(row)
 cv(D/'inventory.csv',sorted(inventory,key=lambda r:r['site']));cv(D/'stations.csv',chosen);features=[dict(type='Feature',geometry=geometries[r['site']],properties=dict(**r,eligible=1)) for r in chosen];(D/'basins.geojson').write_text(json.dumps(dict(type='FeatureCollection',features=features),separators=(',',':'))+'\n');(D/'sources.json').write_text(json.dumps(dict(map_bounds=[W,S,E,N],source_metadata=log),sort_keys=True,indent=1)+'\n');print('selected',[(r['site'],r['name'],r['area_mi2']) for r in chosen]);print('inventory',len(inventory),'eligible area and record',len(candidates))
if __name__=='__main__':main()
