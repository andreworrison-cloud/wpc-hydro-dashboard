"""Independent future-flow diagnostics. Never used to color the map or select cases.
Use common-support available radar and approved historical discharge only for outcome.
No negative flood labels, no threshold tuning, no prospective receipt claims.
"""
from pathlib import Path
from collections import defaultdict
from datetime import timedelta
import csv,json,math,statistics
import numpy as np
from scipy.stats import spearmanr
from build import P,ROOT,utc,write,digest
def pick(b,availability,minute,n):
 j=max((i for i,x in enumerate(availability) if x is not None and x<=minute and 15*(i+1)<=minute),default=-1)
 if j+1<n or minute-15*(j+1)>30:return None
 if any(x is None or x>minute for x in availability[j-n+1:j+1]):return None
 return b['values'][str(n)][j][0]
def observed(series,t,area):
 # Latest approved point at or before cutoff, up to 15 minutes old.
 end=t+timedelta(hours=1); pre=[(x,v) for x,v in series if t-timedelta(minutes=15)<=x<=t]
 post=[(x,v) for x,v in series if t<x<=end]
 if not pre or not post:return None
 if post[-1][0]<end-timedelta(minutes=15) or any((b[0]-a[0]).total_seconds()>1800 for a,b in zip([pre[-1]]+post,post)):return None
 # A nonnegative response metric can represent true no-rise, not no flooding.
 return max(0.,(max(v for x,v in post)-pre[-1][1])/area)
def rank(x,y):
 if len(set(x))<2 or len(set(y))<2:return None,None
 rho=float(spearmanr(x,y).statistic)
 xx=np.array(x);yy=np.array(y)
 top=int(xx.argmax()==yy.argmax()) if (xx==xx.max()).sum()==(yy==yy.max()).sum()==1 else None
 return rho,top
def main():
 d=json.loads((P/'data.json').read_text());out=[];slotledger=[];infiles={}
 fields={'rain15':1,'rain30':2,'rain60':4,'rain180':12}
 for e in d['cases']:
  region=d['regions'][e['city']];start=utc(e['start'])
  base=ROOT/('upstream' if e['city'] in ('avl','tpa') else 'transfer')
  p=base/'raw'/(e['id']+'-flow.json');infiles[str(p.relative_to(ROOT))]=digest(p)
  f=json.loads(p.read_text());assert not any(l.get('rel')=='next' for l in f.get('links',[]))
  selected={s['site']:s for s in json.loads((base/'basins.json').read_text()) if s['decision']=='selected' and s['city']==e['city']}
  flows=defaultdict(list);bad=defaultdict(list)
  for a in f['features']:
   r=a['properties'];sid=r['monitoring_location_id']
   if sid not in selected or r['time_series_id']!=selected[sid]['series']:continue
   assert r['parameter_code']=='00060' and r['unit_of_measure']=='ft^3/s'
   t=utc(r['time']);v=r['value']
   if r['approval_status']!='Approved' or set(r['qualifier'] or [])-{'REVISED'} or v is None or not math.isfinite(float(v)) or float(v)<0:
    bad[sid].append(t);continue
   flows[sid].append((t,float(v)))
  for s in flows:
   flows[s].sort();assert len({t for t,v in flows[s]})==len(flows[s])
  for minute in range(5,301,5):
   t=start+timedelta(minutes=minute);rows=[];reason=defaultdict(int)
   for s in region['sites']:
    sid=s['id'];b=e['basins'][sid]
    rainfall={k:pick(b,e['availability'],minute,n) for k,n in fields.items()}
    # Identical complete geographic support across all candidates, no using the future for inputs.
    if any(v is None for v in rainfall.values()):reason['rain']+=1;continue
    if any(x is None for x in (b['soil'],s['imperv'],s['slope'])):reason['ground']+=1;continue
    if any(t-timedelta(minutes=15)<=x<=t+timedelta(hours=1) for x in bad[sid]):reason['flow']+=1;continue
    y=observed(flows[sid],t,s['area'])
    if y is None:reason['flow']+=1;continue
    rows.append(dict(site=sid,observed=y,**rainfall,soil=b['soil'],imperv=s['imperv'],slope=s['slope']))
   ys=[r['observed'] for r in rows]
   # Require at least 3 comparable basins and a positive, nonconstant response.
   valid=len(rows)>=3 and len(set(ys))>=2 and max(ys)>0
   slotledger.append(dict(shift=e['id'],city=e['city'],minute=minute,eligible=len(rows),total=len(region['sites']),missing_rain=reason['rain'],missing_ground=reason['ground'],missing_flow=reason['flow'],rankable=int(valid)))
   if not valid:continue
   for name in (*fields,'soil','imperv','slope'):
    x=[r[name] for r in rows];rho,top=rank(x,ys)
    out.append(dict(shift=e['id'],city=e['city'],minute=minute,field=name,n=len(rows),rho=rho,top_match=top))
 write(P/'rank-slots.csv',out);write(P/'rank-coverage.csv',slotledger)
 summary=[]
 # Pool only common rankable field slots to compare median within-case behavior.
 common=defaultdict(dict)
 for r in out:common[r['shift'],r['minute']][r['field']]=r
 names=[*fields,'soil','imperv','slope']
 for group in ['all',*d['regions']]:
  slots=[z for z in common.values() if (group=='all' or z[names[0]]['city']==group) and all(z[n]['rho'] is not None for n in names)]
  for name in names:
   rows=[z[name] for z in slots];by=defaultdict(list)
   for r in rows:by[r['shift']].append(r['rho'])
   both=[z for z in slots if all(z[n]['top_match'] is not None for n in names)]
   summary.append(dict(region=group,field=name,slots=len(rows),shifts=len(by),median_case_rho=round(statistics.median(statistics.median(a) for a in by.values()),4) if by else None,top_common_slots=len(both),top_matches=sum(z[name]['top_match'] for z in both)))
 write(P/'rank-summary.csv',summary)
 (P/'flow-input-sha256.txt').write_text(''.join(h+'  '+p+'\n' for p,h in sorted(infiles.items())))
 print('candidate slots',len(slotledger),'rankable',sum(r['rankable'] for r in slotledger))
 for r in summary:
  if r['region']=='all':print(r)
if __name__=='__main__':main()
