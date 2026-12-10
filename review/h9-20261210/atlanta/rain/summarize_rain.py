"""Desk replay thresholds specified before inspecting outputs. Research cues only."""
import csv,json
from datetime import timedelta
import numpy as np
from rain_replay import OUT, reportpoints, dt, utc, NAMES
T={
 'rate_1in_h_2frames':('PrecipRate',25.4,2),
 'rate_2in_h_2frames':('PrecipRate',50.8,2),
 'q15_quarter_in':('RadarOnly_QPE_15M',6.35,1),
 'q15_half_in':('RadarOnly_QPE_15M',12.7,1),
 'q60_one_in':('RadarOnly_QPE_01H',25.4,1),
 'q60_two_in':('RadarOnly_QPE_01H',50.8,1)}
def first(vv,valid,when,th,n,step):
 c=[]
 for i in range(n-1,len(vv)):
  sl=slice(i+1-n,i+1);vals=vv[sl];times=valid[sl];ready=when[sl]
  if not (np.all(np.isfinite(vals)) and np.all(vals>=th) and all(ready) and all(dt(b)-dt(a)==timedelta(minutes=step) for a,b in zip(times,times[1:]))):continue
  ts=max(ready);c.append((ts,times[-1],i==n-1))
 return min(c) if c else ('','',False)
def write(name,rows):
 with (OUT/name).open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def main():
 z=np.load(OUT/'rainfall-native-crops.npz'); a=[]; peaks=[]; counts=[]; report0=dt('2026-12-04T18:25:00Z')
 for p in reportpoints():
  if p['valid_utc']:
   report=dt(p['valid_utc'].replace('/','-').replace(' ','T')+':00Z')
  else:report=None
  for k,(field,threshold,n) in T.items():
   data=z[field][:,p['row'],p['col']].copy();valid=z[field+'_valid'].tolist();when=z[field+'_archive'].tolist()
   t,vt,left=first(data,valid,when,threshold,n,NAMES[field][0]); cut=dt(t) if t else None
   a.append({'site':p['location'],'report_utc':utc(report) if report else '', 'criterion':k,'threshold_native':threshold,'first_source_valid_utc':vt,'first_archive_available_utc':t,'relative_to_own_report_min':round((report-cut).total_seconds()/60,1) if report and cut else '', 'relative_to_first_report_min':round((report0-cut).total_seconds()/60,1) if cut else '', 'at_left_boundary':left, 'all_frames_valid_at_site':bool(np.isfinite(data).all())})
  for f in NAMES:
   v=z[f][:,p['row'],p['col']];available=np.array([bool(t) and dt(t)<=report0 for t in z[f+'_archive']]); cutoff=available&np.isfinite(v)
   avail=v[cutoff]
   peaks.append({'site':p['location'],'product':f,'minimum_before_first_report':round(float(np.min(avail)),2) if len(avail) else '', 'peak_before_first_report':round(float(np.max(avail)),2) if len(avail) else '', 'max_through_last_valid_frame':round(float(np.nanmax(v)),2) if np.isfinite(v).any() else '', 'n_before_first_report':int(cutoff.sum()),'total_expected':len(v),'n_valid':int(np.isfinite(v).sum())})
 for k in T:
  ss=[r for r in a if r['report_utc'] and r['criterion']==k]
  leads=[float(r['relative_to_own_report_min']) for r in ss if r['relative_to_own_report_min']!='']
  earliest=[r['first_archive_available_utc'] for r in ss if r['first_archive_available_utc']]
  counts.append({'criterion':k,'sites':len(ss),'before_own_report':sum(x>0 for x in leads),'before_first_report':sum(r['relative_to_first_report_min']!='' and r['relative_to_first_report_min']>0 for r in ss),'earliest_any_utc':min(earliest) if earliest else '', 'sites_ever_crossed_in_review':len(leads)})
 write('timing-by-site.csv',a);write('point-peaks.csv',peaks);write('timing-summary.csv',counts)
 print(json.dumps(counts))
if __name__=='__main__':main()
