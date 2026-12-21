"""Read pre-selected rain examples; extract the in-basin point gauge(s), native radar cue area, and outlet flow."""
import csv,gzip,sys,json
from datetime import timedelta
from pathlib import Path
from choose_rain import read,date,z,build
import numpy as np
P=Path(__file__).resolve().parent;B=P.parent;sys.path.insert(0,str(B/'rain'))
from replay import Radar
from summarize import polygon_weights

def gz(n):
 with gzip.open(B/n,'rt') as f:return list(csv.DictReader(f))
def dump(n,rows):
 with (P/n).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def point_q(pvals,valid,mins):
 keys=[z(valid-timedelta(minutes=i*5)) for i in range(mins//5)];v=[float(pvals[k]['value']) for k in keys if k in pvals and pvals[k]['value']!='' and pvals[k]['status']=='Approved'];return round(sum(v),3) if len(v)==len(keys) else None

def main():
 sel=build()['chosen'];flow=read('flow/response.csv');rain=read('rain/basin-rain-series.csv');stations=read('cohort/rain-stations.csv');inc=gz('cohort/rain-increments.csv.gz');q=gz('flow/samples.csv.gz');ground=read('ground/context.csv');geo={f['properties']['site']:f for f in json.loads((B/'basins/basins.geojson').read_text())['features']};tab=[];maps=[];ra=[];hyd=[];seen=set()
 for kind,case in sel.items():
  site,sid=case['site'],case['shift_id'];key=(site,sid);desk=date(case['decision_utc']);valid=date(case['valid_ending_utc']);bas=geo[site];native=Radar(sid);wt=polygon_weights(bas['geometry'],40,native.lat);fields,ok,v=native.at(desk);assert v==case['valid_ending_utc'] and wt[ok].sum()/wt.sum()>=.9;fr={k:round(float(wt[ok&f].sum()/wt[ok].sum()*100),3) for k,f in fields.items()};met=[x for x in stations if x['site']==site];rs=[x for x in rain if (x['site'],x['shift_id'])==key];mask=lambda r: (r['site'],r['shift_id'])==key;flowr=next(r for r in flow if mask(r));ls=next(r for r in ground if mask(r));samples=sorted((r for r in q if mask(r) and r['status']=='Approved'),key=lambda r:r['valid_utc']);at=max((r for r in samples if date(r['valid_utc'])<=desk),key=lambda r:r['valid_utc']);pointvals=[];rrs=[]
  for g in met:
   pv={r['time']:r for r in inc if (r['rain_site'],r['shift_id'])==(g['rain_site'],sid)};pointvals.append({'rain_site':g['rain_site'],**{f'approved_point_{span}min_in':point_q(pv,valid,span) for span in (15,60,180)}})
   for t in rs:rrs.append(dict(shift_id=sid,site=site,valid_utc=t['valid_utc'],archive_utc=t['archive_utc'],basin_mean_15min_in=t['basin_mean_15min_in'],basin_mean_1h_in=t['rolling_1h_basin_mean_in'],basin_mean_3h_in=t['rolling_3h_basin_mean_in'],interior_rain_site=g['rain_site'],point_15min_in=point_q(pv,date(t['valid_utc']),15)))
  tail=[r for r in rs if valid-timedelta(hours=3)<date(r['valid_utc'])<=valid];haspast=len(tail)==12;assert haspast
  check={'example':kind,**case,'name':bas['properties']['name'],'max_basin_mean_15min_in_3h':max(float(r['basin_mean_15min_in']) for r in tail),'count_3h_window_quarters_at_or_above_0p25':sum(float(r['basin_mean_15min_in'])>=.25 for r in tail),'basin_area_pct_highlighted':fr,'point_gauges':pointvals,'valid_flow_by_desk_utc':at['valid_utc'],'valid_flow_cfs':float(at['q_cfs']),'baseline_q_cfs':float(flowr['baseline_q_cfs']),'peak_q_cfs':float(flowr['peak_q_cfs']),'peak_time_utc':flowr['peak_time_utc'],'peak_increment_cfs_mi2':float(flowr['peak_increment_cfs_mi2']),'nwm_pct':ls['nwm_sat_pct'],'impervious_pct':ls['imperv_pct']};maps.append(check)
  if key not in seen:
   seen.add(key);ra.extend(rrs);hyd.extend([{k:r[k] for k in ('site','shift_id','valid_utc','q_cfs','status','qualifier')} for r in samples]);
 dump('rain-traces.csv',ra);dump('discharge-traces.csv',hyd);(P/'examples.json').write_text(json.dumps(maps,indent=2)+'\n');print(json.dumps(maps,indent=2))
if __name__=='__main__':main()
