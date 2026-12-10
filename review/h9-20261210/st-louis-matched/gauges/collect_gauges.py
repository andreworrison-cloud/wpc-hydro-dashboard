"""St Louis July 26 2022. Rebuild fixed site census, polygons, and archived USGS flows.
Usage: python collect_gauges.py --cache path [--geometry-only]. Network + pyproj (ellipsoidal area check)."""
import argparse,csv,datetime as dt,hashlib,json,statistics,time
from pathlib import Path
from urllib import parse,request,error
from concurrent.futures import ThreadPoolExecutor
from pyproj import Geod
geod=Geod(ellps="GRS80")
p=argparse.ArgumentParser();p.add_argument('--cache',type=Path,required=True);p.add_argument('--geometry-only',action='store_true');args=p.parse_args()
cache=args.cache;cache.mkdir(exist_ok=True,parents=True);out=Path(__file__).resolve().parent
base='https://api.waterdata.usgs.gov/ogcapi/v0/collections/';nldi='https://api.water.usgs.gov/nldi/linked-data/nwissite/USGS-';bounds='-90.59,38.40,-90.07,38.9'
date='2022-07-26';start='2022-07-25T21:00:00Z';event_t0='2022-07-26T00:00:00Z';end='2022-07-27T04:00:00Z'
def dtm(s):return dt.datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(dt.timezone.utc)
def iso(v):return v.strftime('%Y-%m-%dT%H:%M:%SZ')
def url(coll,**kw):return base+coll+'/items?'+parse.urlencode(dict(f='json',**kw))
log={}
def get(fn,url0):
 path=cache/fn
 if not path.exists():
  for i in range(3):
   try:
    with request.urlopen(request.Request(url0,headers={'User-Agent':'WPC-H9-case-research'}),timeout=45) as r:raw=r.read()
    path.write_bytes(raw);break
   except error.HTTPError as e:
    if e.code in (400,404,422):log[fn]={'url':url0,'http':e.code};return None
    if i==2:raise
   except OSError:
    if i==2:raise
   time.sleep(i+1)
 raw=path.read_bytes();log[fn]={'url':url0,'sha256':hashlib.sha256(raw).hexdigest()};return json.loads(raw)
