"""Independent sample-level arithmetic, outcome subsets and shift summaries; stdlib + packaged CSVs only."""
import csv,gzip,datetime as dt,statistics,json,math
from pathlib import Path
from collections import Counter
O=Path(__file__).resolve().parent
R=list(csv.DictReader((O/'response.csv').open()));F=list(csv.DictReader((O.parent/'cohort/shifts.csv').open()));S=list(csv.DictReader(gzip.open(O/'samples.csv.gz','rt')))
def t(x):return dt.datetime.fromisoformat(x.replace('Z','+00:00'))
def med(vals):return round(statistics.median(vals),3) if vals else None
out=[]
for sh in F:
 same=[r for r in R if r['shift_id']==sh['shift_id']];valid=[r for r in same if r['eligible']=='1'];nom=med([float(r['peak_increment_cfs_mi2']) for r in valid]);raw=[];during=[];A=t(sh['start_utc']);B=t(sh['end_utc'])
 for r in valid:
  x={t(y['valid_utc']):float(y['q_cfs']) for y in S if y['site']==r['site'] and y['shift_id']==sh['shift_id'] and y['status']=='Approved'};base=statistics.median(v for u,v in x.items() if A-dt.timedelta(hours=3)<=u<A);ev={u:v for u,v in x.items() if A<=u<=B+dt.timedelta(hours=6)};pk=max(ev.values());ar=float(r['area_mi2']);v=(pk-base)/ar;raw.append(v);eps=.000501;assert abs(v-float(r['peak_increment_cfs_mi2']))<=eps;assert min(u for u in ev if ev[u]==pk)==t(r['peak_time_utc']);assert abs(max((vv-ev[u-dt.timedelta(hours=1)])/ar for u,vv in ev.items() if u-dt.timedelta(hours=1) in ev)-float(r['max_1h_increment_cfs_mi2']))<=eps;during.append((max(v for u,v in ev.items() if u<=B)-base)/ar)
 assert not raw or abs(nom-statistics.median(raw))<.001
 out.append(dict(shift_id=sh['shift_id'],usable=len(valid),without_estimated_peak=sum('ESTIMAT' not in r['peak_qualifier'].upper() for r in valid),near_right_edge=sum(int(r['last_30min_peak']) for r in valid),median_peak_increment_cfs_mi2=med(raw),min_peak_increment_cfs_mi2=round(min(raw),3) if raw else None,max_peak_increment_cfs_mi2=round(max(raw),3) if raw else None,median_through_shift_end_only=med(during),median_excluding_estimated_peaks=med([v for r,v in zip(valid,raw) if 'ESTIMAT' not in r['peak_qualifier'].upper()]),median_excluding_near_edge_peaks=med([v for r,v in zip(valid,raw) if r['last_30min_peak']=='0'])))
with (O/'shift_response.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,list(out[0]));w.writeheader();w.writerows(out)
print('Recovered all eligible peak amounts/times and exact 1h changes from packaged samples; estimated, fixed-window and near-edge sensitivities written.')
