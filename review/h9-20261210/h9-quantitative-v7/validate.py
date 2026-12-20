from pathlib import Path
import csv,json,hashlib,math,collections
from datetime import datetime
P=Path(__file__).resolve().parent;O=P/'out'
def read(p):return list(csv.DictReader(open(p)))
f=json.load(open(P/'frozen.json'));cases={x['id']:x for x in f['cases']}
r=read(O/'opportunities.csv');pred=read(O/'predictions.csv')
def key(x):return tuple(x[c] for c in ['case','site','decision','horizon','experiment'])
def dt(x):return datetime.fromisoformat(x.replace('Z','+00:00'))
assert len(r)==sum(len(c['sites'])*10 for c in f['cases'])==6270
assert len({key(x)for x in r})==len(r)
a={key(x):x for x in r if x['eligible']=='True'};assert len(a)==2697==len(pred)
assert len(pred)==len({key(x)for x in pred}) and set(a)=={key(x)for x in pred}
for x in pred:
 y=a[key(x)]; t=dt(x['decision']);c=cases[x['case']]
 assert x['site']in c['sites'] and dt(y['soil_created'])<=dt(c['start']) and dt(y['soil_valid'])<=dt(c['start'])
 assert y['gauge_receipt']==''and float(x['rise'])>=0 and x['rise']==y['rise']
 assert (dt(y['gauge_last'])-t).total_seconds()==int(x['horizon'])*3600
 assert all(math.isfinite(float(v)) and float(v)>=0 for k,v in x.items() if k not in ['case','region','site','decision','horizon','experiment','role'] and v!='')
 if x['experiment']=='radar':
  assert 0<=(t-dt(y['rain_end'])).total_seconds()<=1800
  assert all(dt(y[f'rain{s}_archive_latest'])<=t and float(y[f'rain{s}_coverage'])>=99.99 for s in [15,30,60,180])
 else:
  assert dt(y['qpf_archive'])<=t and dt(y['ffg_ref'])<=t<dt(y['ffg_archive']) and y['ffg_clock_ok']=='False'and y['ffg_receipt']==''
for x in read(O/'metrics.csv'):
 e=x['experiment'];h=x['horizon']; assert int(x['n'])==sum(y['experiment']==e and y['horizon']==h for y in a.values())
for c in f['cases']:
 if c['source']!='v4':continue
 p=P/'raw'/(c['id']+'.json'); m=json.load(open(P/'raw'/(c['id']+'.meta.json')))
 assert hashlib.sha256(p.read_bytes()).hexdigest()==m['sha256'] and m['status']==200
print('PASS: frozen 6270 opportunities, 2697 unique held-out predictions, source clocks, scope, completeness, approval-chain inputs, raw USGS hashes')
