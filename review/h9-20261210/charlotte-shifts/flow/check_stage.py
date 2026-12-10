"""Offline consistency check on the first two outlets by original geometry ranking; stage is not independent of rated discharge."""
import csv,gzip,json,statistics,math
import response as g
O=g.OUT
def main():
 assert g.sha((O/'stage-samples.csv.gz').read_bytes())==json.loads((O/'sources.json').read_text())['stage_sha256'];shifts=g.load_csv(O.parent/'cohort/shifts.csv');q={(r['shift_id'],r['site']):r for r in g.load_csv(O/'response.csv')};sites=[r['site'] for r in g.load_csv(O.parent/'basins/stations.csv')][:2]
 with gzip.open(O/'stage-samples.csv.gz','rt') as f:rows=list(csv.DictReader(f))
 ss=[]
 for sh in shifts:
  s,e=g.stamp(sh['start_utc']),g.stamp(sh['end_utc'])+6*g.H
  for site in sites:
   vs={g.stamp(r['valid_utc']):float(r['height_ft']) for r in rows if r['shift_id']==sh['shift_id'] and r['site']==site and r['status']=='Approved'};pre={t:v for t,v in vs.items() if s-3*g.H<=t<s};win={t:v for t,v in vs.items() if s<=t<=e};ok=g.quality(pre,s-3*g.H,s)[0] and g.quality(win,s,e)[0];r=q[sh['shift_id'],site];rec=dict(shift_id=sh['shift_id'],site=site,stage_coverage_ok=int(ok),n_approved_stage=len(pre)+len(win),stage_rise_ft='',stage_peak_utc='',q_peak_utc=r['peak_time_utc'],minutes_stage_peak_minus_q_peak='')
   if ok:
    pk=max(win.values());when=min(t for t,v in win.items() if v==pk);rec.update(stage_rise_ft=round(pk-statistics.median(pre.values()),3),stage_peak_utc=g.z(when),minutes_stage_peak_minus_q_peak=round((when-g.stamp(r['peak_time_utc']))/g.M,2) if r['eligible']=='1' else '')
   ss.append(rec)
 g.csv_write(O/'stage_check.csv',ss)
if __name__=='__main__':main()
