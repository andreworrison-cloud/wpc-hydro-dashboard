from pathlib import Path
import csv,json,hashlib
from datetime import datetime,timezone,timedelta
P=Path(__file__).resolve().parent;s=json.load(open(P/'screen-spec.json'));f=json.load(open(P/'frozen.json'))
cases=[];screen=[]
for r,a in s['regions'].items():
 tab={}
 for site in a['stations']:
  p=P/'raw'/f'{r}-{site}-daily.csv';m=json.load(open(p.with_suffix('.meta.json')))
  assert hashlib.sha256(p.read_bytes()).hexdigest()==m['sha256']
  tab[site]={x['day']:float(x['precip_in']) if x['precip_in'] not in ('None','M','') else None for x in csv.DictReader(open(p))}
 for day in a['dates']:
  vals={site:t.get(day)for site,t in tab.items()};screen.append(dict(region=r,day=day,station_daily_in=vals,eligible=all(v is not None and v<.01 for v in vals.values())))
 selected=next(x for x in screen if x['region']==r and x['eligible']);day=selected['day'];h='14'if r=='hou' else '16'
 t=datetime.fromisoformat(day+'T'+h+':00:00+00:00');iso=lambda x:x.isoformat().replace('+00:00','Z')
 c=next(c for c in f['new_events']if c['region']==r).copy();c.update(id=r+'-'+day.replace('-','')+'-'+h,decision=iso(t),init=iso(t-timedelta(hours=2)),start=iso(t-timedelta(hours=4)),end=iso(t+timedelta(hours=3)),role='airport-screened low-rain candidate (not certified before basin verification)');cases.append(c)
(P/'controls.json').write_text(json.dumps(dict(selected_utc=datetime.now(timezone.utc).isoformat(),screen=screen,cases=cases),indent=2)+'\n')
print([(c['id'],c['decision'])for c in cases])
