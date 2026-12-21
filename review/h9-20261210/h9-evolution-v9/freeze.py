from pathlib import Path
from datetime import datetime,timezone,timedelta
import json,hashlib
P=Path(__file__).resolve().parent; B=P.parent
D=json.load(open(B/'inputs/v4/phase5/publish/data.json'))
V=json.load(open(B/'nowcast/frozen.json'))
def iso(t):return t.isoformat().replace('+00:00','Z')
def case(region,date,hour,role):
 t=datetime.fromisoformat(date+'T'+hour+':00:00+00:00');s=t-timedelta(hours=4)
 return dict(id=region+'-'+date.replace('-','')+'-'+hour,region=region,source='new',start=iso(s),end=iso(t+timedelta(hours=3)),decision=iso(t),init=iso(t-timedelta(hours=2)),role=role,box=D['regions'][region]['box'],sites=[s['id']for s in D['regions'][region]['sites']],wfo={'hou':'HGX','tpa':'TBW'}[region])
new=[case('hou','2024-05-02','14','documented event; new rainfall replay geography'),case('tpa','2024-08-05','02','documented tropical event; new rainfall replay geography')]
# comparator anchors use same local-hour-equivalent UTC; Tampa UTC anchor falls before local midnight, control MUST include both local days.
# use early afternoon UTC Tampa for candidate dry control; exact clock differs and is explicitly recorded.
f=dict(frozen_utc=datetime.now(timezone.utc).isoformat(),parent='351b0ea7f74eb81d7c9c0aa7c6b12a889faead6b',v8_archive_sha256='b76e024a72bc4f1640351e3eb0901d393fb78d67fc53b995f0d5c14df1ec442e',prior=V['targeted'],new_events=new,control_rule='first listed dual-station daily totals <0.01 in; if incomplete retain as unscreened candidate and do not claim dry. Houston decision 14Z; Tampa decision 16Z for same local-day prior/future support. Confirm actual complete basin radar + Pass2 rain <=.05 inches before quiet label; no missing values as zero.',methods={
'stationary':'v8 same 30min mean',
'motion':'v8 exact fixed translation',
'hrrr':'v8 fixed init t−2h, liquid/land',
'blend':'50/50 first hour, HRRR only hours 2–3',
'growth':'Translate older mean with current fixed motion; residual latest minus translated old, Gaussian sigma 3 grid cells normalized finite support >=0.90. At future 15min center project current mean and residual; additive factor 1-exp(-elapsed_hours) times 2, clip [0,2*current+0.05 inch per 15min]. No claim of physical cell initiation.',
'adaptive':'First hour 0.25 to 0.75 motion-growth weight, using mean regional correlation, previous pair displacement agreement and local normalized residual, fixed mapping; when search boundary hit or previous pair unavailable weight <=0.25; dry no growth forecast if neighboring advected baseline absent. HRRR rest of 3h. No fill of unavailable predictions. Fixed thresholds, no calibration.',
'disagreement':'Absolute difference of moving radar and HRRR on common support >=0.25 inches in 1h; signed difference and residual as diagnostics only; min/max range not probability. Stratify observed >0.5 in and <=0.05 in. No score gate for landscape.',
'verification':'Same finite common mask across all candidates and verifying radar, >=99% exact basin area. Separate all-candidate common mask with retrospective hourly MultiSensor QPE Pass2 (where available). Use observed rain outcomes only in scoring. New sites approved stream chain, no reconstructed receipt. Report low-rain and wet comparisons; regional equal shift weights; development versus new geography separately.'})
(P/'frozen.json').write_text(json.dumps(f,indent=2)+'\n');print(f['frozen_utc'],hashlib.sha256((P/'frozen.json').read_bytes()).hexdigest())
