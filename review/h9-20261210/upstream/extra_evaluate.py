"""Apply the same training set and covariate model to the separately frozen two windows."""
import csv,json,math
from collections import defaultdict
from datetime import datetime,timedelta
from pathlib import Path
import numpy as np
from scipy.stats import spearmanr
from sources import ROOT,R,UTC,H
from drainages import stations,geom
from clip import clip
from metrics import ground,event,weights,average,table
from support import prior_grid
from test_transfer import rd,join,valid,models,compare,rho,t
def main():
 events=json.load(open(ROOT/'extra-events.json'));static={r['site']:ground(r)for r in stations()}
 rows=[];duration=[]
 for e in events:
  clip(e)
  assert (R/(e['id']+'-radar.npz')).exists()
  rows.extend(event(e,static))
  rad=np.load(R/(e['id']+'-radar.npz'));prior=prior_grid(e,e['id']+'-prior.gz');gt=rad['transform']
  for s in stations():
   if s['city']!=e['city']:continue
   wg=weights(geom(s),gt,prior.shape);val,cov=average(prior/25.4,wg)
   ix=wg>0;depth=np.average(rad['mm'][:24,ix],axis=1,weights=wg[ix])/25.4
   duration.append(dict(shift=e['id'],site=s['site'],prior_in=val,prior_cov_pct=cov,max60_in=round(float(np.convolve(depth,np.ones(4),mode='valid').max()),6)))
 table('extra-responses',rows);table('extra-duration',duration)
 d={(r['shift'],r['site']):r for r in duration}
 a=[]
 for r in rows:
  r={**r,**d[r['shift'],r['site']]}
  for k in ('prior_in','max60_in'):r[k+'_ln']=math.log1p(float(r[k]))if r[k] is not None else ''
  # valid() expects strings for edge from the CSV
  r={k:str(v)if v is not None else '' for k,v in r.items()}
  if valid(r):a.append(r)
 train=[r for r in join(ROOT.parent/'transfer')if valid(r)]
 out=[];predictions=[]
 for e in events:
  test=[r for r in a if r['shift']==e['id']]
  pool=[r for r in train if all(abs(t(r)-t(x))>=timedelta(hours=72)for x in test)]
  for k,fields in models.items():
   if not test:continue
   pred,truth=compare(pool,test,fields);z=[]
   for r,p,y in zip(test,pred,truth):
    q=dict(shift=e['id'],site=r['site'],model=k,train=len(pool),pass2_in=r['pass2_in'],pred_log=float(p),obs_log=float(y),error=abs(p-y));predictions.append(q);z.append(q)
   def score(wet):
    zz=[r for r in z if not wet or float(r['pass2_in'])>=.2];p=np.array([r['pred_log']for r in zz]);y=np.array([r['obs_log']for r in zz]);r=rho(zz)
    hit=int(p.argmax()==y.argmax()) if r is not None and (p==p.max()).sum()==(y==y.max()).sum()==1 else None
    return dict(shift=e['id'],wet_only=int(wet),model=k,n=len(zz),mae=round(float(np.mean(abs(p-y))),5)if len(p)else None,rho=r,first_match=hit)
   out.extend([score(False),score(True)])
 table('extra-predictions',predictions);table('extra-scores',out)
 print('extra',len(rows),'primary',len(a),flush=True)
if __name__=='__main__':main()
