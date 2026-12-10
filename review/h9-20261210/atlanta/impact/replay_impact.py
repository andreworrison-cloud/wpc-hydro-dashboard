"""Download & reproduce the December 4 Atlanta reports, warning geometry and stage.
Python 3.11+ stdlib; optional Matplotlib (hydrograph). Inputs are fixed; no forecast inputs.
"""
import argparse,csv,datetime as dt,hashlib,json,re,statistics
from pathlib import Path
from urllib import parse,request
from concurrent.futures import ThreadPoolExecutor
UTC=dt.timezone.utc
DAY='2026-12-04'
OGC='https://api.waterdata.usgs.gov/ogcapi/v0/collections/'
SITE={'02336300':('Peachtree Creek at Atlanta',33.8203056,-84.4076389),'02336360':('Nancy Creek at Rickenbacker Drive',33.8691667,-84.3788889)}
LSR='https://mesonet.agron.iastate.edu/geojson/lsr.php?sts=202612041800&ets=202612042359&wfos=FFC'
BULLETIN='https://mesonet.agron.iastate.edu/api/1/nwstext/'
WARN_CSV='https://mesonet.agron.iastate.edu/cgi-bin/request/gis/watchwarn.py?sts=2026-12-04T00%3A00Z&ets=2026-12-05T06%3A00Z&limitps=1&phenomena=FF&significance=W&accept=csv'
def query(path,**args):return OGC+path+'?'+parse.urlencode(args)
def iso(t):return t.astimezone(UTC).strftime('%Y-%m-%dT%H:%M:%SZ')
def utc(s):return dt.datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(UTC)
def write_csv(path,rows):
 with path.open('w',newline='') as fh:
  out=csv.DictWriter(fh,fieldnames=list(rows[0]));out.writeheader();out.writerows(rows)
def ring_match(x,y,poly):
 inside=False
 for (x0,y0),(x1,y1) in zip(poly,poly[1:]):
  if abs((x-x0)*(y1-y0)-(y-y0)*(x1-x0))<1e-10 and min(x0,x1)-1e-9<=x<=max(x0,x1)+1e-9 and min(y0,y1)-1e-9<=y<=max(y0,y1)+1e-9:return 'boundary'
  if (y0>y)!=(y1>y) and x<(x1-x0)*(y-y0)/(y1-y0)+x0:inside=not inside
 return 'inside' if inside else 'outside'
def authorities(k,s):
 h=re.search(r'^(NWUS52|WGUS52) KFFC (\d\d)(\d\d)(\d\d)',s,re.M)
 i=re.search(r'^([0-9]{1,4})\s+([AP]M) EST (?:Fri|Sat) Dec (4|5) 2026\s*$',s,re.M)
 assert h and i,(k,s[:200])
 # Use zero-padded HHMM arithmetically; archive product ID and WMO stamp can differ.
 hhmm=i[1].zfill(4);hour=int(hhmm[:2])%12+(12 if i[2]=='PM' else 0)
 return (iso(dt.datetime(2026,12,int(i[3]),hour,int(hhmm[2:]),tzinfo=dt.timezone(dt.timedelta(hours=-5)))),
         iso(dt.datetime(2026,12,int(h[2]),int(h[3]),int(h[4]),tzinfo=UTC)))
