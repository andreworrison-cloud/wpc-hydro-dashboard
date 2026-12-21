"""Outcome-blind inventory of 0.5–<5 mi² monitored catchments from saved metadata.
Small polygons are a separate nested-scale layer, not appended to large-basin ranking.
"""
import json, math, csv, hashlib, sys
from datetime import datetime,timezone
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from osgeo import ogr,osr
import numpy as np
P=Path(__file__).resolve().parent;ROOT=P.parent
sys.path.insert(0,str(ROOT/'atlas'))
from basins import weights
R=P/'raw';R.mkdir(exist_ok=True)
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def source(p,url):
 m=p.with_suffix(p.suffix+'.source')
 if p.exists():
  a=read(m);assert a['url']==url and sha(p)==a['sha256'];return read(p)
 with urlopen(Request(url,headers={'User-Agent':'H9-hydrology-research/1.0'}),timeout=25) as r:
  b=r.read(10_000_001);assert len(b)<10_000_001
  a=json.loads(b);p.write_bytes(b);m.write_text(json.dumps(dict(url=url,sha256=sha(p),retrieved=datetime.now(timezone.utc).isoformat(),modified=r.headers.get('Last-Modified')),indent=2)+'\n');return a
def geom(g,crs=5070):
 x=ogr.CreateGeometryFromJson(json.dumps(g));assert x.IsValid()
 a=osr.SpatialReference();a.ImportFromEPSG(4326);a.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
 b=osr.SpatialReference();b.ImportFromEPSG(crs);x.Transform(osr.CoordinateTransformation(a,b));return x
def candidates():
 out=[]
 for home in ('transfer','upstream'):
  p=ROOT/home/'raw'
  for mf in sorted(p.glob('*-monitoring-locations.json')):
   city=mf.name.split('-')[0];src=read(mf);m=read(p/(city+'-time-series-metadata.json'))
   assert not any(l.get('rel')=='next' for a in (src,m) for l in a.get('links',[]))
   s={f['properties']['id']:f for f in src['features']}
   choices={}
   for f in m['features']:
    q=f['properties'];sid=q['monitoring_location_id']
    if not(sid in s and q['primary']=='Primary' and q['statistic_id']=='00011' and q['computation_period_identifier']=='Points' and q['parameter_code']=='00060' and q['unit_of_measure']=='ft^3/s' and q['begin'] and q['begin']<'2025-04' and (q['end'] or 'Z')>'2025-10' and not q['sublocation_identifier']):continue
    b=s[sid]['properties'];v=b['drainage_area']
    if v and .5<=v<5:
     assert sid not in choices;choices[sid]=dict(city=city,home=home,site=sid,series=q['id'],area=v,name=b['monitoring_location_name'],point=s[sid]['geometry']['coordinates'])
   out+=sorted(choices.values(),key=lambda r:(r['area'],r['site']))
 return out
def obtain(s,split=False):
 p=R/(s['site']+('-split' if split else '')+'.geojson');url='https://api.water.usgs.gov/nldi/linked-data/nwissite/'+s['site']+'/basin'+('?simplified=false&splitCatchment=true' if split else '')
 try:
  j=source(p,url);return s['site'],j,None
 except Exception as e:return s['site'],None,str(e)[:200]
def main():
 cases=candidates()
 # frozen before additional rainfall or flow comparisons
 (P/'small-candidates.json').write_text(json.dumps(cases,indent=2)+'\n')
 with ThreadPoolExecutor(max_workers=6) as ex:retrieved={s:(j,e) for s,j,e in ex.map(obtain,cases)}
 # For whole-catchment area mismatches, USGS documents the exact-point split option.
 # Evaluate it without looking at rainfall or discharge. Preserve the original result.
 repair=[]
 for s in cases:
  j,err=retrieved[s['site']]
  if j and len(j.get('features',[]))==1:
   try:
    a=geom(j['features'][0]['geometry']).Area()/2589988.110336/s['area']
    if not .8<=a<=1.2:repair.append(s)
   except Exception:pass
 with ThreadPoolExecutor(max_workers=5) as ex:split={sid:(j,err) for sid,j,err in ex.map(lambda s:obtain(s,True),repair)}
 new=[];selected={};ledger=[]
 for s in cases:
  sid=s['site'];j,err=retrieved[sid];x=dict(**s,ratio=None,parent=None,parent_fraction=None,status='source unavailable',detail=err)
  if not j or len(j.get('features',[]))!=1:ledger.append(x);continue
  geo=j['features'][0]['geometry']
  try:g=geom(geo);area=g.Area()/2589988.110336
  except Exception as er:x.update(status='invalid geometry',detail=str(er)[:200]);ledger.append(x);continue
  x.update(ratio=round(area/s['area'],5),whole_ratio=round(area/s['area'],5),geometry_source='whole catchment',detail=None)
  if sid in split:
   sj,se=split[sid]
   if sj and len(sj.get('features',[]))==1:
    try:
     sg=sj['features'][0]['geometry'];gg=geom(sg);sa=gg.Area()/2589988.110336
     x['split_ratio']=round(sa/s['area'],5)
     if .8<=sa/s['area']<=1.2:
      x.update(ratio=round(sa/s['area'],5),geometry_source='split catchment');g=gg;geo=sg;area=sa
    except Exception as er:x['split_error']=str(er)[:200]
   else:x['split_error']=se
  if not .8<=area/s['area']<=1.2:x['status']='area disagreement';ledger.append(x);continue
  home=ROOT/s['home'];sb=read(home/'boxes.json')[s['city']]
  # Require bounds in saved study coverage. Exact raster checks in analysis.
  ll=ogr.CreateGeometryFromJson(json.dumps(geo));w,e,south,n=ll.GetEnvelope()
  if w<sb[0] or e>sb[2] or south<sb[1] or n>sb[3]:x['status']='outside saved domain';ledger.append(x);continue
  if any(g.Intersects(h) and g.Intersection(h).Area()/min(g.Area(),h.Area())>.01 for h in selected.values()):x['status']='overlapping small basin';ledger.append(x);continue
  overlaps=[]
  for q in read(home/'basins.json'):
   if q['city']!=s['city'] or q['decision']!='selected':continue
   h=geom(read(home/'raw'/(q['site']+'.geojson'))['features'][0]['geometry'])
   if g.Intersects(h):overlaps.append((g.Intersection(h).Area()/g.Area(),q['site']))
  if overlaps:
   frac,par=max(overlaps);x.update(parent=par if frac>.01 else None,parent_fraction=round(frac,5))
  selected[sid]=g;x['status']='selected';ledger.append(x);new.append(dict(**s,geometry=geo,geometry_source=x['geometry_source'],larger_overlap=x['parent'],overlap_fraction=x['parent_fraction']))
 (P/'small-inventory.json').write_text(json.dumps(ledger,indent=2)+'\n')
 (P/'small-geometry.json').write_text(json.dumps(new,separators=(',',':'))+'\n')
 from collections import Counter
 print(len(cases),Counter(x['status']for x in ledger),Counter(x['city']for x in new),flush=True)
if __name__=='__main__':main()
