"""Check stage motion at the independently selected 2022 matched outlets over all 2025 shifts."""
import argparse,datetime as dt,csv,json,gzip,statistics,hashlib
from pathlib import Path
from urllib import request,parse
from concurrent.futures import ThreadPoolExecutor
import response as g
# These are the 2022 input-matched outlets, not selected on the 2025 discharge signs.
sites=['07019150','07019175'];O=g.OUT
def main():
 p=argparse.ArgumentParser();p.add_argument('--cache',type=Path,required=True);a=p.parse_args();a.cache.mkdir(exist_ok=True,parents=True);shifts=g.load_csv(O.parent/'cohort/shifts.csv');q={(r['shift_id'],r['site']):r for r in g.load_csv(O/'response.csv')};
 def check(j):
  sh,site=j;s=g.stamp(sh['start_utc']);e=g.stamp(sh['end_utc']);end=e+6*g.H
  query=g.BASE+'?'+parse.urlencode(dict(f='json',monitoring_location_id='USGS-'+site,parameter_code='00065',datetime=g.z(s-3*g.H)+'/'+g.z(end),limit=5000));fn=a.cache/(sh['shift_id']+'-'+site+'-stage.json.gz')
  if not fn.exists():
   with request.urlopen(request.Request(query,headers={'User-Agent':'WPC-H9-archived-gauge-stage-check'}),timeout=45) as r:fn.write_bytes(gzip.compress(r.read(),mtime=0))
  raw=gzip.decompress(fn.read_bytes());data=json.loads(raw);assert not any(v['rel']=='next' for v in data['links']);vs={};qual={}
  for f in data['features']:
   d=f['properties'];assert d['monitoring_location_id']=='USGS-'+site and d['unit_of_measure']=='ft' and d['parameter_code']=='00065'
   if d['value'] is None or d['approval_status']!='Approved':continue
   t=g.stamp(d['time']);assert t not in vs;vs[t]=float(d['value']);qual[t]=d['qualifier']
  pre={t:v for t,v in vs.items() if t<s};win={t:v for t,v in vs.items() if t>=s};ok=g.quality(pre,s-3*g.H,s)[0] and g.quality(win,s,end)[0];r=q[sh['shift_id'],site];summary=dict(shift_id=sh['shift_id'],site=site,coverage_ok=int(ok),n_stage=len(vs),stage_rise_ft='',stage_peak_utc='',q_peak_utc=r['peak_time_utc'],minutes_stage_peak_minus_q_peak='',stage_peak_qualifier='')
  if ok:
   peak=max(win.values());t=min(u for u,v in win.items() if v==peak);summary.update(stage_rise_ft=round(peak-statistics.median(pre.values()),3),stage_peak_utc=g.z(t),minutes_stage_peak_minus_q_peak=round((t-g.stamp(r['peak_time_utc']))/g.M,2) if r['eligible']=='1' else '', stage_peak_qualifier=';'.join(qual[t]) if isinstance(qual[t],list) else (qual[t] or ''))
  return summary,dict(source=query,sha256=g.sha(raw))
 with ThreadPoolExecutor(4) as pool:results=list(pool.map(check,[(sh,s) for sh in shifts for s in sites]));g.csv_write(O/'stage_check.csv',[r[0] for r in results]);(O/'stage_sources.json').write_text(json.dumps([r[1] for r in results],indent=1)+'\n')
if __name__=='__main__':main()