def csvwrite(name,rows):
 with (out/name).open('w',newline='') as fh:
  w=csv.DictWriter(fh,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def write(name,obj): (out/name).write_text(json.dumps(obj,separators=(',',':'))+'\n')
def features(x): assert x['numberReturned']==len(x['features']) and not any(l['rel']=='next' for l in x['links']);return x['features']
s=features(get('inventory.json',url('monitoring-locations',bbox=bounds,site_type_code='ST',limit=10000)))
m=features(get('discharge-meta.json',url('time-series-metadata',bbox=bounds,parameter_code='00060',computation_period_identifier='Points',limit=10000)))
sites={f['id'][5:]:dict(site=f['id'][5:],name=f['properties']['monitoring_location_name'],area_mi2=f['properties']['drainage_area'],lon=f['geometry']['coordinates'][0],lat=f['geometry']['coordinates'][1]) for f in s if f['id'].startswith('USGS-') and 5<=float(f['properties']['drainage_area'] or 0)<=200}
ids={p['monitoring_location_id'][5:]:p['id'] for f in m if (p:=f['properties'])['computation_identifier']=='Instantaneous' and p['begin']<start and p['end']>'2022-07-27T04:00' and p['unit_of_measure']=='ft^3/s' and p['primary']=='Primary'}
for site,row in sites.items():row.update(continuous_q_record_spans_event=int(site in ids),q_series_id=ids.get(site,''))
csvwrite('site_inventory.csv',list(sites.values()))
sel=[site for site in sorted(sites) if site in ids]
def geo(site):
 url0=nldi+site+'/basin?f=json&simplified=false'
 d=get(site+'-basin.json',url0)
 if d and d.get('features'):
  features0=d['features'];assert len(features0)==1
  return dict(type='Feature',geometry=features0[0]['geometry'],properties=sites[site])
 return None
with ThreadPoolExecutor(6) as pool:gg=list(pool.map(geo,sel))
write('basins.geojson',dict(type='FeatureCollection',features=[f for f in gg if f]))
print('basins',[f['properties']['site'] for f in gg if f],flush=True)
if args.geometry_only:quit()
def q(site):
 query=url('continuous',monitoring_location_id='USGS-'+site,parameter_code='00060',datetime=start+'/'+end,limit=5000)
 d=get(site+'-q21.json',query)
 rows=[]
 for f in features(d):
  v=f['properties'];assert v['parameter_code']=='00060' and v['monitoring_location_id']=='USGS-'+site and v['unit_of_measure']=='ft^3/s'
  if v['value'] is None:continue
  rows.append(dict(site=site,valid_utc=iso(dtm(v['time'])),q_cfs=float(v['value']),status=v['approval_status'],qualifier=';'.join(v['qualifier'] or []) if isinstance(v.get('qualifier'),list) else v.get('qualifier'),last_modified=v['last_modified']))
 rows.sort(key=lambda x:x['valid_utc']);return rows
with ThreadPoolExecutor(5) as pool:series=dict(zip(sel,pool.map(q,sel)))
csvwrite('discharge.csv',[r for rr in series.values() for r in rr])
def metrics(site,rr):
 times=[dtm(r['valid_utc']) for r in rr]; m={r['valid_utc']:r['q_cfs'] for r in rr}; assert len(m)==len(rr)
 base=[v for k,v in m.items() if k<event_t0];event={k:v for k,v in m.items() if k>=event_t0}
 mxgap=max([(b-a).total_seconds()/60 for a,b in zip(times,times[1:])]+[(times[0]-dtm(start)).total_seconds()/60,(dtm(end)-times[-1]).total_seconds()/60]) if rr else 9999
 meta=dict(**sites[site],count=len(rr),count_baseline=len(base),max_gap_min=mxgap,has_nldi=int(any(f and f['properties']['site']==site for f in gg)),baseline_q_cfs='',peak_q_cfs='',peak_time_utc='',peak_increment_cfs_mi2='',max_1h_increment_cfs_mi2='',hour_ending_utc='',eligible='')
 if base and event:
  b=statistics.median(base);peak=max(event.values());tp=next(t for t,v in event.items() if v==peak);d1={t:v-m[k] for t,v in event.items() if (k:=iso(dtm(t)-dt.timedelta(hours=1))) in m}
  area=sites[site]['area_mi2'];meta.update(baseline_q_cfs=b,peak_q_cfs=peak,peak_time_utc=tp,peak_increment_cfs_mi2=round((peak-b)/area,3))
  if d1:
   mx=max(d1.values());meta.update(max_1h_increment_cfs_mi2=round(mx/area,3),hour_ending_utc=next(t for t,v in d1.items() if v==mx))
 geom=next((f['geometry'] for f in gg if f and f['properties']['site']==site),None)
 if geom:
  parts=[geom['coordinates']] if geom['type']=='Polygon' else geom['coordinates']
  poly=sum(sum((1 if i==0 else -1)*abs(geod.polygon_area_perimeter(*zip(*ring))[0])/1609.344**2 for i,ring in enumerate(part)) for part in parts)
  meta['polygon_area_mi2']=round(poly,3);meta['polygon_area_ratio']=round(poly/sites[site]['area_mi2'],4)
 else:meta['polygon_area_mi2']=None;meta['polygon_area_ratio']=None
 quals={r['valid_utc']:r['qualifier'] for r in rr}
 meta['peak_qualifier']=quals.get(meta['peak_time_utc'])
 meta['estimated_count']=sum(bool(r['qualifier'] and 'ESTIMATED' in r['qualifier']) for r in rr)
 meta['area_ok']=int(bool(geom and .8<=poly/sites[site]['area_mi2']<=1.2))
 meta['eligible']=int(bool(base and event and mxgap<=30 and meta['area_ok']))
 meta['exclusion_reason']='; '.join(s for c,s in [(not(base and event),'no baseline or peak'),(mxgap>30,'gap >30 min'),(not meta['area_ok'],'NLDI area outside 0.8–1.2 × station drainage area')] if c)
 return meta
res=[metrics(site,series[site]) for site in sel];csvwrite('response.csv',res)
for f in gg:
 if f:
  m=next(x for x in res if x['site']==f['properties']['site'])
  f['properties'].update((k,m[k]) for k in ('polygon_area_mi2','polygon_area_ratio','area_ok','eligible','exclusion_reason'))
write('basins.geojson',dict(type='FeatureCollection',features=[f for f in gg if f]))

write('sources.json',log)
