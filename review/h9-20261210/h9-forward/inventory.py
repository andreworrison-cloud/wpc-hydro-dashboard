"""Freeze geometry and source metadata, before referring to event outcomes."""
from pathlib import Path
from urllib.request import urlopen,Request
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import json,hashlib,sys
from osgeo import ogr,osr
P=Path(__file__).resolve().parent;R=P/'raw';ROOT=P.parent
D=json.loads((P/'regions.json').read_text())
def get(p,url,limit=35<<20):
 m=p.with_suffix(p.suffix+'.source')
 if p.exists():
  b=p.read_bytes();q=json.loads(m.read_text());assert q['url']==url and q['sha256']==hashlib.sha256(b).hexdigest();return b
 with urlopen(Request(url,headers={'User-Agent':'WPC-H9-research/1.0'}),timeout=65)as f:
  b=f.read(limit);assert 0<len(b)<limit and len(b)==int(f.headers.get('Content-Length',len(b)))
  q=dict(url=url,bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),accessed=datetime.now(timezone.utc).isoformat(),modified=f.headers.get('Last-Modified'))
 p.write_bytes(b);m.write_text(json.dumps(q,indent=2)+'\n');return b
def jsonq(city,k,extra):
 q=dict(f='json',bbox=','.join(map(str,D[city]['query'])),limit=10000,**extra)
 j=json.loads(get(R/(city+'-'+k+('precip' if extra.get('parameter_code')=='00045' else '')+'.json'),'https://api.waterdata.usgs.gov/ogcapi/v1/collections/'+k+'/items?'+urlencode(q)));assert not any(t.get('rel')=='next'for t in j.get('links',[]));return j['features']
def geo(a):
 t=ogr.CreateGeometryFromJson(json.dumps(a));assert t.IsValid()
 x=osr.SpatialReference();x.ImportFromEPSG(4326);x.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
 y=osr.SpatialReference();y.ImportFromEPSG(5070);t.Transform(osr.CoordinateTransformation(x,y));return t
def obtain(s):
 sid=s['site'];p=R/(sid+'.geojson')
 try:return sid,json.loads(get(p,'https://api.water.usgs.gov/nldi/linked-data/nwissite/'+sid+'/basin')),None
 except Exception as e:return sid,None,str(e)
def main():
 candidates=[]
 for c,r in D.items():
  sites={a['properties']['id']:a for a in jsonq(c,'monitoring-locations',dict(agency_code='USGS',site_type_code='ST'))}
  series=jsonq(c,'time-series-metadata',dict(parameter_code='00060'))
  # inventory independent precipitation metadata in same geographic query
  try:jsonq(c,'time-series-metadata',dict(parameter_code='00045'))
  except Exception as e:print('precip metadata gap',c,e,flush=True)
  for f in series:
   x=f['properties'];sid=x['monitoring_location_id']
   if sid not in sites or x['primary']!='Primary'or x['statistic_id']!='00011'or x['computation_period_identifier']!='Points'or x['unit_of_measure']!='ft^3/s'or not x['begin']or x['begin']>'2026-01'or (x['end'] or 'Z')<'2026-10'or x['sublocation_identifier']:continue
   s=sites[sid];b=s['properties'];area=b['drainage_area']
   if not area or not .5<=area<=200:continue
   candidates.append(dict(city=c,site=sid,series=x['id'],area=area,name=b['monitoring_location_name'],point=s['geometry']['coordinates'],cohort='small'if area<5 else'large'))
 candidates.sort(key=lambda x:(x['city'],x['area'],x['site']));assert len({x['site']for x in candidates})==len(candidates)
 (P/'candidates.json').write_text(json.dumps(candidates,indent=2)+'\n');print('candidates',len(candidates),flush=True)
 with ThreadPoolExecutor(5) as ex:g={s:(v,e)for s,v,e in ex.map(obtain,candidates)}
 output=[];ledger=[];selected={}
 for s in candidates:
  sid=s['site'];j,err=g[sid];rec=dict(**s,status='unavailable',detail=err,ratio=None,nested_with=None)
  ledger.append(rec)
  if not j or len(j['features'])!=1:continue
  a=j['features'][0]['geometry']
  try:
   x=geo(a);ratio=x.Area()/2589988.110336/s['area'];rec['ratio']=ratio
   if not .8<=ratio<=1.2:rec['status']='area disagreement';continue
   w,e,so,n=ogr.CreateGeometryFromJson(json.dumps(a)).GetEnvelope();W,S,E,N=D[s['city']]['box']
   if not (W<=w and E>=e and S<=so and N>=n):rec['status']='outside fixed domain';continue
   overlap=[];within=False
   for u,y in selected.items():
    if u[0]!=s['city'] or not x.Intersects(y):continue
    if x.Intersection(y).Area()/min(x.Area(),y.Area())>.01:
     if u[1]==s['cohort']:within=True
     else:overlap.append(u[2])
   if within:rec['status']='same cohort overlap';continue
   rec.update(status='selected',nested_with=overlap);selected[s['city'],s['cohort'],sid]=x
   output.append(dict(**s,id=sid,geometry=a,nested_with=overlap))
  except Exception as e:rec.update(status='invalid geometry',detail=repr(e))
 (P/'inventory.json').write_text(json.dumps(ledger,indent=2)+'\n');(P/'selected.json').write_text(json.dumps(output,separators=(',',':'))+'\n')
 from collections import Counter
 print('inventory',Counter((x['city'],x['cohort'],x['status'])for x in ledger),flush=True)
if __name__=='__main__':main()
