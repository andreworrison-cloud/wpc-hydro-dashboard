"""Replay 2022-07-26 KLSX FF.W polygons and trace independently issued LSRs.
Python standard library; the independent spatial audit uses GDAL/OGR.
Run: python rebuild_impact.py --cache /tmp/stl-impact --out .
"""
import argparse, csv, datetime as dt, hashlib, json, re, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo
UTC=dt.timezone.utc
api='https://mesonet.agron.iastate.edu/api/1/'
lsr='https://mesonet.agron.iastate.edu/geojson/lsr.php?sts=202207260400&ets=202207270359&wfos=LSX'
poly=api+'vtec/sbw_interval.geojson?begints=2022-07-26T00:00Z&endts=2022-07-27T00:00Z&wfo=LSX&ph=FF&only_new=false&include_can=true'
event_url='https://www.weather.gov/lsx/July262022Flooding'
def stamp(d):return d.astimezone(UTC).strftime('%Y-%m-%dT%H:%M:%SZ')
def writej(p,data):p.write_text(json.dumps(data,indent=1)+'\n')
def writecsv(p,items):
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(items[0]));w.writeheader();w.writerows(items)
def bulletin_utc(s):
 m=re.search(r'^(\d{1,4})\s+(AM|PM) CDT (?:MON|TUE|WED|THU|FRI|SAT|SUN) JUL (\d+) 2022\s*$',s,re.I|re.M);assert m,s[:180]
 return stamp(dt.datetime.strptime('2022-07-'+m[3]+' '+m[1].zfill(4)+' '+m[2].upper(),'%Y-%m-%d %I%M %p').replace(tzinfo=ZoneInfo('America/Chicago')))
def records(s):
 expr=r'^(\d{3,4}) (AM|PM)\s+FLASH FLOOD\s+(.+?)\s+(\d+\.\d+)N\s+(\d+\.\d+)W\s*\n(\d+/\d+/\d+)'
 for hh,ap,city,y,x,date in re.findall(expr,s,re.M|re.I):
  valid=dt.datetime.strptime(date+' '+hh.zfill(4)+' '+ap.upper(),'%m/%d/%Y %I%M %p').replace(tzinfo=ZoneInfo('America/Chicago'))
  yield stamp(valid),city.strip().upper(),float(y),-float(x)
def main():
 a=argparse.ArgumentParser();a.add_argument('--cache',type=Path,required=True);a.add_argument('--out',type=Path,default=Path('.'));o=a.parse_args()
 o.cache.mkdir(exist_ok=True,parents=True);o.out.mkdir(exist_ok=True,parents=True)
 urls={}
 def get(k,url):
  p=o.cache/k
  if not p.exists():
   for attempt in range(6):
    try: raw=urlopen(Request(url,headers={'User-Agent':'hydro-dashboard-replay-research/1.0'}),timeout=40).read();assert len(raw)>20;p.write_bytes(raw);break
    except Exception:
     if attempt==5:raise
     time.sleep(1.5*(attempt+1))
  raw=p.read_bytes();urls[k]={'url':url,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)};return raw
 ftrs=json.loads(get('lsr',lsr))['features']; selected=[f['properties'] for f in ftrs if f['properties']['typetext']=='FLASH FLOOD' and '2022-07-26T04:00:00Z'<=f['properties']['valid']<'2022-07-26T16:00:01Z']
 polys=json.loads(get('allpolys',poly))['features']
 polys=[f for f in polys if f['properties']['ph_sig']=='FF.W' and f['properties']['wfo']=='LSX']
 # Search each intervening July 26-29 bulletin, not merely the summary bulletin indexed against most LSRs.
 ids={f['properties']['product_id'] for f in polys}|{r['product_id'] for r in selected}
 for day in [26,27,28,29]:
  key=f'lsr{day}';data=json.loads(get(key,api+f'nws/afos/list.json?cccc=KLSX&pil=LSRLSX&date=2022-07-{day}'))['data'];ids.update(r['product_id'] for r in data)
 def txt(k):return k,get(k+'.txt',api+'nwstext/'+k).decode('utf8')
 with ThreadPoolExecutor(5) as pool:texts=dict(pool.map(txt,sorted(ids)))
 hits={}
 for k,s in sorted(texts.items()):
  if '-LSRLSX' not in k:continue
  for key in records(s):hits.setdefault(key,[]).append((bulletin_utc(s),k))
 keys={(r["valid"],r["city"],r["lat"],r["lon"]) for r in selected}
 extracted={k for k in hits if "2022-07-26T04:00:00Z"<=k[0]<="2022-07-26T16:00:00Z"}
 assert extracted==keys,(extracted-keys,keys-extracted)
 warnings=[]
 for f in polys:
  prop=f['properties'];k=prop['product_id'];s=texts[k];issue=bulletin_utc(s);begin,end=prop['utc_polygon_begin'],prop['utc_polygon_end']
  assert issue==begin,(issue,begin)
  ev=prop['eventid'];assert re.search(r'KLSX\.FF\.W\.'+f'{ev:04}',s)
  tag=lambda t:(re.findall(r'^'+t+r'\.\.\.(.+?)\s*$',s,re.I|re.M) or [''])[0].strip().upper()
  dmg=tag('FLASH FLOOD DAMAGE THREAT');obs=tag('FLASH FLOOD'); emergency=bool(re.search(r'\.\.\.FLASH FLOOD EMERGENCY',s,re.I))
  warnings.append({'type':'Feature','properties':dict(event=ev,action=prop['status'],begin_utc=begin,end_utc=end,damage_tag=dmg,flash_flood_tag=obs,emergency=emergency,bulletin_url=api+'nwstext/'+k),'geometry':f['geometry']})
 writej(o.out/'warning_polygons.geojson',dict(type='FeatureCollection',features=warnings))
 rows=[];seen=set()
 for r in sorted(selected,key=lambda v:(v['valid'],v['lon'],v['lat'],v['city'])):
  key=(r['valid'],r['city'],r['lat'],r['lon']); assert key in hits,key
  if key in seen:raise ValueError(f'LSR collision at {key}: inspect before dropping')
  seen.add(key);issue,first=min(hits[key]); assert issue>=r['valid']
  assert ' '.join(r['remark'].upper().split()) in ' '.join(texts[first].upper().split()),key
  rows.append(dict(report_id=f"LSX-{len(rows)+1:02d}",location=r['city'],lat=r['lat'],lon=r['lon'],impact_valid_utc=r['valid'],bulletin_issue_utc=issue,source=r['source'],county=r['county'],state=r['st'],description=r['remark'],first_bulletin=api+'nwstext/'+first,summary_bulletin=api+'nwstext/'+r['product_id'],publication_lag_minutes=(dt.datetime.fromisoformat(issue)-dt.datetime.fromisoformat(r['valid'])).seconds//60 + (dt.datetime.fromisoformat(issue)-dt.datetime.fromisoformat(r['valid'])).days*1440))
 writecsv(o.out/'reports.csv',rows)
 # IEM creates a different collection name per run; hashes record downloaded source bytes rather than its name-dependent presentation.
 writej(o.out/'sources.json',dict(event_review=event_url,cached_sources=dict(sorted(urls.items()))))
 print(len(rows),'reports', len({(r['lat'],r['lon']) for r in rows}),'locations;',len(warnings),'polygon versions',len(set(w['properties']['event'] for w in warnings)),'warnings.')
if __name__=='__main__': main()
