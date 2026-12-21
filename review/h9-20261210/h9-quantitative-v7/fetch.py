from pathlib import Path
import json,hashlib,datetime,urllib.request,urllib.parse,concurrent.futures,time
P=Path(__file__).resolve().parent; R=P/'raw'; C=json.load(open(P/'frozen.json'))['cases']
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def iso(t):return t.isoformat().replace('+00:00','Z')
def dt(s):return datetime.datetime.fromisoformat(s.replace('Z','+00:00'))
def one(c):
 p=R/(c['id']+'.json'); meta=R/(c['id']+'.meta.json')
 q=dict(f='json',monitoring_location_id=','.join(c['sites']),parameter_code='00060',datetime=iso(dt(c['start'])-datetime.timedelta(hours=1))+'/'+iso(dt(c['end'])+datetime.timedelta(hours=2)),limit=10000)
 u='https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/items?'+urllib.parse.urlencode(q)
 m=dict(url=u,requested_utc=now(),case=c['id'])
 try:
  with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'WPC-H9-research/1.0'}),timeout=40) as r:
   b=r.read(25<<20); d=json.loads(b); assert 'features' in d and not any(l['rel']=='next' for l in d['links']); assert all(f['properties']['monitoring_location_id'] in c['sites'] for f in d['features']); m.update(status=r.status,retrieved_utc=now(),sha256=hashlib.sha256(b).hexdigest(),rows=len(d['features']),api_timestamp=d.get('timeStamp'),modified=r.headers.get('Last-Modified'));p.write_bytes(b)
 except Exception as e:m.update(error=repr(e),failed_utc=now())
 meta.write_text(json.dumps(m,indent=2)+'\n');print(c['id'],m.get('rows',m.get('error')),flush=True)
with concurrent.futures.ThreadPoolExecutor(5) as e:list(e.map(one,[c for c in C if c['source']=='v4']))
