"""Link archived-at-cutoff rain features and subsequent independent one-hour outlet rises. No tuned alert or score."""
from pathlib import Path
import csv,gzip,datetime as dt
from collections import defaultdict
import numpy as np
from scipy.stats import spearmanr
P=Path(__file__).resolve().parent;R=P.parent
def ts(s):return dt.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()
def iso(t):return dt.datetime.fromtimestamp(t,dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
def rows(n):
 with (R/n).open() as f:return list(csv.DictReader(f))
def save(n,data):
 with (P/n).open('w',newline='') as f:w=csv.DictWriter(f,list(data[0]));w.writeheader();w.writerows(data)
def main():
 rain=defaultdict(list);q=defaultdict(dict);out=[];corr=[];group=defaultdict(list);bench=[]
 for r in rows('rain/basin-rain-series.csv'):rain[r['shift_id'],r['site']].append(r)
 with gzip.open(R/'flow/samples.csv.gz','rt') as f:
  for r in csv.DictReader(f):
   if r['status']=='Approved':q[r['shift_id'],r['site']][ts(r['valid_utc'])]=float(r['q_cfs'])
 response={(r['shift_id'],r['site']):r for r in rows('flow/response.csv')};names=['latest_15','recent_15','h1','h3'];
 for sh in rows('cohort/shifts.csv'):
  sid=sh['shift_id'];start=ts(sh['start_utc'])
  for hour in range(6):
   now=start+3600*hour;samples=[]
   for (shid,site),rf in response.items():
    if shid!=sid or rf['eligible']!='1':continue
    a=rain[sid,site];a=[r for r in a if r['archive_utc'] and ts(r['archive_utc'])<=now and r['valid_area_fraction'] and float(r['valid_area_fraction'])>=.9 and r['basin_mean_15min_in']];a.sort(key=lambda r:r['valid_utc']);
    if not a:continue
    last=a[-1];v=ts(last['valid_utc']);back=[r for r in a if ts(r['valid_utc'])>=now-3600];
    if now-v>22*60 or not back or not all(last.get('rolling_'+k+'_first_archive_utc') and ts(last['rolling_'+k+'_first_archive_utc'])<=now and last['rolling_'+k+'_basin_mean_in'] for k in ['1h','3h']):continue
    vq=q[sid,site];times=sorted(vq);tb=[t for t in times if now-600<=t<=now];tt=[t for t in times if now<t<=now+3600];
    if not tb or not tt or tt[-1]<now+3600-600 or max(np.diff([tb[-1]]+tt))>15*60:continue
    baseline=vq[tb[-1]];peak=max(vq[t] for t in tt);row=dict(shift_id=sid,clock=iso(now),site=site,name=rf['name'],rain_valid_utc=last['valid_utc'],rain_archive_utc=last['archive_utc'],q_base_valid=iso(tb[-1]),q_base_cfs=baseline,q_follow_max=peak,positive_rise_per_mi2=round(max(0,peak-baseline)/float(rf['area_mi2']),5),latest_15=float(last['basin_mean_15min_in']),recent_15=max(float(r['basin_mean_15min_in']) for r in back),h1=float(last['rolling_1h_basin_mean_in']),h3=float(last['rolling_3h_basin_mean_in']));samples.append(row);out.append(row)
   if len(samples)<3:continue
   target=[r['positive_rise_per_mi2'] for r in samples];cr=dict(shift_id=sid,clock=iso(now),n=len(samples));
   for k in names:
    x=[r[k] for r in samples];cr[k]=round(float(spearmanr(x,target).statistic),5) if min(len(set(x)),len(set(target)))>1 else None
   cr['common']=int(all(cr[k] is not None for k in names));corr.append(cr)
 save('hourly-samples.csv',out);save('hourly-ranks.csv',corr);common=[r for r in corr if r['common']];print('hourly',len(out),len(corr),len(common),{k:round(float(np.median([r[k] for r in common])),3) for k in names} if common else {})
if __name__=='__main__':main()
