"""Apply broad research model to targeted rain inputs; held-out regions; independent dates identified."""
from pathlib import Path
import csv,json,sys,math
from collections import Counter,defaultdict
from datetime import datetime,timedelta
import numpy as np
P=Path(__file__).resolve().parent;B=P.parent;O=P/'out';R=P/'raw'
ns={'__file__':str(B/'cal/build.py')};s=(B/'cal/build.py').read_text();exec(s[:s.index('out=[]; clockrows=[]')],ns)
dt,iso,weights,sha=map(ns.get,['dt','iso','weights','sha'])
fn={'__file__':str(B/'cal/fit.py')};s=(B/'cal/fit.py').read_text();exec(s[:s.index('rains=')],fn);exec(s[s.index('def metric('):s.index('for e,vs')],fn);fit,metric=fn['fit'],fn['metric']
M=timedelta(minutes=15);H=timedelta(hours=1)
def rows(p):return list(csv.DictReader(open(p)))
def write(name,r):
 with open(O/name,'w')as f:
  w=csv.DictWriter(f,list(dict.fromkeys(k for x in r for k in x)),lineterminator='\n');w.writeheader();w.writerows(r)
G={(r,s['id']):s['geometry']for r,d in ns['D']['regions'].items()for s in d['sites']}
G.update({(f['properties']['region'],f['properties']['id']):f['geometry']for f in json.load(open(B/'work/out/new-geometry.json'))['features']});G.update({('kerr',s):g for s,g in ns['Kg'].items()})
base=rows(O/'broad-opportunities.csv');target=rows(O/'targeted-basins.csv');C=json.load(open(P/'frozen.json'))['targeted'];clock={x['case']:x for x in rows(O/'targeted-clocks.csv')};rain=['rain15','rain30','rain60','previous60','rain_growth'];geo=['area','imperv','slope','soil'];gauge=['q0','prior_rise']
out=[];met=[]
for c in C:
 k=c['id'];t=dt(c['decision']);last=dt(clock[k]['radar_last']);q=[]
 if last is None:continue
 for i in range(7,-1,-1):
  v=last-i*M;j=int((v-dt(c['start']))/M);p=R/k/f'q{j:02}.npz';z=np.load(p);m=json.loads(z['meta'].item());assert dt(m['valid'])==v and v<=dt(m['modified'])<=t and sha(B/m['raw_path'])==m['sha256'];q.append(z['mm']/25.4)
 q=np.stack(q)
 for h in [1,3]:
  p=O/(k+f'-{h}h.npz')
  if not p.exists():continue
  z=np.load(p);gt=z['transform'];shape=q.shape[1:]
  # No verifying rain in this mask. Each candidate plus rain history shares strictly >=99.99% support.
  fields={x:z[x]for x in ['stationary','motion','hrrr','blend']};hist={'rain15':q[-1],'rain30':q[-2:].sum(axis=0),'rain60':q[-4:].sum(axis=0),'previous60':q[:4].sum(axis=0)}
  m=np.logical_and.reduce([np.isfinite(x)for x in [*fields.values(),*hist.values()]])
  te=[]
  for x in target:
   if x['case']!=k or int(x['horizon'])!=h:continue
   x=x.copy();w=weights(G[c['region'],x['site']],gt,shape,80);cov=w[m].sum()*100
   x['predictor_cov']=cov
   if cov<99.99 or not all(x.get(v) for v in geo+gauge+['rise','soil_valid','soil_created']) or dt(x['soil_valid'])>dt(c['start']) or dt(x['soil_created'])>dt(c['start']):
    x['transfer_status']='withheld predictor or approved gauge support';out.append(x);continue
   for key,v in {**fields,**hist}.items():x['input_'+key]=float(np.average(v[m],weights=w[m]))
   for v in hist:x[v]=x['input_'+v]
   x['rain_growth']=max(0,x['rain60']-x['previous60']);x['transfer_status']='eligible retrospective';te.append(x)
  tr=[x for x in base if x['eligible']=='True' and int(x['horizon'])==h and x['region']!=c['region']]
  assert not {x['site']for x in tr}&{x['site']for x in te}
  if not te:continue
  variants={'history_gauge':(rain+gauge,None),'history_qpf':(rain+['qpf'], 'hrrr'),'history_qpf_landscape':(rain+geo+['qpf'],'hrrr'),'history_gauge_qpf':(rain+gauge+['qpf'],'hrrr'),**{v+'_plus_hydro':(rain+gauge+geo+['qpf'],v)for v in fields}}
  for name,(cols,field)in variants.items():
   p=fit(tr,[dict(x,qpf=x['input_'+field]) if field else x for x in te],cols)
   for x,y in zip(te,p):x['estimate_'+name]=float(np.expm1(y))
   met.append(dict(case=k,horizon=h,model=name,training_cases=len({x['case']for x in tr}),training_regions=len({x['region']for x in tr}),**metric(te,p)))
  out.extend(te)
write('transfer-opportunities.csv',out);write('transfer-metrics.csv',met)
print('transfer eligible',Counter((x['horizon'],x['transfer_status'])for x in out))
