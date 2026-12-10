"""Local Charlotte-Mecklenburg rain gauges: approved 5-minute increments, selection-independent, postfreeze validation."""
import csv,json,hashlib,gzip,argparse,math,time,statistics,io
from datetime import datetime,timedelta,timezone
from urllib.request import Request,urlopen
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from osgeo import ogr
import numpy as np
P=Path(__file__).resolve().parent;R=P.parent;API='https://api.waterdata.usgs.gov/ogcapi/v0/collections/';UTC=timezone.utc

def z(t):return t.astimezone(UTC).strftime('%Y-%m-%dT%H:%M:%SZ')
def date(t):return datetime.fromisoformat(t.replace('Z','+00:00'))
def sha(b):return hashlib.sha256(b).hexdigest()
def rows(name):return list(csv.DictReader((P/name).open()))
def wr(name,rr):
 with (P/name).open('w',newline='') as f:w=csv.DictWriter(f,list(rr[0]),lineterminator='\n');w.writeheader();w.writerows(rr)
def get(url,path,raw=False):
 if path.exists():return path.read_bytes() if raw else gzip.decompress(path.read_bytes())
 for n in range(4):
  try:
   with urlopen(Request(url,headers={'User-Agent':'WPC-research-local-gauge-comparison','Accept-Encoding':'gzip'}),timeout=55) as f:
    b=f.read();b=gzip.decompress(b) if f.headers.get('Content-Encoding')=='gzip' else b
   json.loads(b);path.write_bytes(b if raw else gzip.compress(b,mtime=0));return b
  except Exception:
   if n==3:raise
   time.sleep(n+1)
