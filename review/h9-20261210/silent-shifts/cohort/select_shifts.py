"""Input-only wet-shift selection, stdlib. Replay the included frozen inputs by default.
To refetch original sources and verify hashes: python select_shifts.py --cache DIR --refetch.
"""
import csv, json, hashlib, re, argparse, io
from collections import defaultdict,Counter
from decimal import Decimal
from datetime import datetime,timedelta,timezone
from pathlib import Path
from urllib.request import Request,urlopen
OUT=Path(__file__).resolve().parent
UTC=timezone.utc
IDS='06935850 06936475 07005000 07010055 07010061 07010180 07019090 07019150 07019175 07019185'.split()
METAR='https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=STL&data=p01i&data=metar&year1=2025&month1=4&day1=1&year2=2025&month2=7&day2=1&tz=Etc%2FUTC&format=onlycomma&missing=M&trace=T&report_type=3'
USGS='https://api.waterdata.usgs.gov/ogcapi/v0/collections/time-series-metadata/items?f=json&bbox=-90.59%2C38.40%2C-90.07%2C38.9&parameter_code=00060&computation_period_identifier=Points&limit=10000'
def digest(b):return hashlib.sha256(b).hexdigest()
def write(f,rows):
 with (OUT/f).open('w',newline='') as h:
  w=csv.DictWriter(h,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def read(f):return list(csv.DictReader((OUT/f).open()))
def z(t):return t.strftime('%Y-%m-%dT%H:%M:%SZ')
def tm(t):return datetime.fromisoformat(t.replace('Z','+00:00'))
def freeze_inputs(cache,refetch):
 receipts={};old=json.loads((OUT/'source-receipts.json').read_text()) if (OUT/'source-receipts.json').exists() else {}
 for fn,url in [('stl.csv',METAR),('usgs.json',USGS)]:
  cache.mkdir(parents=True,exist_ok=True);p=cache/fn
  if refetch or not p.exists():
   r=urlopen(Request(url,headers={'User-Agent':'WPC-H9-Retrospective-Research'}),timeout=90);data=r.read();p.write_bytes(data)
  data=p.read_bytes();receipts[fn]={'source':url,'sha256':digest(data),'size_bytes':len(data)}
  if fn=='stl.csv':
   if old and digest(data)!=old[fn]['sha256']:raise ValueError('METAR changed; compare manually, do not overwrite frozen inputs')
   hours=[]
   for a in csv.DictReader(io.StringIO(data.decode())):
    assert a['station']=='STL';tokens=a['metar'].split();assert tokens[0]=='KSTL';groups=[t for t in tokens if re.fullmatch(r'P\d{4}',t)];flags={t for t in tokens if t in ('PNO','PWINO','P////')};h=tm(a['valid']).replace(tzinfo=UTC);assert h.strftime('%d%H%MZ') in tokens
    w=a['p01i'];group=groups[0] if len(groups)==1 else '';ok=False
    if not flags and w not in ('M','','null') and len(groups)<=1:
     val=Decimal(0) if w=='T' else Decimal(w);ok=(val>=0 and (val*100==int(group[1:]) if group else val==0))
    hours.append(dict(valid_utc=z(h),p01i=w,p_group=group,flags=' '.join(sorted(flags)),usable=int(ok)))
   write('routine-hourly-rain.csv',hours)
  else:
   j=json.loads(data);assert j['numberReturned']==len(j['features']) and not any(l['rel']=='next' for l in j['links']);meta=[]
   for f in j['features']:
    r=f['properties'];site=r['monitoring_location_id'].removeprefix('USGS-');
    if site in IDS and r['primary']=='Primary' and r['computation_identifier']=='Instantaneous' and r['unit_of_measure']=='ft^3/s' and r['parameter_code']=='00060' and r['computation_period_identifier']=='Points':meta.append(dict(site=site,series_id=r['id'],begin_utc=r['begin_utc'],end_utc=r['end_utc']))
   if old and digest(data)!=old[fn]['sha256']:raise ValueError('Live USGS metadata changed (normal as period end advances); use frozen series bounds to replay; do not overwrite frozen metadata')
   write('gauge-series-metadata.csv',sorted(meta,key=lambda a:(a['site'],a['series_id'])))
 (OUT/'source-receipts.json').write_text(json.dumps(receipts,indent=2)+'\n')
def main():
 a=argparse.ArgumentParser();a.add_argument('--cache',type=Path);a.add_argument('--refetch',action='store_true');args=a.parse_args();
 if args.cache:freeze_inputs(args.cache,args.refetch)
 hours=defaultdict(set);meta=read('gauge-series-metadata.csv');trace=Counter()
 for r in read('routine-hourly-rain.csv'):
  t=tm(r['valid_utc']);
  if t.minute!=51:continue
  hours[t].add((r['p01i'],r['usable']))
 shifts=[];screen=[];start=tm('2025-04-01T00:00Z');stop=tm('2025-07-01T00:00Z');prev=None
 while start<stop:
  end=start+timedelta(hours=6);times=[start+timedelta(hours=h,minutes=51) for h in range(6)];values=[next(iter(c))[0] for t in times if len(c:=hours[t])==1 and next(iter(c))[1]=='1'];n=len(values);lower=sum(Decimal(0) if v=='T' else Decimal(v) for v in values) if n==6 else None;ids=sorted({r['site'] for r in meta if tm(r['begin_utc'])<=start and tm(r['end_utc'])>=end});suitable=lower is not None and lower>=Decimal('.40') and len(ids)>=8;sel=False
  if lower is None:why='incomplete_hourly_rain'
  elif lower<Decimal('.40'):why='below_rain_floor'
  elif len(ids)<8:why='insufficient_gauge_metadata'
  elif len(shifts)>=6:why='cohort_already_full'
  elif prev and start-prev<timedelta(hours=48):why='inside_48h_spacing'
  else:why='selected';sel=True
  sid=start.strftime('%Y%m%dT%HZ');row=dict(shift_id=sid,start_utc=z(start),end_utc=z(end));
  if sel:shifts.append(row.copy());prev=start
  screen.append(dict(**row,good_hours=n,trace_hours=values.count('T'),rain_lower_bound_in=str(lower) if lower is not None else '',gauge_metadata_count=len(ids),eligible_before_spacing=int(suitable),selection_status=why));start=end
 assert len(screen)==364
 write('shifts.csv',shifts);write('screen.csv',screen)
 names=['protocol.md','select_shifts.py','routine-hourly-rain.csv','gauge-series-metadata.csv','source-receipts.json','screen.csv','shifts.csv'];d={fn:digest((OUT/fn).read_bytes()) for fn in names};(OUT/'freeze.json').write_text(json.dumps(dict(counts=Counter(r['selection_status'] for r in screen),eligible_before_spacing=sum(r['eligible_before_spacing'] for r in screen),sha256=d),indent=2)+'\n');print(shifts);print(Counter(r['selection_status'] for r in screen));print(d['shifts.csv'])
if __name__=='__main__':main()
