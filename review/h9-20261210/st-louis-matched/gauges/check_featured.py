"""Cross-check featured gauges against gauge-height record and WY2022 peak archive."""
import argparse,csv,datetime as dt,hashlib,json,statistics
from pathlib import Path
from urllib import request,parse
from pyproj import Geod
p=argparse.ArgumentParser();p.add_argument('--cache',type=Path,required=True);a=p.parse_args();cache=a.cache;cache.mkdir(exist_ok=True,parents=True);out=Path(__file__).parent
sites=['07019150','07019175'];start='2022-07-25T21:00:00Z';end='2022-07-27T04:00:00Z';t0='2022-07-26T00:00:00Z'
log={}
def read(coll,fn,**params):
 u='https://api.waterdata.usgs.gov/ogcapi/v0/collections/'+coll+'/items?'+parse.urlencode(params)
 path=cache/fn
 if not path.exists():
  with request.urlopen(request.Request(u,headers={'User-Agent':'WPC-H9-case-research'}),timeout=50) as r:path.write_bytes(r.read())
 raw=path.read_bytes();log[fn]={'url':u,'sha256':hashlib.sha256(raw).hexdigest()};d=json.loads(raw);assert not any(l['rel']=='next' for l in d['links']);return [f['properties'] for f in d['features']]
q={s:{} for s in sites}
for r in csv.DictReader((out/'discharge.csv').open()):
 if r['site'] in sites:q[r['site']][r['valid_utc']]=float(r['q_cfs'])
annual=read('peaks','wy2022.json',bbox='-90.59,38.40,-90.07,38.9',parameter_code='00060',water_year=2022,f='json',limit=1000)
gr={k:{} for k in sites}
for k in sites:
 rr=read('continuous',k+'-stage.json',monitoring_location_id='USGS-'+k,parameter_code='00065',datetime=start+'/'+end,limit=1000,f='json')
 for r in rr:
  assert r['parameter_code']=='00065' and r['unit_of_measure']=='ft' and r['monitoring_location_id']=='USGS-'+k and r['approval_status']=='Approved' and not r['qualifier']
  gr[k][r['time'].replace('+00:00','Z')]=float(r['value'])
 assert set(q[k])==set(gr[k]) and len(gr[k])==373
features={f['properties']['site']:f for f in json.loads((out/'basins.geojson').read_text())['features']};geod=Geod(ellps='GRS80')
result={}
for k in sites:
 f=features[k];props=f['properties'];p=f['geometry'];polys=[p['coordinates']] if p['type']=='Polygon' else p['coordinates']
 # Nearest corner of the returned generalized geometry to the surveyed monitoring location, not survey accuracy.
 nearest=min(geod.inv(props['lon'],props['lat'],x,y)[2] for poly in polys for ring in poly for x,y in ring)
 stage=gr[k];ev={t:v for t,v in stage.items() if t>=t0};base=statistics.median([v for t,v in stage.items() if t<t0]);peak=max(ev.values());qpeak=max(v for t,v in q[k].items() if t>=t0)
 ts=sorted(t for t,v in ev.items() if v==peak);times=sorted(t for t,v in q[k].items() if t>=t0 and v==qpeak)
 anum=[r for r in annual if r['monitoring_location_id']=='USGS-'+k and r['parameter_code']=='00060' and r['water_year']==2022];assert len(anum)==1
 result[k]=dict(stage_samples=len(stage),stage_baseline_ft=base,event_peak_stage_ft=peak,stage_rise_ft=round(peak-base,2),stage_crest_times_utc=ts,first_discharge_peak_utc=times[0],discharge_peak_cfs=qpeak,annual_peak_cfs=float(anum[0]['value']),annual_peak_date=anum[0]['time'],annual_peak_qualifier=anum[0]['qualifier'],nearest_retrieved_basin_vertex_to_gauge_m=round(nearest,1),event_sample_qualifier='none for stage and flow')
with (out/'featured_stage.csv').open('w',newline='') as fh:
 w=csv.writer(fh);w.writerow(['valid_utc','07019150_ft','07019175_ft']);w.writerows([t,gr[sites[0]][t],gr[sites[1]][t]] for t in sorted(gr[sites[0]]))
(out/'featured_checks.json').write_text(json.dumps(dict(checks=result,sources=log),indent=2)+'\n');print(result)
