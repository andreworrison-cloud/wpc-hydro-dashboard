"""Optional hydrograph integral over two fixed windows: water depth over published drainage area. No rainfall attribution."""
from pathlib import Path
import sys,datetime as dt,csv,gzip,collections
import response as g
O=Path(__file__).resolve().parent

def volume(t0,t1,vals,base,area):
 # Follow the gauge QC policy on interior gaps, but do not extrapolate either end.
 tt=sorted(t for t in vals if t0<=t<=t1)
 if len(tt)<2:return ('','','')
 vol=0;positive=0
 for a,b in zip(tt,tt[1:]):
  sec=(b-a).total_seconds();assert 0<sec<=1800
  v0,v1=vals[a]-base,vals[b]-base;vol+=sec*(v0+v1)/2
  if v0*v1<0:
   pos=max(v0,v1);positive+=.5*pos*pos/abs(v0-v1)*sec
  else:positive+=sec*(max(0,v0)+max(0,v1))/2
 norm=12/(area*5280*5280)
 return round(vol*norm,6),round(positive*norm,6),round(100*(tt[-1]-tt[0])/(t1-t0),3)

def main():
 shifts={r['shift_id']:r for r in g.load_csv(O.parent/'cohort/shifts.csv')};rr=g.load_csv(O/'response.csv');obs=collections.defaultdict(dict)
 with gzip.open(O/'samples.csv.gz','rt') as f:
  for r in csv.DictReader(f):
   if r['status']=='Approved':obs[(r['shift_id'],r['site'])][g.stamp(r['valid_utc'])]=float(r['q_cfs'])
 out=[]
 for r in rr:
  vals=obs[r['shift_id'],r['site']];sh=shifts[r['shift_id']];s=g.stamp(sh['start_utc']);e=g.stamp(sh['end_utc']);a=float(r['area_mi2']);row={k:r[k] for k in ['shift_id','site','eligible']}
  for title,stop in [('through_shift',e),('through_following_6h',e+g.H*6)]:
   t=volume(s,stop,vals,float(r['baseline_q_cfs']),a) if row['eligible']=='1' else ('','','')
   row.update({title+'_signed_depth_in':t[0],title+'_positive_depth_in':t[1],title+'_sampled_duration_pct':t[2]});
  out.append(row)
 g.csv_write(O/'excess-volume.csv',out)
if __name__=='__main__':main()