def cross(cache,fetch):
 frozen=json.loads((P/'freeze.json').read_text());assert sha((P/'shifts.csv').read_bytes())==frozen['sha256']['shifts.csv']; shifts=rows('shifts.csv'); basins={f['properties']['site']:ogr.CreateGeometryFromJson(json.dumps(f['geometry'])) for f in json.loads((R/'basins/basins.geojson').read_text())['features']}; cache.mkdir(exist_ok=True,parents=True);rainmap={(a['shift_id'],a['site']):float(a['mean_in']) for a in rows('screen-basins.csv') if a['mean_in']};zfields=np.load(P/'screen-fields.npz');bounds=json.loads((P/'qpe-sources.json').read_text())['crop_w_e_s_n'];receipts=[]
 if fetch:
  metaurl=API+'time-series-metadata/items?'+urlencode(dict(f='json',bbox='-81.15,34.90,-80.50,35.55',parameter_code='00045',limit=10000));b=get(metaurl,cache/'rain-metadata.json',True);j=json.loads(b);assert not any(l['rel']=='next' for l in j['links']);receipts.append({'url':metaurl,'sha256':sha(b)});stations=[]
  for f in j['features']:
   v=f['properties'];g=ogr.CreateGeometryFromJson(json.dumps(f['geometry']))
   if not (v['computation_identifier']=='Decumulated' and v['computation_period_identifier']=='Points' and v['primary']=='Primary' and v['unit_of_measure']=='in' and (v['begin_utc'] or 'x')<'2025-04' and (v['end_utc'] or '')>'2025-07'):continue
   for site,poly in basins.items():
    if poly.Contains(g):stations.append(dict(rain_site=v['monitoring_location_id'],rain_series=v['id'],site=site,lon=g.GetX(),lat=g.GetY()))
  stations=sorted(stations,key=lambda s:s['rain_site']);assert len(stations)==len({s['rain_series'] for s in stations});wr('rain-stations.csv',stations);sr=[]
  # One bulk original legacy NWIS response per shift; explicit date padding and filtering prevent historic DST offset/zone ambiguity.
  def read(shift):
   sid=shift['shift_id'];a,b=date(shift['start_utc']),date(shift['end_utc']);ids=','.join(x['rain_site'][5:] for x in stations);url='https://waterservices.usgs.gov/nwis/iv/?'+urlencode(dict(format='json',sites=ids,parameterCd='00045',startDT=(a-timedelta(hours=4)).strftime('%Y-%m-%dT%H:%M:%SZ'),endDT=(b+timedelta(hours=4)).strftime('%Y-%m-%dT%H:%M:%SZ'),siteStatus='all'));raw=get(url,cache/f'{sid}-bulk-rain.json.gz');j=json.loads(raw);rec={'shift_id':sid,'url':url,'sha256':sha(raw)};series=[]
   for group in j['value']['timeSeries']:
    stid='USGS-'+group['sourceInfo']['siteCode'][0]['value'];var=group['variable'];assert var['variableCode'][0]['value']=='00045' and var['unit']['unitCode']=='in' and stid in {s['rain_site'] for s in stations};no=float(var['noDataValue'])
    for channel in group['values']:
     for obs in channel['value']:
      t=date(obs['dateTime']);v=float(obs['value']);q=obs['qualifiers'];
      if a<t<=b:series.append(dict(shift_id=sid,rain_site=stid,time=z(t),value=obs['value'] if v!=no else '',status='Approved' if 'A' in q else 'Provisional' if 'P' in q else 'Unknown',qualifier=';'.join('Estimated' if k.lower()=='e' else k for k in q if k not in ('A','P'))))
   return rec,sorted(series,key=lambda r:(r['rain_site'],r['time']))
  with ThreadPoolExecutor(4) as ex:
   for rec,arr in ex.map(read,shifts):receipts.append(rec);sr.extend(arr)
  b=io.StringIO(newline='');w=csv.DictWriter(b,list(sr[0]),lineterminator='\n');w.writeheader();w.writerows(sr);(P/'rain-increments.csv.gz').write_bytes(gzip.compress(b.getvalue().encode(),mtime=0));(P/'rain-gauge-sources.json').write_text(json.dumps(receipts,indent=1)+'\n')
 stations=rows('rain-stations.csv');sr=list(csv.DictReader(io.StringIO(gzip.decompress((P/'rain-increments.csv.gz').read_bytes()).decode())));out=[]
 for sh in shifts:
  sid=sh['shift_id'];a=date(sh['start_utc']);win={z(a+timedelta(minutes=5*i)) for i in range(1,73)};rad=zfields[sid];
  for g in stations:
   rr=[r for r in sr if r['shift_id']==sid and r['rain_site']==g['rain_site']];times=[r['time'] for r in rr];assert len(times)==len(set(times));good=bool(set(times)==win and all(r['status']=='Approved' and r['value'] not in ('',None) and float(r['value'])>=0 for r in rr));total=round(sum(float(r['value']) for r in rr),3) if good else '';lon,lat=map(float,[g['lon'],g['lat']]);cell=float(rad[math.floor(round((bounds[3]-lat)*100,8)),math.floor(round((lon-bounds[0])*100,8))])/25.4;out.append(dict(shift_id=sid,site=g['site'],rain_site=g['rain_site'],lon=lon,lat=lat,n_samples=len(rr),complete_approved=int(good),estimated_increments=sum('estimat' in r['qualifier'].lower() for r in rr),gauge_6h_in=total,pass2_site_cell_in=round(cell,5),pass2_basin_mean_in=rainmap[(sid,g['site'])]))
 wr('rain-point-checks.csv',out);cc=[]
 for sh in shifts:
  sid=sh['shift_id'];r=[a for a in out if a['shift_id']==sid and a['complete_approved']];e=[v['pass2_site_cell_in']-v['gauge_6h_in'] for v in r];wet={v['site'] for v in out if v['shift_id']==sid and v['pass2_basin_mean_in']>=.4};cc.append(dict(shift_id=sid,valid_gauges=len(r),basins_with_valid_gauges=len({v['site'] for v in r}),wet_basins=len(wet),wet_basins_with_complete_gauge=len({v['site'] for v in r if v['site'] in wet}),wet_basins_with_interior_gauge_ge_floor=len({v['site'] for v in r if v['site'] in wet and v['gauge_6h_in']>=.40}),gauges_ge_floor=sum(v['gauge_6h_in']>=.40 for v in r),median_signed_pass2_cell_minus_gauge_in=round(statistics.median(e),3) if e else '',median_absolute_difference_in=round(statistics.median(map(abs,e)),3) if e else ''))
 wr('rain-check-by-shift.csv',cc);print(cc)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--fetch',action='store_true');p.add_argument('--cache',type=Path,default=Path('/tmp/h9-clt-rain-stations'));o=p.parse_args();cross(o.cache,o.fetch)
