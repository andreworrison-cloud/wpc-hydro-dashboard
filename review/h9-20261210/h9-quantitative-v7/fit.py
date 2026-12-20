"""Frozen leave-one-region-out ridge benchmark, no random-row split or hyperparameter search."""
import csv,json,math
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
P=Path(__file__).resolve().parent;O=P/'out';data=list(csv.DictReader(open(O/'opportunities.csv')))
def write(name,rows):
 with open(O/name,'w')as f:
  w=csv.DictWriter(f,list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n');w.writeheader();w.writerows(rows)
def weights(rows):
 c=Counter(x['case']for x in rows); groups=defaultdict(set)
 for x in rows:groups[x['region']].add(x['case'])
 w=np.array([1/len(groups[x['region']])/c[x['case']] for x in rows]);return w/w.sum()
def vec(rows,cols):
 return np.array([[math.log1p(float(r[c])) for c in cols]for r in rows]).reshape(len(rows),len(cols))
def target(r):return np.array([float(x['rise'])for x in r])
def fit(train,test,cols):
 y=np.log1p(target(train));w=weights(train);mu=w@y
 if not cols:return np.repeat(mu,len(test))
 X=vec(train,cols);Xt=vec(test,cols);m=w@X;s=np.sqrt(w@((X-m)**2));s[s<1e-9]=1.
 Z=(X-m)/s;B=np.linalg.solve(Z.T@(w[:,None]*Z)+np.eye(len(cols)),Z.T@(w*(y-mu)))
 return np.maximum(0,mu+(Xt-m)/s@B)
rains=['rain15','rain30','rain60','rain180'];persist=['q0','prior_rise'];ground=['area','imperv','slope','soil']
variants={'radar':{'climatology':[],**{c:[c] for c in rains},'all_rain':rains,'persistence':persist,'rain_persist':rains+persist,'rain_persist_area':rains+persist+['area'],'rain_persist_landscape':rains+persist+ground,'rain_landscape':rains+ground},'nominal':{'climatology':[],'qpf':['qpf'],'nominal_ffg_ratio':['ratio'],'nominal_ratio_area':['ratio','area'],'nominal_ratio_landscape':['ratio']+ground,'nominal_qpf_landscape':['qpf']+ground,'persistence':persist,'nominal_ratio_persist':['ratio']+persist,'nominal_ratio_persist_landscape':['ratio']+persist+ground}}
Orows=[]; per=[]; preds=[]; summary=[]
def metric(rows, pred):
 y=target(rows);a=np.array(pred);w=weights(rows);l=np.log1p(y);q=np.expm1(a);return dict(n=len(rows),sites=len({r['site']for r in rows}),cases=len({r['case']for r in rows}),regions=len({r['region']for r in rows}),mean_log_abs=float(w@abs(l-a)),mean_physical_abs=float(w@abs(y-q)),mean_log_bias=float(w@(a-l)),mean_observed=float(w@y),mean_predicted=float(w@q),max_observed=float(y.max()),nonzero=sum(y>0),ge10=sum(y>=10))
for e,vs in variants.items():
 for h in [1,3]:
  d=[r for r in data if r['eligible']=='True'and r['experiment']==e and int(r['horizon'])==h]
  groups=sorted({r['region'] for r in d})
  pred={k:[]for k in vs};o=[]
  for g in groups:
   tr=[r for r in d if r['region']!=g];te=[r for r in d if r['region']==g];o+=te
   assert not set(r['site']for r in tr)&set(r['site']for r in te)
   for k,cols in vs.items():
    p=fit(tr,te,cols);pred[k].extend(p);per.append(dict(experiment=e,horizon=h,region=g,model=k,**metric(te,p)))
   for i,r in enumerate(te):
    rr={k:r[k]for k in ['case','region','site','decision','horizon','rise','experiment','imperv','slope','soil','area','role']}
    rr.update({k:float(np.expm1(pred[k][-len(te)+i])) for k in vs});preds.append(rr)
  for k,p in pred.items():Orows.append(dict(experiment=e,horizon=h,model=k,**metric(o,p)))
  # Profile subsets with fixed v6 screen; no extra fit or inference from tiny subgroups.
  ps={'urban':lambda r:float(r['imperv'])>=20,'wet_rural':lambda r:float(r['imperv'])<=10 and float(r['soil'])>=80,'steep':lambda r:float(r['slope'])>=5,'quiet_calendar_comparison':lambda r:'comparison' in r['role'].lower(),'all_other':lambda r: not(float(r['imperv'])>=20 or float(r['imperv'])<=10 and float(r['soil'])>=80 or float(r['slope'])>=5)}
  for lab,rule in ps.items():
   ix=[i for i,r in enumerate(o)if rule(r)]
   if not ix:continue
   for k,p in pred.items():summary.append(dict(experiment=e,horizon=h,subset=lab,model=k,**metric([o[i]for i in ix],[p[i]for i in ix])))
write('metrics.csv',Orows);write('regional-metrics.csv',per);write('predictions.csv',preds);write('profile-metrics.csv',summary)
for x in Orows:print(x['experiment'], x['horizon'], x['model'],x['n'],round(x['mean_log_abs'],4),round(x['mean_physical_abs'],3), 'ge10',x['ge10'])
