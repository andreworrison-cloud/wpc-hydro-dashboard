"""Pilot HUC12 contextual index. No upstream gauge proxy or susceptibility assigned to HUCs."""
from pathlib import Path
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
import json,csv,math
from small_inventory import P,ROOT,R,read,source,geom
from osgeo import ogr
BASE='https://hydro-wfs.nationalmap.gov/arcgis/rest/services/wbd/MapServer/6'
D=read(ROOT/'geographic-prototype/data.json')
def getregion(city):
 try:
  b=D['regions'][city]['box'];w,s,e,n=b
  if city=='bal':
   # Original and four-tile full-detail requests exceeded the bounded source read.
   # Use the service's explicit Douglas-Peucker display tolerance and report this difference.
   p=dict(f='geojson',where='1=1',geometry=','.join(map(str,b)),geometryType='esriGeometryEnvelope',inSR=4326,spatialRel='esriSpatialRelIntersects',outFields='huc12,name,areasqkm,tohuc',outSR=4326,returnGeometry='true',resultRecordCount=1000,maxAllowableOffset=0.00005,geometryPrecision=6)
   a=source(R/'bal-generalized-huc.geojson',BASE+'/query?'+urlencode(p))
   cnt=read(R/'bal-huc-count.json')
   assert not a.get('exceededTransferLimit') and len(a['features'])==cnt['count'],(len(a.get('features',[])),cnt)
   return city,a,None
  p=dict(f='json',where='1=1',geometry=','.join(map(str,b)),geometryType='esriGeometryEnvelope',inSR=4326,spatialRel='esriSpatialRelIntersects',returnCountOnly='true')
  cnt=source(R/(city+'-huc-count.json'),BASE+'/query?'+urlencode(p))
  if 'error'in cnt:raise ValueError(cnt['error'])
  p.pop('returnCountOnly');p.update(f='geojson',outFields='huc12,name,areasqkm,tohuc',outSR=4326,returnGeometry='true',resultRecordCount=1000)
  a=source(R/(city+'-huc.geojson'),BASE+'/query?'+urlencode(p))
  assert not a.get('exceededTransferLimit') and len(a['features'])==cnt['count'],(len(a.get('features',[])),cnt)
  return city,a,None
 except Exception as er:return city,None,repr(er)[:300]
def main():
 meta=source(R/'wbd-layer.json',BASE+'?f=pjson');assert '12-digit' in meta['name'];print(meta['name'],flush=True)
 results={}
 with ThreadPoolExecutor(max_workers=3)as ex:
  for c,a,err in ex.map(getregion,D['regions']):
   print(c,len(a['features'])if a else err,flush=True);results[c]=(a,err)
 out=[];allg={};ledger=[]
 for city,(j,err) in results.items():
  if j is None:ledger.append(dict(city=city,status=err,count=0));continue
  seen=set();invalid=[]
  for f in j['features']:
   q={k.lower():v for k,v in f['properties'].items()};key=q['huc12'];assert isinstance(key,str) and len(key)==12 and key.isdigit() and key not in seen;seen.add(key)
   # Generalized Baltimore context is explicitly approximate: do not repair
   # invalid service polygons or include them in the quantitative crosswalk.
   try:g=geom(f['geometry']);assert g.Area()>0
   except Exception:
    invalid.append(key);continue
   allg[city,key]=g
   out.append(dict(city=city,huc=key,name=q.get('name'),area_sqkm=q.get('areasqkm'),tohuc=q.get('tohuc'),geometry=f['geometry'],generalized=city=='bal'))
  ledger.append(dict(city=city,status='generalized; invalid excluded' if city=='bal' and invalid else 'complete (generalized)' if city=='bal' else 'complete',count=len(seen)-len(invalid),source_count=len(seen),invalid=invalid))
 (P/'wbd-coverage.json').write_text(json.dumps(ledger,indent=2)+'\n')
 if not out:return
 # Crosswalk using intersection area, not outlet-only attribution, retain multiple units.
 crosses=[]
 small=read(P/'small-geometry.json')
 for city,r in D['regions'].items():
  rr=[*r['sites'],*[dict(id=x['site'],geometry=x['geometry'])for x in small if x['city']==city]]
  for s in rr:
   h=geom(s['geometry']);area=h.Area();over=[]
   for (c,key),g in allg.items():
    if c!=city or not g.Intersects(h):continue
    a=g.Intersection(h).Area();frac=a/area
    if frac>1e-6:over.append((key,frac))
   if not over:continue
   cov=sum(f for k,f in over)
   assert cov<=1.02,(city,s['id'],cov)
   for k,f in sorted(over,key=lambda a:-a[1]):
    crosses.append(dict(city=city,site=s['id'],huc12=k,fraction=round(f,6),total_intersection=round(cov,6)))
 if crosses:
  with (P/'wbd-crosswalk.csv').open('w')as f:
   w=csv.DictWriter(f,list(crosses[0]),lineterminator='\n');w.writeheader();w.writerows(crosses)
 (P/'wbd-geometries.json').write_text(json.dumps(out,separators=(',',':'),allow_nan=False)+'\n')
 print('hydrologic units',len(out),'crosswalk sites',len(set(r['site']for r in crosses)),flush=True)
if __name__=='__main__':main()
