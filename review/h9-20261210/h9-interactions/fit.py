"""Frozen exploratory ridge comparisons; no weights fitted on held-out geography."""
from pathlib import Path
from collections import defaultdict,Counter
from datetime import datetime,timedelta
import csv,json,math,statistics
import numpy as np
from scipy.stats import rankdata
P=Path(__file__).resolve().parent
FIELDS=['raw15','raw30','rain_only','rain_prior','rain_prior_ground','rain_prior_ground_interactions']
TRAINED=FIELDS[2:]
PENALTY=.15
def read(p):
 with p.open() as f:return list(csv.DictReader(f))
def table(fn,rows):
 assert rows
 with (P/fn).open('w') as f:
  w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def v(r,k):return float(r[k])
def utc(s):return datetime.fromisoformat(s.replace('Z','+00:00'))
def features(rows):
 z=np.array([[math.log1p(v(r,'rain15')),math.log1p(v(r,'rain30')),math.log1p(v(r,'rain60')),math.log1p(v(r,'rain180')),math.log1p(v(r,'prior')),v(r,'soil')/100,v(r,'imperv')/100,math.log1p(v(r,'slope'))]for r in rows])
 z=np.column_stack((z,*[z[:,i]*z[:,j]for i in (0,2)for j in (5,6,7)]))
 return z
SLICES=dict(rain_only=4,rain_prior=5,rain_prior_ground=8,rain_prior_ground_interactions=14)
def fit(slots):
 by=Counter(k[0] for k in slots);xs=[];ys=[];ws=[]
 for (shift,minute),r in sorted(slots.items()):
  x=features(r);y=np.log1p([v(q,'observed')for q in r]);w=1/(len(by)*by[shift]*len(r))
  xs.append(x-x.mean(axis=0));ys.append(y-y.mean());ws.append(np.full(len(r),w))
 X=np.vstack(xs);Y=np.concatenate(ys);W=np.concatenate(ws);assert abs(W.sum()-1)<1e-8
 scale=np.sqrt(np.sum(X**2*W[:,None],axis=0));scale=np.where(scale>1e-12,scale,1.)
 X=X/scale
 models={}
 for name,j in SLICES.items():
  x=X[:,:j];b=np.linalg.solve(x.T@(W[:,None]*x)+PENALTY*np.eye(j),x.T@(W*Y));models[name]=b/scale[:j]
 return models
def group(rows,cohort):
 slots=defaultdict(list)
 for r in rows:
  if r['cohort']==cohort:slots[(r['shift'],int(r['minute']))].append(r)
 return {k:q for k,q in slots.items() if len(q)>=3}
def rho(x,y):
 if len(set(x))<=1 or len(set(y))<=1:return None
 a=rankdata(x);b=rankdata(y);return float(np.corrcoef(a,b)[0,1])
def common_test(x,ys):
 return len(set(ys))>1 and max(ys)>0 and all(len(set(v))>1 for v in x.values())
def one_slot(rows,models):
 X=features(rows);X-=X.mean(axis=0)
 out={'raw15':np.array([v(r,'rain15')for r in rows]),'raw30':np.array([v(r,'rain30')for r in rows])}
 for n,b in models.items():out[n]=X[:,:len(b)]@b
 return out
