"""Gauge/ground/rain cross-check and descriptive out-of-shift prediction challenge; operated on frozen input-only cohort."""
from pathlib import Path
import csv,json,itertools,math
from osgeo import ogr,osr
import numpy as np
from scipy.stats import spearmanr
P=Path(__file__).resolve().parent;R=P.parent

def rows(p):
 with (R/p).open() as f:return list(csv.DictReader(f))
def write(n,rr,cols=None):
 with (P/n).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=cols or list(rr[0]));w.writeheader();w.writerows(rr)
def keyed(p):return {(r['shift_id'],r['site']):r for r in rows(p)}
def corr(a,b):return round(float(spearmanr(a,b).statistic),4) if len(a)>1 and len(set(a))>1 and len(set(b))>1 else None
def rating(a,b):return max(a,b)/min(a,b)
def tf(epsg):
 s=osr.SpatialReference();s.ImportFromEPSG(epsg);s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);return s
def main():
 rain=keyed('rain/basins.csv');flow=keyed('flow/response.csv');land=keyed('ground/context.csv');assert rain.keys()==flow.keys()==land.keys();shifts=[a['shift_id'] for a in rows('cohort/shifts.csv')];g={};trans=osr.CoordinateTransformation(tf(4326),tf(5070));census=[];ranks=[];pairs=[]
 for f in json.loads((R/'rain/basins.geojson').read_text())['features']:
  geo=ogr.CreateGeometryFromJson(json.dumps(f['geometry']));geo.Transform(trans);g[f['properties']['site']]=geo.MakeValid() if not geo.IsValid() else geo
 for k,rf in sorted(flow.items()):
  rn,ls=rain[k],land[k];elig=rf['eligible']=='1' and int(ls['available_at_shift_start'])==1 and min(float(ls['nwm_valid_pct']),float(ls['imperv_valid_pct']))>=90 and min(float(rn[x]) for x in ['pass2_valid_area_fraction','min_quarter_hour_valid_area_fraction','radar_sum_common_area_fraction'])>=.90 and int(rn['quarter_hours_valid'])==24
  census.append(dict(shift_id=k[0],site=k[1],name=rf['name'],eligible=int(elig),area=float(rf['area_mi2']),event_depth=float(rn['pass2_6h_in']),next6h_depth=float(rn['pass2_next6h_in']),radar_sum=float(rn['radar_sum_6h_in']),burst=float(rn['peak_basin_mean_15min_in']),saturation=float(ls['nwm_sat_pct']),impervious=float(ls['imperv_pct']),peak=float(rf['peak_increment_cfs_mi2']) if rf['eligible']=='1' else None,peak_utc=rf['peak_time_utc'],peak_estimated=int('estimat' in rf['peak_qualifier'].lower()),peak_near_end=rf['last_30min_peak']))
 for s in shifts:
  eligible=[r for r in census if r['eligible'] and r['shift_id']==s];ranks.append(dict(shift_id=s,n=len(eligible),**{k:corr([r[k] for r in eligible],[r['peak'] for r in eligible]) for k in ['event_depth','radar_sum','burst','saturation','impervious']}));pp=[];wet=[r for r in eligible if r['event_depth']>=2 and r['burst']>0]
  for a,b in itertools.combinations(wet,2):
   A,B=g[a['site']],g[b['site']];inter=(A.Intersection(B).Area()/min(A.Area(),B.Area())) if A.Intersects(B) else 0;ra,rd,rb=[rating(a[k],b[k]) for k in ['area','event_depth','burst']];strict=inter<.01 and rd<=1.25 and rb<=1.30 and ra<=2;pp.append(dict(shift_id=s,a=a['site'],b=b['site'],distance=math.log(ra*rd*rb),overlap_fraction=round(inter,6),area_ratio=round(ra,5),depth_ratio=round(rd,5),burst_ratio=round(rb,5),strict=int(strict),featured=0,response_a=a['peak'],response_b=b['peak'],saturation_a=a['saturation'],saturation_b=b['saturation']));
  strict=sorted((p for p in pp if p['strict']),key=lambda p:(p['distance'],p['a'],p['b']));
  if strict:strict[0]['featured']=1
  pairs.extend(pp)
 write('basins.csv',census);write('within-shift-ranks.csv',ranks);write('pairs.csv',pairs,['shift_id','a','b','distance','overlap_fraction','area_ratio','depth_ratio','burst_ratio','strict','featured','response_a','response_b','saturation_a','saturation_b']);valid=[r for r in census if r['eligible']];out=[];score=[]
 for both in [False,True]:
  for row in valid:
   train=[r for r in valid if r['shift_id']!=row['shift_id'] and (not both or r['site']!=row['site'])];res={k:row[k] for k in ['shift_id','site','peak']};res.update(block='shift_and_site' if both else 'shift',training_n=len(train));y=np.log1p([max(0,r['peak']) for r in train]);
   for name,keys in [('rain',['radar_sum','burst']),('rain_ground',['radar_sum','burst','saturation','impervious'])]:
    V=lambda r:[math.log1p(r[k]) if k in ['radar_sum','burst'] else r[k] for k in keys];x=np.array([V(r) for r in train]);mu,sd=x.mean(0),x.std(0);assert (sd>0).all();X=(x-mu)/sd;w=np.linalg.solve(X.T@X+5*np.eye(len(keys)),X.T@(y-y.mean()));yp=max(0,float(y.mean()+(np.array(V(row))-mu)/sd@w));res[name+'_log_pred']=round(yp,6);res[name+'_abs_log_err']=round(abs(yp-math.log1p(max(0,row['peak']))),6)
   out.append(res)
 for block in ['shift','shift_and_site']:
  for s in shifts+['all']:
   rr=[r for r in out if r['block']==block and (s=='all' or r['shift_id']==s)];row=dict(block=block,shift_id=s,n=len(rr));
   for model in ['rain','rain_ground']:
    errs=[r[model+'_abs_log_err'] for r in rr];row[model+'_mae_log']=round(float(np.mean(errs)),5);row[model+'_spearman']=corr([r[model+'_log_pred'] for r in rr],[r['peak'] for r in rr]) if s!='all' else None
   row['change_in_mae_log']=round(row['rain_ground_mae_log']-row['rain_mae_log'],5);score.append(row)
 write('held-shift-predictions.csv',out);write('model-comparison.csv',score);print('Eligible:',len(valid),'strict matches:',sum(p['strict'] for p in pairs));print(score[6],score[13])
if __name__=='__main__':main()