def main():
 a=argparse.ArgumentParser(); a.add_argument('--cache',type=Path,default=Path('.impact-cache')); a.add_argument('--out',type=Path,default=Path('.'));o=a.parse_args()
 cache=o.cache;out=o.out;cache.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
 log={}
 def get(key,url):
  path=cache/key
  if not path.exists():
   with request.urlopen(request.Request(url,headers={'User-Agent':'WPC-H9-research-audit/1.0'}),timeout=45) as r:path.write_bytes(r.read())
  raw=path.read_bytes();log[key]={'url':url,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()};return raw
 def fetch_product(t):return t,get(t+'.txt',BULLETIN+t).decode()
 frozen=list(csv.DictReader((Path(__file__).parent/'atlanta_seed.csv').open()))
 reports=[f['properties'] for f in json.loads(get('lsr.json',LSR))['features']]
 pairs=[]
 for row in frozen:
  valid=dt.datetime.strptime(row['valid_utc'],'%Y/%m/%d %H:%M').replace(tzinfo=UTC)
  matched=[r for r in reports if r['valid']==iso(valid) and r['city']==row['location'] and r['typetext']==row['type'] and (r['lon'],r['lat'])==(float(row['lon']),float(row['lat']))]
  assert len(matched)==1;pairs.append(matched[0])
 assert len(pairs)==10 and len(set(x['product_id'] for x in pairs))==10
 warnings=[w for w in csv.DictReader(get('warnings.csv',WARN_CSV).decode().splitlines()) if w['wfo']=='FFC' and w['gtype']=='P' and w['status']=='NEW']
 assert {w['eventid'] for w in warnings}=={'84','85'}
 with ThreadPoolExecutor(6) as pool: texts=dict(pool.map(fetch_product,[r['product_id'] for r in pairs]+[w['product_id'] for w in warnings]))
 outlines={}; ftrs=[]
 for w in sorted(warnings,key=lambda r:r['utc_issue']):
  k=w['product_id']; txt=texts[k]; poly=re.search(r'LAT\.\.\.LON ((?:\d{4}\s+\d{4}\s*)+)',txt)
  assert poly;kvs=list(map(int,poly.group(1).split()));xy=[[-lon/100,lat/100] for lat,lon in zip(kvs[0::2],kvs[1::2])];xy.append(xy[0]);outlines[w['eventid']]=xy
  ftrs.append({'type':'Feature','properties':{'event':w['eventid'],'bulletin':BULLETIN+k,'issued_utc':authorities(k,txt)[0],'cancelled_utc':w['utc_expire'],'damage_tag':w['damagetag'] or None},'geometry':{'type':'Polygon','coordinates':[xy]}})
 (out/'warning_polygons.geojson').write_text(json.dumps(dict(type='FeatureCollection',features=ftrs),indent=1)+'\n')
 results=[]
 for r in pairs:
  k=r['product_id'];s=texts[k];issue,wmo=authorities(k,s); assert 'Flash Flood' in s and re.search(r'NWUS52 KFFC',s)
  assert re.search(r'\b'+re.escape(r['source'])+r'\b',s,re.I)
  results.append({'impact_valid_utc':r['valid'],'bulletin_issue_utc':issue,'wmo_header_utc':wmo,'publication_lag_minutes':int((utc(issue)-utc(r['valid'])).total_seconds()/60),'location':r['city'],'lat':r['lat'],'lon':r['lon'],'source':r['source'],'county':r['county'],'warning84':ring_match(r['lon'],r['lat'],outlines['84']),'warning85':ring_match(r['lon'],r['lat'],outlines['85']),'product_url':BULLETIN+k,'description':r['remark']})
 stage=[];summary={};basins=[]
 for site,(name,lat,lon) in SITE.items():
  meta=json.loads(get(site+'.site',query('monitoring-locations/items/USGS-'+site,f='json')))
  geo=json.loads(get(site+'.basin','https://api.water.usgs.gov/nldi/linked-data/nwissite/USGS-'+site+'/basin?f=json&simplified=true'))['features']
  assert len(geo)==1 and geo[0]['geometry']['type'] in ('Polygon','MultiPolygon')
  bs=dict(geo[0],properties={'site':site,'name':name,'type':'simplified NLDI upstream basin'})
  basins.append(bs)
  props=meta['properties']; assert props.get('monitoring_location_number')==site or props.get('id')=='USGS-'+site
  data=json.loads(get(site+'.json',query('continuous/items',monitoring_location_id='USGS-'+site,parameter_code='00065',datetime='2026-12-04T06:00:00Z/2026-12-05T06:00:00Z',f='json',limit=1000)))
  assert data['numberReturned']==len(data['features']) and not any(link.get('rel')=='next' for link in data['links'])
  rows=[]
  for f in data['features']:
   p=f['properties']; assert p['monitoring_location_id']=='USGS-'+site and p['parameter_code']=='00065' and p['unit_of_measure']=='ft'
   rows.append(dict(site=site,name=name,valid_utc=iso(utc(p['time'])),stage_ft=float(p['value']),status=p['approval_status'],last_modified_utc=p['last_modified']))
  rows.sort(key=lambda r:r['valid_utc']); assert len(rows)==97 and all((utc(b['valid_utc'])-utc(a['valid_utc'])).total_seconds()==900 for a,b in zip(rows,rows[1:]))
  stage.extend(rows);d={r['valid_utc']:r for r in rows}
  base=d[DAY+'T16:00:00Z']['stage_ft']; peak=max(r['stage_ft'] for r in rows); first=[r for r in rows if r['stage_ft']==peak][0]
  cue=min((r for r in rows if r['stage_ft']>=base+1),key=lambda r:utc(r['last_modified_utc']))
  summary[site]=dict(name=name,coordinates=meta['geometry']['coordinates'],drainage_area_sqmi=props.get('drainage_area'),baseline_16z_ft=base,peak_stage_ft=peak,first_peak_utc=first['valid_utc'],peak_minus_baseline_ft=round(peak-base,2),stage_dec05_06z_ft=rows[-1]['stage_ft'],first_saved_revision_showing_at_least_1ft_rise=cue)
  nw=json.loads(get(site+'.nwps','https://api.water.noaa.gov/nwps/v1/gauges/'+site));assert nw['usgsId']==site and nw['flood']['stageUnits']=='ft'
  summary[site]['nwps_cutoffs_ft_as_retrieved_dec10']={key:nw['flood']['categories'][key]['stage'] for key in ('action','minor','moderate','major')}
 for r in results:
  for b in basins:
   g=b['geometry']; parts=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]; covered=any(ring_match(r['lon'],r['lat'],part[0])!='outside' and all(ring_match(r['lon'],r['lat'],hole)=='outside' for hole in part[1:]) for part in parts)
   r['in_usgs_'+b['properties']['site']+'_basin']=int(covered)
 write_csv(out/'reports.csv',results)
 (out/'gauged_basins.geojson').write_text(json.dumps(dict(type='FeatureCollection',features=basins))+'\n')
 write_csv(out/'gauge_stage.csv',stage);(out/'gauge_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
 (out/'sources.json').write_text(json.dumps(log,indent=2,sort_keys=True)+'\n')
 print(results[0],{k:(v['peak_stage_ft'],v['first_peak_utc']) for k,v in summary.items()})
if __name__=='__main__':main()
