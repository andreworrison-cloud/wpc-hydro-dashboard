"""Post-freeze local KCLT routine METAR illustration on the six selected shifts; no effect on selection. Stdlib."""
import argparse,csv,json,io,re,hashlib
from pathlib import Path
from decimal import Decimal
from collections import Counter
from datetime import datetime,timedelta,timezone
from urllib.request import Request,urlopen
P=Path(__file__).resolve().parent;U='https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=CLT&data=p01i&data=metar&year1=2025&month1=4&day1=1&year2=2025&month2=7&day2=1&tz=Etc%2FUTC&format=onlycomma&missing=M&trace=T&report_type=3'
def z(t):return t.strftime('%Y-%m-%dT%H:%M:%SZ')
def write(n,r,fieldnames=None):
 with (P/n).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames or list(r[0]),lineterminator='\n');w.writeheader();w.writerows(r)
def main(cache):
 shifts=list(csv.DictReader((P/'shifts.csv').open()));assert hashlib.sha256((P/'shifts.csv').read_bytes()).hexdigest()==json.loads((P/'freeze.json').read_text())['sha256']['shifts.csv'];
 if cache:
  cache.mkdir(exist_ok=True,parents=True);f=cache/'clt-metar.csv';
  if not f.exists():f.write_bytes(urlopen(Request(U,headers={'User-Agent':'WPC-research-pilot'}),timeout=95).read())
  raw=f.read_bytes();rr=list(csv.DictReader(io.StringIO(raw.decode())));mins=Counter(r['valid'][14:16] for r in rr);minute=int(mins.most_common(1)[0][0]);assert 45<=minute<=59 and mins[f'{minute:02d}']>.9*len(rr);need={datetime.fromisoformat(s['start_utc'].replace('Z','+00:00'))+timedelta(minutes=minute,hours=h) for s in shifts for h in range(6)};hours=[]
  for r in rr:
   t=datetime.fromisoformat(r['valid']).replace(tzinfo=timezone.utc)
   if t in need:hours.append({'ending_utc':z(t),'station':r['station'],'p01i':r['p01i'],'metar':r['metar']})
  write('airport-hourly.csv',hours);(P/'airport-source.json').write_text(json.dumps(dict(url=U,raw_sha256=hashlib.sha256(raw).hexdigest(),modal_minute=minute,routine_rows=len(rr),modal_rows=mins[f'{minute:02d}']),indent=2)+'\n')
 meta=json.loads((P/'airport-source.json').read_text());minute=meta['modal_minute'];hours=list(csv.DictReader((P/'airport-hourly.csv').open()));screen={r['shift_id']:r for r in csv.DictReader((P/'screen.csv').open())};result=[]
 for s in shifts:
  a=datetime.fromisoformat(s['start_utc'].replace('Z','+00:00'));ends=[a+timedelta(minutes=minute,hours=h) for h in range(6)];vals=[]
  for t in ends:
   v=set()
   for r in [r for r in hours if r['ending_utc']==z(t)]:
    toks=r['metar'].split();assert r['station']=='CLT' and toks[0]=='KCLT' and t.strftime('%d%H%MZ') in toks;gs=[t for t in toks if re.fullmatch(r'P\d{4}',t)];q=r['p01i'];bad=q in ('M','null','') or bool({'PNO','PWINO','P////'}&set(toks)) or len(gs)>1
    if bad:v.add(None);continue
    val=Decimal(0) if q=='T' else Decimal(q);v.add(val if val>=0 and ((val*100==int(gs[0][1:])) if gs else val==0) else None)
   vals.append(next(iter(v)) if len(v)==1 else None)
  good=sum(x is not None for x in vals);p=sum(vals) if good==6 else None;result.append(dict(shift_id=s['shift_id'],airport='KCLT',measurement_start_utc=z(ends[0]-timedelta(hours=1)),measurement_end_utc=z(ends[-1]),good_hours=good,airport_in=f'{p:.2f}' if p is not None else '',meets_point_floor=int(p>=Decimal('.4')) if p is not None else '',wet_drainages=screen[s['shift_id']]['wet_basins'],max_basin_in=screen[s['shift_id']]['max_basin_in']))
 write('airport-comparison.csv',result);print(result)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--cache',type=Path);main(a.parse_args().cache)
