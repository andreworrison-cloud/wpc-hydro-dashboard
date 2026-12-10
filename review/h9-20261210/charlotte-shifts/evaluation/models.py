"""Freeze two St Louis models; transfer unchanged to Charlotte. Compare the same local models and duration variables with shift holdouts. Python/NumPy/SciPy."""
from pathlib import Path
import argparse,csv,json,itertools,hashlib
import numpy as np
from scipy.stats import spearmanr
P=Path(__file__).resolve().parent;R=P.parent
models=dict(rain=['radar_sum','burst'],rain_ground=['radar_sum','burst','saturation','impervious'],rain_duration=['radar_sum','burst','h1','h3'],rain_duration_ground=['radar_sum','burst','h1','h3','saturation','impervious']); rainvars=['radar_sum','burst','h1','h3']
def rows(p):
 with p.open() as f:return list(csv.DictReader(f))
def keyed(p):return {(r['shift_id'],r['site']):r for r in rows(p)}
def write(n,rr,keys=None):
 with (P/n).open('w',newline='') as fp:
  w=csv.DictWriter(fp,keys or list(rr[0]));w.writeheader();w.writerows(rr)
def cal(rows,keys):
 x=np.array([vec(r,keys) for r in rows]);mu=x.mean(0);sd=x.std(0);assert (sd>0).all();x=(x-mu)/sd;y=np.log1p([max(0,float(r['peak'])) for r in rows]);coef=np.linalg.solve(x.T@x+5*np.eye(len(keys)),x.T@(y-y.mean()));return dict(keys=keys,mean=mu.tolist(),sd=sd.tolist(),beta=coef.tolist(),intercept=float(y.mean()),n=len(y))
def vec(r,keys):return [np.log1p(float(r[k])) if k in rainvars else float(r[k]) for k in keys]
def pred(r,m):return max(0,m['intercept']+float(np.dot((np.array(vec(r,m['keys']))-m['mean'])/m['sd'],m['beta'])))
def freeze(stl):
 p=stl/'evaluation/basins.csv';tr=[r for r in rows(p) if r['eligible']=='1'];assert len(tr)==59;return dict(source_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),models={k:cal(tr,models[k]) for k in ['rain','rain_ground']})
def cor(x,y):return round(float(spearmanr(x,y).statistic),5) if len(x)>1 and len(set(x))*len(set(y)) and len(set(x))>1 and len(set(y))>1 else None
def cutoff(x,m):return x!='' and float(x)>=m
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--stl',type=Path,default=P.parents[1]/'silent-shifts');ap.add_argument('--freeze',action='store_true');arg=ap.parse_args();path=P/'frozen-stl-fit.json'
 if arg.freeze:path.write_text(json.dumps(freeze(arg.stl),indent=2)+'\n');return
 frozen=json.loads(path.read_text());assert freeze(arg.stl)==frozen;rain=keyed(R/'rain/basins.csv');flow=keyed(R/'flow/response.csv');gr=keyed(R/'ground/context.csv');assert rain.keys()==flow.keys()==gr.keys();ca=[];scores=[];pp=[];rk=[];pairs=[];manifest=rows(R/'cohort/shifts.csv');shifts=[r['shift_id'] for r in manifest]
 for k in sorted(flow):
  a,b,c=flow[k],rain[k],gr[k];elig=a['eligible']=='1' and int(b['quarter_hours_valid'])==24 and c['available_at_shift_start']=='1' and all(cutoff(b[n],.9) for n in ['radar_sum_common_area_fraction','min_quarter_hour_valid_area_fraction','pass2_valid_area_fraction']) and all(cutoff(c[n],90) for n in ['nwm_valid_pct','imperv_valid_pct']);row=dict(shift_id=k[0],site=k[1],name=a['name'],eligible=int(elig),area=a['area_mi2'],peak=a['peak_increment_cfs_mi2'] if a['eligible']=='1' else '',time=a['peak_time_utc'],edge=a['last_30min_peak'],estimated=a['peak_qualifier'],post=b['pass2_next6h_in'],event_depth=b['pass2_6h_in'],radar_sum=b['radar_sum_6h_in'],burst=b['peak_basin_mean_15min_in'],h1=b['peak_basin_mean_1h_in'],h3=b['peak_basin_mean_3h_in'],saturation=c['nwm_sat_pct'],impervious=c['imperv_pct']);ca.append(row)
 write('basins.csv',ca);valid=[r for r in ca if r['eligible']];
 for s in shifts:
  rr=[r for r in valid if r['shift_id']==s]; assert len(rr)>=2;rk.append(dict(shift_id=s,n=len(rr),**{k:cor([float(r[k]) for r in rr],[float(r['peak']) for r in rr]) for k in ['event_depth','radar_sum','burst','h1','h3','saturation','impervious']}));wet=[r for r in rr if float(r['event_depth'])>=2 and float(r['burst'])>0];possible=[]
  for a,b in itertools.combinations(wet,2):
   d={k:max(float(a[k]),float(b[k]))/min(float(a[k]),float(b[k])) for k in ['area','event_depth','burst']};ok=d['area']<=2 and d['event_depth']<=1.25 and d['burst']<=1.30 # Geographic overlap <1% guaranteed by the initial census, not by these rain values.
   possible.append(dict(shift_id=s,a=a['site'],b=b['site'],strict=int(ok),distance=np.log(np.prod(list(d.values()))),featured=0,**d,peak_a=a['peak'],peak_b=b['peak']));
  oks=sorted((r for r in possible if r['strict']),key=lambda r:(r['distance'],r['a'],r['b']));
  if oks:oks[0]['featured']=1
  pairs.extend(possible)
  for name,ks in models.items():
   for block in ['transfer','local_held_shift']:
    if block=='transfer' and name not in frozen['models']:continue
    m=frozen['models'][name] if block=='transfer' else cal([r for r in valid if r['shift_id']!=s],ks)
    for r in rr:
     yp=pred(r,m);qq=float(r['peak']);pp.append(dict(shift_id=s,site=r['site'],block=block,model=name,peak=qq,pred_log=yp,abs_log_error=abs(yp-np.log1p(max(0,qq))),pred_specific_flow=np.expm1(yp)))
 write('paired-exposures.csv',pairs,['shift_id','a','b','strict','distance','featured','area','event_depth','burst','peak_a','peak_b']);write('within-shift-ranks.csv',rk);write('predictions.csv',pp)
 for block,name in sorted({(r['block'],r['model']) for r in pp}):
  for s in shifts+['ALL']:
   rr=[r for r in pp if r['block']==block and r['model']==name and (s=='ALL' or r['shift_id']==s)];u=[r['abs_log_error'] for r in rr];ys=[r['peak'] for r in rr];yp=[r['pred_log'] for r in rr];scores.append(dict(block=block,model=name,shift_id=s,n=len(rr),mean_abs_log_error=round(float(np.mean(u)),5),median_abs_log_error=round(float(np.median(u)),5),rank_r=cor(ys,yp) if s!='ALL' else None))
 write('scores.csv',scores);print([r for r in scores if r['shift_id']=='ALL'])
if __name__=='__main__':main()
