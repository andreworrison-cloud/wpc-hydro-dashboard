"""Prospective wet window screen: fixed geography & rain threshold, NWS numerical grids."""
import argparse, concurrent.futures, csv, datetime as dt, gzip, hashlib, json, re, time, urllib.request
from pathlib import Path
from statistics import median
UTC=dt.timezone.utc; H=dt.timedelta(hours=1); ROOT=Path(__file__).resolve().parent
BOX={'Charlotte':(-81.15,34.90,-80.50,35.55),'St. Louis':(-90.59,38.40,-90.07,38.90)}
KEYS=['quantitativePrecipitation','probabilityOfPrecipitation','weather','snowfallAmount','iceAccumulation']
LIQ={'rain','rain_showers','drizzle'}; FROZEN={'snow','snow_showers','freezing_rain','freezing_drizzle','ice_pellets','freezing_spray','snow_grains','ice_crystals','hail'}
def z(t):return t.astimezone(UTC).isoformat(timespec='seconds').replace('+00:00','Z')
def ts(s):return dt.datetime.fromisoformat(s.replace('Z','+00:00'))
def iso(s):
 a,b=s.split('/');m=re.fullmatch(r'P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?',b)
 if not m: raise ValueError(b)
 d,h,i,e=[int(x or 0) for x in m.groups()];s=ts(a);return s,s+dt.timedelta(days=d,hours=h,minutes=i,seconds=e)
def samples():
 for metro,(w,s,e,n) in BOX.items():
  for j,fy in enumerate((.25,.5,.75)):
   for i,fx in enumerate((.25,.5,.75)):
    yield metro,str(j*3+i+1),round(s+fy*(n-s),4),round(w+fx*(e-w),4)
def request(url):
 for attempt in range(3):
  try:
   with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'H9-Hydrology-Research/1 (+https://andreworrison-cloud.github.io/wpc-hydro-dashboard/)','Accept':'application/geo+json'}),timeout=20) as f:
    data=f.read();seen=z(dt.datetime.now(UTC));return json.loads(data)['properties'],dict(url=url,sha256=hashlib.sha256(data).hexdigest(),received_utc=seen,server_date=f.headers.get('Date'),modified=f.headers.get('Last-Modified'))
  except Exception:
   if attempt==2:raise
   time.sleep(1+attempt)
def acquire(pt):
 m,i,lat,lon=pt; base=dict(metro=m,id=i,lat=lat,lon=lon)
 try:
  a,ra=request(f'https://api.weather.gov/points/{lat},{lon}');url=a['forecastGridData'];p,r=request(url)
  return dict(**base,point_source=ra,grid_source=r,updated=p['updateTime'],grid=[p['gridId'],p['gridX'],p['gridY']],fields={k:p.get(k) for k in KEYS})
 except Exception as e:return dict(**base,error=repr(e))
def relevant(v,a,b):
 if not v:return []
 out=[]
 for u in v['values']:
  t,t1=iso(u['validTime'])
  if t<b and a<t1:out.append((t,t1,u['value']))
 return sorted(out)
def coverage(rows,a,b):
 cur=a
 for l,r,v in rows:
  if v is None or l>cur:return False
  cur=max(cur,r)
 return cur>=b
def exact_amount(rows,a,b):
 if not rows or rows[0][0]!=a or rows[-1][1]!=b or any(l0!=r1 for (_,l0,_),(r1,_,_) in zip(rows,rows[1:])) or any(v is None or v<0 for _,_,v in rows):return None
 return sum(v for _,_,v in rows)
def calculate(doc):
 start=ts(doc['screen_cutoff_utc']);t=start.replace(hour=start.hour//6*6,minute=0,second=0,microsecond=0)
 while t-3*H<start:t+=6*H
 detail=[];summary=[]
 while t+6*H<=start+120*H:
  end=t+6*H
  for m in BOX:
   vals=[]
   for d in doc['samples']:
    if d['metro']!=m:continue
    if 'error' in d:continue
    f=d['fields']
    if f['quantitativePrecipitation']['uom']!='wmoUnit:mm' or f['probabilityOfPrecipitation']['uom']!='wmoUnit:percent' or ts(d['updated'])>start:continue
    q=exact_amount(relevant(f[KEYS[0]],t,end),t,end)
    p=relevant(f[KEYS[1]],t,end);w=relevant(f['weather'],t,end)
    wx=sorted({a['weather'] for _,_,r in w for a in r or [] if a.get('weather')})
    liquid=bool(coverage(w,t,end) and set(wx)&LIQ and not set(wx)&FROZEN)
    pop=max(v for _,_,v in p) if coverage(p,t,end) else None
    v=dict(metro=m,slot=z(t),id=d['id'],qpf_in=round(q/25.4,4) if q is not None else None,max_pop_pct=pop,wx='/'.join(wx),liquid_window=liquid)
    detail.append(v);vals.append(v)
   q=[v['qpf_in'] for v in vals if v['qpf_in'] is not None];p=[v['max_pop_pct'] for v in vals if v['max_pop_pct'] is not None]
   # Require 9/9 exact amounts; same 5+ points must see rain and cross QPF floor.
   count=sum(v['liquid_window'] and v['qpf_in'] is not None and v['qpf_in']>=.4 for v in vals)
   summary.append(dict(metro=m,start=z(t),end=z(end),complete=len(q),min_qpf_in=min(q) if q else None,median_qpf_in=median(q) if q else None,max_qpf_in=max(q) if q else None,median_point_peak_pop_pct=median(p) if p else None,point_pop_coverage=len(p),n_liquid_qpf_atleast_0p4=count,qualifies=len(q)==9 and count>=5))
  t=end
 return detail,summary
def table(path,rows):
 with path.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--fetch',action='store_true');ap.add_argument('--out',type=Path,default=ROOT);args=ap.parse_args();out=args.out;out.mkdir(parents=True,exist_ok=True);fn=out/'grids.json.gz'
 if args.fetch:
  with concurrent.futures.ThreadPoolExecutor(6) as ex:ob=list(ex.map(acquire,samples()))
  doc={'screen_cutoff_utc':z(dt.datetime.now(UTC)),'samples':ob};fn.write_bytes(gzip.compress(json.dumps(doc,sort_keys=True,separators=(',',':')).encode(),mtime=0))
 else:doc=json.loads(gzip.decompress(fn.read_bytes()))
 d,s=calculate(doc);table(out/'samples.csv',d);table(out/'windows.csv',s)
 eligible=sorted((v for v in s if v['qualifies']),key=lambda x:(x['start'],-x['median_qpf_in'],x['metro']))
 print(doc['screen_cutoff_utc'],len(d),[v for v in doc['samples'] if v.get('error')],eligible)
 print(sorted(s,key=lambda x:-(x['median_qpf_in'] or 0))[:5])
if __name__=='__main__': main()
