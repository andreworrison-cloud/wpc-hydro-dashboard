"""How much do point placement, earlier heavy rain and criterion choice affect timing?"""
import numpy as np
from datetime import timedelta
from summarize_rain import T,first,write
from rain_replay import OUT,dt,utc,reportpoints,NAMES
REFERENCE_TIMES=['17:00','17:30','18:00','18:15','18:21','18:25','18:45','19:00','19:05','19:10']
def main():
 z=np.load(OUT/'rainfall-native-crops.npz')
 rows=[]; sensitivity=[]
 for p in reportpoints():
  rr,cc=p['row'],p['col']
  for k,(field,th,n) in T.items():
   val=z[field+'_valid'].tolist(); post=z[field+'_archive'].tolist(); step=NAMES[field][0]
   cube=z[field][:,rr-1:rr+2,cc-1:cc+2]
   neighborhood=np.where(np.isfinite(cube).all(axis=(1,2)),np.median(cube,axis=(1,2)),np.nan)
   one=cube[:,1,1]
   for method,series in [('site_cell',one),('median_of_nine',neighborhood)]:
    t,v,left=first(series,val,post,th,n,step)
    rt=p['valid_utc'].replace('/','-').replace(' ','T')+':00Z' if p['valid_utc'] else ''
    sensitivity.append(dict(site=p['location'],criterion=k,spatial_sample=method,first_ready=t,first_valid=v,lead_vs_site_min=round((dt(rt)-dt(t)).total_seconds()/60,1) if t and rt else '',at_left_boundary=left))
   for cut in REFERENCE_TIMES:
    at=dt('2026-12-04T'+cut+':00Z')
    usable=[i for i in range(len(val)) if post[i] and dt(post[i])<=at];i=max(usable,default=-1)
    if i<n-1:continue
    sl=slice(i+1-n,i+1);age=(at-dt(val[i])).total_seconds()/60
    # Do not insert missing frames or persist an alert, use latest known evidence only.
    if age>step+10:continue
    ct=(at-dt(val[i])).total_seconds()/60
    eligible=all(post[j] and dt(post[j])<=at for j in range(i+1-n,i+1)) and all(dt(val[j])-dt(val[j-1])==timedelta(minutes=step) for j in range(i+2-n,i+1))
    rows.append(dict(site=p['location'],snapshot_utc=utc(at),criterion=k,source_valid=val[i],source_ready=post[i],source_age_min=round(ct,1),value_center=round(float(one[i]),3),value_neighborhood_median=round(float(neighborhood[i]),3),criterion_active_center=bool(eligible and np.all(one[sl]>=th)),criterion_active_median=bool(eligible and np.all(neighborhood[sl]>=th))))
 write('spatial-sensitivity.csv',sensitivity);write('desk-snapshots.csv',rows)
if __name__=='__main__':main()
