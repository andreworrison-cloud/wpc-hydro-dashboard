"""Frozen four-metro training sample, held-out two terrain regimes. No fitting on the new sites.
Retrospective rain and stream magnitudes, not a forecast score.
"""
import csv,json,math,sys
from collections import defaultdict
from pathlib import Path
from datetime import datetime,timedelta,timezone
from itertools import combinations
import numpy as np
from scipy.stats import spearmanr
from metrics import table
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'atlas'))
from transfer import compare
def rd(p):return list(csv.DictReader(p.open()))
def join(path):
 rows=rd(path/'responses.csv');dur={(r['shift'],r['site']):r for r in rd(path/'duration.csv')};assert len(rows)==len(dur)
 for r in rows:
  x=dur[r['shift'],r['site']];assert r['site']==x['site']
  r.update(x)
  for k in ['prior_in','max60_in']:r[k+'_ln']=math.log1p(float(r[k])) if r[k] else ''
 return rows
def valid(r):
 return (r['status']=='approved' and r['edge']=='0' and all(r[k] for k in ['peak','radar_in','burst_in','sat_pct','imperv_pct','slope_pct','prior_in','max60_in']) and float(r['sat_cov_pct'])>=90 and float(r['imp_cov_pct'])>=90 and float(r['slope_cov_pct'])>=90 and float(r['rain_cov_pct'])>=90 and float(r['prior_cov_pct'])>=90)
def t(r):return datetime.fromisoformat(r['start'])
def rho(a):
 x=[float(r['pred_log'])for r in a];y=[float(r['obs_log'])for r in a]
 if len(x)<3 or len(set(x))<2 or len(set(y))<2:return None
 return float(spearmanr(x,y).statistic)
base=['radar_in','burst_in']
models={'rain':base,'rain_ground':base+['sat_pct','imperv_pct'],'rain_ground_slope':base+['sat_pct','imperv_pct','slope_pct'],'rain_ground_prior':base+['sat_pct','imperv_pct','prior_in_ln'],'rain_ground_hour_prior':base+['sat_pct','imperv_pct','prior_in_ln','max60_in_ln']}
def main():
 test=join(P);train=join(P.parent/'transfer');a=[r for r in test if valid(r)];b=[r for r in train if valid(r)]
 assert not set(r['site']for r in a)&set(r['site']for r in b)
 # Fit independent earlier 4-city archive only. All fields, penalty and sample rules fixed.
 details=[]
 for city in ('avl','tpa'):
  targets=[r for r in a if r['city']==city]
  earlier=[r for r in b if all(abs(t(r)-t(s))>=timedelta(hours=72)for s in targets)]
  for k,fields in models.items():
   pred,truth=compare(earlier,targets,fields)
   for r,p,y in zip(targets,pred,truth):
    details.append(dict(city=city,shift=r['shift'],site=r['site'],model=k,train=len(earlier),pass2_in=r['pass2_in'],following_in=r['following_in'],pred_log=float(p),obs_log=float(y),error=abs(float(p-y))))
 table('predictions',details)
 out=[]
 for city in ('avl','tpa','all'):
  for wet in (False,True):
   for k in models:
    l=[r for r in details if r['model']==k and (city=='all' or r['city']==city) and (not wet or float(r['pass2_in'])>=.2)]
    g=defaultdict(list)
    for r in l:g[r['shift']].append(r)
    ranks=[rho(x)for x in g.values()];ranks=[x for x in ranks if x is not None]
    first=[]
    for x in g.values():
     if rho(x)is None:continue
     p=np.array([r['pred_log']for r in x]);y=np.array([r['obs_log']for r in x])
     if (p==p.max()).sum()==(y==y.max()).sum()==1:first.append(int(p.argmax()==y.argmax()))
    out.append(dict(region=city,wet_only=int(wet),model=k,n=len(l),mae=round(float(np.mean([r['error']for r in l])),5)if l else None,rankable=len(ranks),median_rho=round(float(np.median(ranks)),4)if ranks else None,unique_max_windows=len(first),first_match=sum(first)))
 table('scores',out)
 # All matching uses rain only, before response criteria; new rules fixed using Kansas City failure.
 pairs=[]
 for k in sorted({r['shift']for r in test}):
  group=[r for r in test if r['shift']==k];choices=[]
  for x,y in combinations(sorted(group,key=lambda x:x['site']),2):
   nums=lambda r,f:float(r[f])
   if min(nums(r,'pass2_in')for r in (x,y))<.2 or min(nums(r,f)for r in (x,y)for f in ('burst_in','max60_in'))<=0:continue
   gaps={f:max(nums(x,f),nums(y,f))/min(nums(x,f),nums(y,f))for f in ('area_mi2','pass2_in','burst_in','max60_in')}
   if gaps['area_mi2']>2 or max(gaps[f]for f in ('pass2_in','burst_in','max60_in'))>1.25 or abs(nums(x,'prior_in')-nums(y,'prior_in'))>.25:continue
   choices.append((sum(math.log(gaps[f])for f in ('pass2_in','burst_in','max60_in')),x['site'],y['site'],x,y,gaps))
  used=set()
  for _,i,j,x,y,g in sorted(choices):
   if i in used or j in used:continue
   used.update((i,j));ok=valid(x)and valid(y)
   pairs.append(dict(shift=k,first=i,second=j,**g,prior_gap=round(abs(float(x['prior_in'])-float(y['prior_in'])),6),usable=int(ok),delta_peak=round(float(x['peak'])-float(y['peak']),5)if ok else None,delta_imperv=round(float(x['imperv_pct'])-float(y['imperv_pct']),5),delta_sat=round(float(x['sat_pct'])-float(y['sat_pct']),5),delta_slope=round(float(x['slope_pct'])-float(y['slope_pct']),5)))
 if pairs:table('matched',pairs)
 print('primary',len(a),'training pool',len(b),'pairs',len(pairs),sum(r['usable'] for r in pairs))
 for r in out:
  if r['region']=='all':print(r)
if __name__=='__main__':main()
