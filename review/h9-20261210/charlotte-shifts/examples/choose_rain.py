"""Pick desk examples from radar only, before examining their outlet responses or gauge rain."""
import csv,json,hashlib
from collections import defaultdict
from datetime import datetime,timedelta
from pathlib import Path
P=Path(__file__).resolve().parent;B=P.parent
def read(p):
 with (B/p).open() as f:return list(csv.DictReader(f))
def date(s):return datetime.fromisoformat(s.replace('Z','+00:00'))
def z(t):return t.strftime('%Y-%m-%dT%H:%M:%SZ')
def build():
 rfile='rain/basin-rain-series.csv';series=read(rfile);sh={s['shift_id']:(date(s['start_utc']),date(s['end_utc'])) for s in read('cohort/shifts.csv')};groups=defaultdict(list)
 for r in series:groups[r['shift_id'],r['site']].append(r)
 eligible={'accumulation':[],'burst':[],'uninterrupted_moderate_sensitivity':[]}
 for (sid,site),rr in groups.items():
  rr.sort(key=lambda r:r['valid_utc']);st,en=sh[sid]
  for i,row in enumerate(rr):
   if i<11:continue
   twelve=rr[i-11:i+1];v=date(row['valid_utc']);
   if any(not r['archive_utc'] or not r['basin_mean_15min_in'] or float(r['valid_area_fraction'])<.9 for r in twelve):continue
   t=max(date(r['archive_utc']) for r in twelve);clock=max(st,t.replace(second=0,microsecond=0)+(timedelta(minutes=1) if t.second or t.microsecond else timedelta(0)));assert all(date(r['valid_utc'])<=date(r['archive_utc']) for r in twelve)
   if not(st<=clock<en and v>=st and 0 <= (clock-v).total_seconds()<=22*60):continue
   if any(r['archive_utc'] and date(r['archive_utc'])<=clock for r in rr[i+1:]):continue
   # Look back from *desk time*, reproducing at-most-60-min burst memory. Also require last 4 successive valid intervals below threshold.
   hour=[r for r in rr if r['archive_utc'] and clock-timedelta(hours=1)<=date(r['valid_utc'])<=clock and date(r['archive_utc'])<=clock];assert hour
   r15=float(row['basin_mean_15min_in']);r3=float(row['rolling_3h_basin_mean_in']);hmax=max(float(r['basin_mean_15min_in']) for r in hour);mx4=max(float(r['basin_mean_15min_in']) for r in twelve[-4:]);rec=dict(shift_id=sid,site=site,decision_utc=z(clock),valid_ending_utc=row['valid_utc'],first_archive_of_complete_window_utc=z(t),latest_15min_in=r15,largest_15min_previous_hour_in=hmax,last_four_quarter_max_in=mx4,rolling_1h_in=float(row['rolling_1h_basin_mean_in']),rolling_3h_in=r3)
   eligible['burst'].append((r15,rec))
   if max(hmax,mx4)<.25:eligible['accumulation'].append((r3,rec))
   if max(float(r['basin_mean_15min_in']) for r in twelve)<.25:eligible['uninterrupted_moderate_sensitivity'].append((r3,rec))
 picks={k:sorted(v,key=lambda item:(-item[0],item[1]['decision_utc'],item[1]['site']))[0][1] for k,v in eligible.items()};o={'rule':'Maximize the basin-mean 3h radar depth where no basin-mean 15min depth >=0.25in in the last four most recent fields or preceding 60 desk minutes; separately maximize the latest 15min basin-mean depth. Search frozen six shifts and ten basins using unique radar valid times at their first on-shift eligible minute and end valid >=shift start. ≥90% coverage on every frame; earliest decision, then site ID break ties. A supplementary sensitivity excludes any basin-mean burst during the entire 3h, added to distinguish an older burst from prolonged moderate rain. All selections use radar only. Neither uses impacts, USGS flows or gauge precipitation. Pre-shift rain may contribute to 3h totals.','input_sha256':hashlib.sha256((B/rfile).read_bytes()).hexdigest(),'candidate_count':{k:len(v) for k,v in eligible.items()},'chosen':picks};(P/'selection.json').write_text(json.dumps(o,indent=2)+'\n');return o
if __name__=='__main__': print(json.dumps(build(),indent=2))
