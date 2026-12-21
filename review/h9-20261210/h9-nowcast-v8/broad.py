"""Retrospective fusion on the same fixed nominal forecast basin support. No late FFG feature in causal proxy."""
from pathlib import Path
import json,csv,math,sys
from collections import Counter,defaultdict
from datetime import datetime,timedelta
import numpy as np
P=Path(__file__).resolve().parent;B=P.parent;O=P/'out';F=json.load(open(P/'frozen.json'))
# load preserved pure functions and inputs, not the old script's execution loop
ns={'__file__':str(B/'cal/build.py')};s=(B/'cal/build.py').read_text();exec(s[:s.index('out=[]; clockrows=[]')],ns)
dt,iso,prepared,usgs,outcome=map(ns.get,['dt','iso','prepared','usgs','outcome']);H=timedelta(hours=1);M=timedelta(minutes=15)
def write(name,r):
 if not r:return
 with open(O/name,'w')as f:
  w=csv.DictWriter(f,list(dict.fromkeys(k for x in r for k in x)),lineterminator='\n');w.writeheader();w.writerows(r)
r=[]
for c in F['broad']:
 S=dt(c['start']);q,get,g,fore=prepared(c);flows,meta=usgs(c)
 for sid in c['sites']:
  a=g(sid)
  for j in F['broad_anchors']:
   t=S+j*H;latest=max((u for u,v in q.items()if u<=t and dt(v.get('published')) and u<=dt(v['published'])<=t),default=None)
   for h in F['horizons']:
    x=dict(case=c['id'],region=c['region'],site=sid,role=c['role'],decision=iso(t),horizon=h,**a);gap=[]
    if any(a.get(z) is None for z in ['area','soil','imperv','slope','ic','sc','wc']) or min(a[z]for z in ['ic','sc','wc'])<90 or not a['soil_valid'] or not a['soil_created'] or dt(a['soil_valid'])>S or dt(a['soil_created'])>S:gap.append('landscape')
    v=outcome(flows.get(sid,{}),t,h,a['area'])
    if v:x.update(v)
    else:gap.append('approved_response')
    if latest is None or t-latest>2*M:gap.append('radar_clock')
    else:
     x.update(rain_end=iso(latest),rain_age_min=(t-latest).total_seconds()/60)
     for dur,end,lab in [(15,latest,'rain15'),(30,latest,'rain30'),(60,latest,'rain60'),(60,latest-H,'previous60')]:
      qq=[q.get(end-i*M)for i in range(dur//15)];val,cov=get(sid,dur,end)
      if not all(k and dt(k.get('published')) and dt(k['valid'])<=dt(k['published'])<=t for k in qq) or val is None or cov is None or cov<99.99:gap.append(lab)
      else:x.update({lab:val,lab+'_archive':iso(max(dt(k['published'])for k in qq))})
     if 'rain60'in x and 'previous60'in x:x['rain_growth']=max(0,x['rain60']-x['previous60'])
    f=fore(sid,h,j+h)
    if not f or any(f[z] is None for z in ['qpf','ffg','cov','mod','ref','ffgmod']) or f['cov']<90 or f['ffg']<=0 or dt(f['mod'])>t or dt(f['ref'])>t:gap.append('forecast_nominal_support_clock')
    else:x.update(qpf=f['qpf'],ffg=f['ffg'],ratio=f['qpf']/f['ffg'],cov=f['cov'],qpf_archive=iso(dt(f['mod'])),ffg_ref=iso(dt(f['ref'])),ffg_archive=iso(dt(f['ffgmod'])),ffg_receipt=None,actual_receipt=None)
    x.update(eligible=not gap,gaps=';'.join(gap));r.append(x)
write('broad-opportunities.csv',r)
# reuse exact v7 fit and equal region/case weights
fn={'__file__':str(B/'cal/fit.py')};s=(B/'cal/fit.py').read_text();exec(s[:s.index('rains=')],fn);exec(s[s.index('def metric('):s.index('for e,vs')],fn)
fit,metric=fn['fit'],fn['metric'];rain=['rain15','rain30','rain60','previous60','rain_growth'];gauge=['q0','prior_rise'];ground=['area','imperv','slope','soil'];model=['qpf']
V={'qpf':model,'nominal_ratio':['ratio'],'gauge':gauge,'rain':rain,'rain_gauge':rain+gauge,'rain_qpf':rain+model,'rain_qpf_landscape':rain+model+ground,'rain_gauge_qpf':rain+gauge+model,'rain_gauge_qpf_landscape':rain+gauge+model+ground,'rain_gauge_landscape':rain+gauge+ground}
Mets=[];regional=[];pred=[]
for h in F['horizons']:
 d=[x for x in r if x['eligible'] and x['horizon']==h];gs=sorted({x['region']for x in d})
 out=[];pp=defaultdict(list)
 for g in gs:
  tr=[x for x in d if x['region']!=g];te=[x for x in d if x['region']==g];assert not {x['site']for x in tr}&{x['site']for x in te}
  out.extend(te);p={}
  for k,cols in V.items():
   a=fit(tr,te,cols);p[k]=np.expm1(a);pp[k].extend(a);regional.append(dict(horizon=h,region=g,model=k,**metric(te,a)))
  for i,x in enumerate(te):pred.append(dict(**{k:x[k]for k in ['case','region','site','decision','horizon','rise','rain60','previous60','ratio']},**{k:v[i]for k,v in p.items()}))
 for k,v in pp.items():
  m=dict(horizon=h,model=k,**metric(out,v));Mets.append(m);print(h,k,m['n'],round(m['mean_log_abs'],3),round(m['mean_physical_abs'],3))
write('broad-metrics.csv',Mets);write('broad-regional.csv',regional);write('broad-predictions.csv',pred)
