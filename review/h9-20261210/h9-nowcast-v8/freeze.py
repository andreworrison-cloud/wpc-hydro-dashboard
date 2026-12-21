from pathlib import Path
import json,datetime,hashlib
P=Path(__file__).resolve().parent;B=P.parent;D=json.load(open(B/'inputs/v4/phase5/publish/data.json'));C=json.load(open(B/'cal/frozen.json'))['cases']; d={c['id']:c for c in D['cases']}
from datetime import datetime as DT,timedelta as TD,timezone as TZ
def dt(t):return DT.fromisoformat(t.replace('Z','+00:00'))
def iso(t):return t.isoformat().replace('+00:00','Z')
# Fixed history, same cohort; all previously frozen forecast cases (no case filtering by new data).
broad=[c for c in C if c['source']!='v4' or d[c['id']]['forecastGroup']]
target=['bal-071418','kc-071706','avl-20240927','stl-20220726','ky-20220728','kerr-20250704']
special=[]
for k in target:
 c=next(c for c in C if c['id']==k).copy();c['box']=d[k] and D['regions'][c['region']]['box'] if k in d else next(x['box'] for x in json.load(open(B/('work/frozen.json' if c['source']=='v6' else 'inputs/v5/phase6/frozen.json')))['cases'] if x['id']==k) if c['source']=='v6' else next(x['box'] for x in json.load(open(B/'inputs/v5/phase6/frozen.json')) if x['id']==k)
 special.append(c)
st=next(c for c in special if c['id']=='stl-20220726')
for date,role in [('2024-07-16','documented event (independent date)'),('2024-07-09','calendar comparator (outcome unknown)')]:
 c=dict(st,id='stl-'+date.replace('-',''),source='new',start=date+'T12:00:00Z',end=date+'T18:00:00Z',role=role);special.append(c)
for c in special:
 c['decision']=iso(dt(c['start'])+TD(hours=4));c['init']=iso(dt(c['decision'])-TD(hours=2))
f=dict(frozen_utc=DT.now(TZ.utc).isoformat(),broad=broad,targeted=special,broad_anchors=[2,3],targeted_anchors=[4],horizons=[1,3],radar='History ends at last available quarter <= decision, age <=30 minutes; duration 15/30/60; trend previous hour minus latest hour, 2h matched support; use only antecedent soil if valid/created before shift',motion='Fixed regional translation search ±8 grid pixels per 15m, compare two consecutive 30m averages centered 30 minutes apart; maximize normalized cross correlation on fixed trimmed inner domain with wet support; minimum correlation .30, 25 wet pixels in each; dry strictly allzero on domain -> zero; otherwise unavailable. Extrapolate last 30m mean QPE rate in 15m steps from its center to future valid intervals, mask outside support; require >=99% basin support for all components. 1h equal radar/model blend; 3h first hour blend .5/.5 then HRRR remaining two hours. No growth extrapolation, no assertion of operational receipt.',forecast='broad frozen HRRR as-of; targeted HRRR init t−2h fixed, APCP hourly from leads 3/4/5, LAND and phase endpoints liquid only. Match forecast/radar on identical basin support (>=99% targeted). FFG nominal separately if present, never used as gate. 1h/3h observed history and future disjoint; gap last observed to t retained, no filling.',score='region-held-out weighted fixed ridge alpha1 on log1p positive future normalized flow rise as v7. Broad model variants same matched support, no tuning. Targeted motion compare rainfall QPE errors across same opportunities, not train; independent dates fixed before retrieval, no claims prospective.')
(P/'frozen.json').write_text(json.dumps(f,indent=2)+'\n');print(len(broad),len(special),f['frozen_utc'],hashlib.sha256((P/'frozen.json').read_bytes()).hexdigest())
