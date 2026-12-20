import json,datetime,hashlib,csv
from pathlib import Path
P=Path(__file__).resolve().parent; base=P.parent
d=json.load(open(base/'inputs/v4/phase5/publish/data.json'))
cases=[]
for c in d['cases']:
 if c['group'] not in ['2024','2025','2026'] or not c['basins']: continue
 sites=sorted(s['id'] for s in d['regions'][c['city']]['sites'] if s['id'].startswith('USGS-') and .5<=s['area']<=200 and s['id'] in c['basins'])
 if sites:cases.append(dict(id=c['id'],region=c['city'],start=c['start'],end=c['end'],role=c['kind'],sites=sites,source='v4'))
r=list(csv.DictReader(open(base/'work/out/new-basins.csv')))
for c in json.load(open(base/'work/frozen.json'))['cases']:
 cases.append(dict(id=c['id'],region=c['region'],start=c['start'],end=c['end'],role=c['role'],source='v6',sites=sorted(s['site'] for s in r if s['case']==c['id'] and .5<=float(s['area'])<=200)))
k=[x for x in csv.DictReader(open(base/'work/out/profile-rows.csv')) if x['case']=='kerr-20250704' and x['scope']=='gauge basin' and .5<=float(x['area'])<=200]
if k:cases.append(dict(id=k[0]['case'],region='kerr',start=k[0]['start'],end=k[0]['end'],role=k[0]['role'],source='v5',sites=sorted(x['site'] for x in k)))
f=dict(frozen_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),purpose='Retrospective approved discharge rise, not flash flood probability or prospective skill',cases=cases,selection='All non-postfire USGS 0.5–200 mi2 basin cases in v4 groups 2024/2025/2026, excluding no geometry; all comparable v6 STL/KY & v5 Kerr primary basins. Previously selected research events; no selection using newly acquired discharge.',radar_anchors_hours=[4,5],nominal_anchors_hours=[1,2,3],horizons_hours=[1,3],radar_durations_min=[15,30,60,180],target='max(0, max at all 15min timestamps in (t,t+h] Q minus Q(t)) / drainage area',coverage_pct=99.99,approval='Approved only, unit ft^3/s, unique nonnegative finite value, no qualifiers except REVISED; 15-minute exact chain incl t-60 through t+h; no interpolation',clock='Radar quarter valid consecutive, archive modified <= decision t, lag dynamic latest eligible <= t, no more than 30 min old; soil valid and created <= shift start; historical static covariates not contemporaneous; no receipt inference. QPF archive modified <= decision; FFG nominal only and separated.',predictors='Radar-only models separate durations and all; persistence retrospective proxy (past gauge level and positive rise); combined all durations + proxy, then + area/impervious/slope/soil. Forecast nominal paired ratio, plus landscape, QPF-only control. Equal case then region weights, held-out whole regions; fixed ridge alpha=1 on training weighted standardized log1p response, nonnegative predicted log; report MAE log, MAE physical, per region; all ablations exact same rows per horizon/experiment; no tuning or skill claims.',exclusions='No postfire sediment, no warnings/lead, no new case selected from observed rises; no inference of verified no flooding. Anchors may have future response up to 2h after frozen 6h forcing shift.')
(P/'frozen.json').write_text(json.dumps(f,indent=2)+'\n')
print(len(cases),sum(len(c['sites'])for c in cases),len(set(c['region']for c in cases)),f['frozen_utc'],hashlib.sha256((P/'frozen.json').read_bytes()).hexdigest())