def main():
 rows=read(P/'decision-rows.csv');lg=group(rows,'large');sm=group(rows,'small');sites={r['site'] for r in rows if r['cohort']=='large'};assert not sites&{r['site']for r in rows if r['cohort']=='small'}
 cases={}
 for r in rows:cases[r['shift']]=(r['city'],utc(r['start']))
 # Include cases with no valid rows in region purge: frozen geometry explorer input.
 d=json.loads((P.parent/'geographic-prototype/data.json').read_text());cases={r['id']:(r['city'],utc(r['start'])) for r in d['cases']}
 pred=[];ledger=[];folds=[];detail=[]
 for mode in ('region_holdout','chronological'):
  for city in sorted(set(c for c,t in cases.values())):
   testkeys=[k for k,(c,t) in cases.items() if c==city]
   for target in ([None] if mode=='region_holdout' else testkeys):
    targets=testkeys if target is None else [target];times=[cases[k][1]for k in targets]
    train={k:r for k,r in lg.items() if cases[k[0]][0]!=city and all(abs(cases[k[0]][1]-t)>=timedelta(hours=72)for t in times) and (target is None or cases[k[0]][1]<times[0]-timedelta(hours=72))}
    trcases=sorted(set(k[0]for k in train));foldid=city if target is None else target
    # predeclared minimum for stable fits: >=3 shifts and >=2 other regions.
    okay=len(trcases)>=3 and len({cases[k][0]for k in trcases})>=2
    folds.append(dict(mode=mode,fold=foldid,city=city,train_shifts=len(trcases),train_regions=len({cases[k][0]for k in trcases}),train_slots=len(train),train_basins=sum(len(r)for r in train.values()),test_shifts='|'.join(sorted(targets)),training='|'.join(trcases),status='fit' if okay else 'insufficient history'))
    if not okay:continue
    model=fit(train)
    for cohort,slots in [('large',lg),('small',sm)]:
     for (shift,minute),r in sorted(slots.items()):
      if shift not in targets:continue
      y=[v(q,'observed')for q in r];x=one_slot(r,model)
      status='rankable' if common_test(x,y) else 'nonrankable'
      if len(set(y))<2:status='constant outcome'
      elif not all(len(set(a))>1 for a in x.values()):status='constant candidate'
      y=np.array(y);unique_y=(y==y.max()).sum()==1
      unique_all=unique_y and all((a==a.max()).sum()==1 for a in x.values())
      ledger.append(dict(mode=mode,cohort=cohort,shift=shift,city=city,minute=minute,n=len(r),status=status,unique_all=int(unique_all)))
      if status!='rankable':continue
      for name,a in x.items():
       rr=rho(a.tolist(),y.tolist());assert rr is not None
       top=int(np.argmax(a)==np.argmax(y)) if unique_all else None
       detail.append(dict(mode=mode,cohort=cohort,shift=shift,city=city,minute=minute,model=name,n=len(r),rho=round(rr,6),top=top))
       # Retain site-specific relative score only for first-mode common samples; no operational output.
       if mode=='region_holdout':
        for q,s in zip(r,a):pred.append(dict(cohort=cohort,shift=shift,site=q['site'],minute=minute,model=name,relative_score=round(float(s),7),observed=q['observed']))
 summaries=[]
 for mode in ('region_holdout','chronological'):
  for cohort in ('large','small'):
   for city in ['all']+sorted(set(c for c,t in cases.values())):
    a=[r for r in detail if r['mode']==mode and r['cohort']==cohort and (city=='all' or r['city']==city)]
    if not a:continue
    for name in FIELDS:
     rr=[r for r in a if r['model']==name];z=defaultdict(list)
     for r in rr:z[r['shift']].append(r['rho'])
     vmed={k:statistics.median(v)for k,v in z.items()}
     base={k:statistics.median([q['rho']for q in a if q['model']=='rain_only' and q['shift']==k])for k in z}
     tops=[r['top']for r in rr if r['top'] is not None]
     summaries.append(dict(mode=mode,cohort=cohort,region=city,model=name,shifts=len(z),slots=len(rr),median_shift_rho=round(statistics.median(vmed.values()),4),median_delta_vs_rain=round(statistics.median(vmed[k]-base[k]for k in z),4),shifts_improved=sum(vmed[k]>base[k]+1e-6 for k in z),shifts_worse=sum(vmed[k]<base[k]-1e-6 for k in z),top_common=len(tops),top_match=sum(tops)))
 table('folds.csv',folds);table('model-slots.csv',ledger);table('rank-comparison.csv',detail);table('summary.csv',summaries);table('predictions.csv',pred)
 for s in summaries:
  if s['region']=='all':print(s)
 print('folds',Counter((r['mode'],r['status'])for r in folds))
if __name__=='__main__':main()
