"""Post-freeze coverage diagnostic. Does not read flow/impacts/warnings; never modifies the cohort.
Use Python airport_coverage.py --cache DIR [--fetch] to rebuild. CST/CDT irrelevant: UTC throughout."""
from pathlib import Path
from collections import Counter,defaultdict
from datetime import datetime,timedelta
from urllib.request import Request,urlopen
import argparse, csv, json, re, time
from decimal import Decimal
from select_shifts import OUT, METAR, tm, z, write, read, digest

def load(st,cache,fetch):
 url=METAR.replace('station=STL',f'station={st}');path=cache/(st.lower()+'.csv');cache.mkdir(exist_ok=True,parents=True)
 if fetch or not path.exists():
  for i in range(5):
   try:
    with urlopen(Request(url,headers={'User-Agent':'Hydro-Dashboard-research'}),timeout=75) as r:dat=r.read()
    path.write_bytes(dat);break
   except Exception:
    if i==4:raise
    time.sleep(2**i)
 r=list(csv.DictReader(path.read_text().splitlines()));m=Counter(x['valid'][14:16] for x in r);minute=int(m.most_common(1)[0][0]);assert 45<=minute<=59 and m[f'{minute:02}']>len(r)*.9;vals=defaultdict(set)
 for x in r:
  assert x['station']==st; t=tm(x['valid']).replace(tzinfo=tm('2025-04-01T00:00Z').tzinfo);tokens=x['metar'].split();assert tokens[0]=='K'+st and t.strftime('%d%H%MZ') in tokens
  if t.minute!=minute:continue
  w=x['p01i'];g=[k for k in tokens if re.fullmatch(r'P\d{4}',k)];bad=bool(set(tokens)&{'PNO','PWINO','P////'}) or w in ('','M','null') or len(g)>1
  if bad:vals[t].add(None);continue
  v=Decimal(0) if w=='T' else Decimal(w);vals[t].add(v if v>=0 and (v*100==int(g[0][1:]) if g else v==0) else None)
 return vals,dict(url=url,sha256=digest(path.read_bytes()),raw_records=len(r),modal_minute=minute,at_modal_minute=m[f'{minute:02}'])
def score(rows,site):
 ok=[r for r in rows if r['STL_in']!='' and r[site+'_in']!=''];table=Counter('KSTL_'+str(int(Decimal(r['STL_in'])>=Decimal('.4')))+'_other_'+str(int(Decimal(r[site+'_in'])>=Decimal('.4'))) for r in ok);return dict(common_complete=len(ok),wet_both=table['KSTL_1_other_1'],wet_KSTL_only=table['KSTL_1_other_0'],wet_other_only=table['KSTL_0_other_1'],neither=table['KSTL_0_other_0'])
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--cache',type=Path);ap.add_argument('--fetch',action='store_true');args=ap.parse_args();f='airport-comparison.csv';sources={};ss=('SUS','CPS');
 if args.cache is not None:
  v={}
  for st in ss:v[st],sources[st]=load(st,args.cache,args.fetch)
  rows=[]
  for a in read('screen.csv'):
   r=dict(shift_id=a['shift_id'],start_utc=a['start_utc'],selected_at_KSTL=int(a['selection_status']=='selected'),STL_in=a['rain_lower_bound_in']);start=tm(r['start_utc'])
   for st in ss:
    vals=[v[st][start+timedelta(hours=h,minutes=sources[st]['modal_minute'])] for h in range(6)];n=sum(len(ts)==1 and None not in ts for ts in vals);r[st+'_valid_hours']=n;r[st+'_in']=str(sum(next(iter(ts)) for ts in vals)) if n==6 else ''
   rows.append(r)
  write(f,rows);(OUT/'airport-sources.json').write_text(json.dumps(sources,indent=2)+'\n')
 rows=read(f);assert len(rows)==364
 for a,b in zip(rows,read('screen.csv')):assert a['shift_id']==b['shift_id'] and a['STL_in']==b['rain_lower_bound_in']
 s={st:score(rows,st) for st in ss};common=[r for r in rows if all(r[k+'_in']!='' for k in ('STL',*ss))];floor=Decimal('.40');extra=[r for r in common if Decimal(r['STL_in'])<floor and any(Decimal(r[st+'_in'])>=floor for st in ss)];others=[r for r in common if any(Decimal(r[st+'_in'])>=floor for st in ss)];s['three_way']=dict(common_complete=len(common),either_alternative_wet=len(others),either_wet_but_STL_below=len(extra),either_wet_and_STL_wet=len(others)-len(extra),STL_wet=sum(Decimal(r['STL_in'])>=floor for r in common),any_wet=sum(any(Decimal(r[st+'_in'])>=floor for st in ('STL',*ss)) for r in common),STL_selected_on_common=sum(r['selected_at_KSTL']=='1' for r in common));s['frozen_manifest_sha256']=digest((OUT/'shifts.csv').read_bytes());(OUT/'airport-coverage.json').write_text(json.dumps(s,indent=2)+'\n');print(s)
if __name__=='__main__':main()
