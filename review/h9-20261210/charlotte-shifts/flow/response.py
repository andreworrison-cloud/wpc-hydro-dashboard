"""Rebuild frozen USGS hydrograph metrics. Python 3 stdlib. See README.md. No network unless --acquire."""
from __future__ import annotations
import argparse,csv,datetime as dt,gzip,hashlib,io,json,math,statistics,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib import parse,request,error
OUT=Path(__file__).resolve().parent; BASE='https://api.waterdata.usgs.gov/ogcapi/v0/collections/continuous/items';H=dt.timedelta(hours=1);M=dt.timedelta(minutes=1)
def stamp(s):return dt.datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(dt.timezone.utc)
def z(x):return x.strftime('%Y-%m-%dT%H:%M:%SZ')
def sha(buf):return hashlib.sha256(buf).hexdigest()
def load_csv(p):
 with p.open() as f:return list(csv.DictReader(f))
def csv_write(p,rows):
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def fetch(shift,station,cache):
 site=station['site'];s=stamp(shift['start_utc']);e=stamp(shift['end_utc']); url=BASE+'?'+parse.urlencode(dict(f='json',monitoring_location_id='USGS-'+site,parameter_code='00060',datetime=z(s-24*H)+'/'+z(e+6*H),limit=5000));key=shift['shift_id']+'_'+site;f=cache/(key+'.json.gz');raw=None
 if f.exists():raw=gzip.decompress(f.read_bytes())
 if raw is None:
  for i in range(5):
   try:
    req=request.Request(url,headers={'User-Agent':'WPC-H9-Charlotte-archived-flow-research','Accept-Encoding':'gzip'});
    with request.urlopen(req,timeout=50) as r:
     raw=r.read();raw=gzip.decompress(raw) if r.headers.get('Content-Encoding')=='gzip' else raw
    d=json.loads(raw);assert d['type']=='FeatureCollection';f.write_bytes(gzip.compress(raw,mtime=0));break
   except (error.HTTPError,error.URLError,OSError,TimeoutError) as exc:
    if getattr(exc,'code',None)==429:raise
    if i==4:raise
    time.sleep(min(12,1.7**(i+1)))
 d=json.loads(raw);assert d['numberReturned']==len(d['features']) and not any(l.get('rel')=='next' for l in d['links']);rows=[];skipped=0
 for feature in d['features']:
  v=feature['properties'];assert v['monitoring_location_id']=='USGS-'+site and v['parameter_code']=='00060' and v['unit_of_measure']=='ft^3/s'
  if v['time_series_id']!=station['q_series_id']:skipped+=1;continue
  assert s-24*H<=stamp(v['time'])<=e+6*H
  if v['value'] is None:continue
  q=float(v['value']);assert math.isfinite(q);qual=v.get('qualifier') or '';qual=';'.join(qual) if isinstance(qual,list) else str(qual)
  rows.append(dict(shift_id=shift['shift_id'],site=site,valid_utc=z(stamp(v['time'])),q_cfs=q,status=v['approval_status'],qualifier=qual,revised_utc=v['last_modified']))
 rows.sort(key=lambda r:r['valid_utc']);assert len(rows)==len({r['valid_utc'] for r in rows});return rows,dict(shift_id=shift['shift_id'],site=site,url=url,sha256=sha(raw),response_rows=d['numberReturned'],primary_numeric_rows=len(rows),other_series_rows=skipped)
def quality(vals,a,b):
 if not vals:return False,None
 ts=sorted(vals);assert ts[0]>=a and ts[-1]<=b;gap=max((y-x)/M for x,y in zip([a]+ts,ts+[b]));n=int((b-a)/(30*M));bins={int((t-a)/(30*M)) for t in ts if t<b};return bool(gap<=30 and (ts[0]-a)/M<=15 and (b-ts[-1])/M<=15 and len(bins)==n),gap
def result(shift,st,rs):
 s=stamp(shift['start_utc']);e=stamp(shift['end_utc']);en=e+6*H;area=float(st['area_mi2']);assert e-s==6*H;obs={stamp(r['valid_utc']):float(r['q_cfs']) for r in rs if r['status']=='Approved'};qual={stamp(r['valid_utc']):r['qualifier'] for r in rs};win={t:v for t,v in obs.items() if s<=t<=en};pre={t:v for t,v in obs.items() if s-3*H<=t<s};ref={t:v for t,v in obs.items() if s-24*H<=t<s-12*H};preok,pg=quality(pre,s-3*H,s);ok,g=quality(win,s,en);refok,_=quality(ref,s-24*H,s-12*H);delta={t:v-win[t-H] for t,v in win.items() if t-H in win};j=dict(shift_id=shift['shift_id'],site=st['site'],name=st['name'],area_mi2=area,eligible=int(preok and ok and len(delta)>0),exclusion='; '.join(k for k,v in [('baseline coverage',preok),('response coverage',ok),('exact one-hour change',bool(delta))] if not v),count_baseline=len(pre),count_response=len(win),max_gap_baseline_min=pg,max_gap_response_min=g,count_nonapproved_response=sum(s<=stamp(r['valid_utc'])<=en and r['status']!='Approved' for r in rs),estimated_count_response=sum('ESTIMAT' in qual[t].upper() for t in win),estimated_pct_response=round(100*sum('ESTIMAT' in qual[t].upper() for t in win)/len(win),2) if win else '',peak_qualifier='',baseline_q_cfs='',prior_day_reference_cfs='',baseline_minus_reference_cfs_mi2='',baseline_over_reference='',pre_shift_change_cfs_mi2='',start_q_cfs='',peak_q_cfs='',peak_increment_cfs_mi2='',peak_time_utc='',peak_to_shift_end_h='',peak_before_shift_end='',max_1h_increment_cfs_mi2='',max_1h_ending_utc='',peak_at_start='',last_30min_peak='',last_hour_change_cfs_mi2='',last_hour_rising='')
 if not j['eligible']:return j
 med=statistics.median(pre.values());peak=max(win.values());when=min(t for t,v in win.items() if v==peak);last=max(win);first=min(win);mb=max(delta.values());refmed=statistics.median(ref.values()) if refok else None
 j.update(baseline_q_cfs=round(med,4),prior_day_reference_cfs=round(refmed,4) if refok else '',baseline_minus_reference_cfs_mi2=round((med-refmed)/area,4) if refok else '',baseline_over_reference=round(med/refmed,3) if refmed and refmed>0 else '',pre_shift_change_cfs_mi2=round((pre[max(pre)]-pre[min(pre)])/area,3),start_q_cfs=win[first],peak_q_cfs=peak,peak_increment_cfs_mi2=round((peak-med)/area,3),peak_time_utc=z(when),peak_to_shift_end_h=round((when-e)/H,3),peak_before_shift_end=int(when<=e),max_1h_increment_cfs_mi2=round(mb/area,3),max_1h_ending_utc=z(min(t for t,v in delta.items() if v==mb)),peak_at_start=int(win[first]==peak),last_30min_peak=int(any(v==peak and t>=en-30*M for t,v in win.items())),peak_qualifier=qual[when],last_hour_change_cfs_mi2=round(delta[last]/area,3) if last in delta else '',last_hour_rising=int(delta[last]>0) if last in delta else '')
 return j

def main():
 a=argparse.ArgumentParser(__doc__);a.add_argument('--cache',type=Path,default=OUT.parent.parent/'cache/flow');a.add_argument('--acquire',action='store_true');opt=a.parse_args();shifts=load_csv(OUT.parent/'cohort/shifts.csv');station_path=OUT.parent/'basins/stations.csv';sites=load_csv(station_path);assert 0<len(shifts)<=6 and 2<=len(sites)<=10 and len({s['shift_id'] for s in shifts})==len(shifts);jobs=[(sh,st) for sh in shifts for st in sites];sp=OUT/'samples.csv.gz';sn=OUT/'sources.json'
 if opt.acquire:
  frozen=OUT.parent/'cohort/freeze.json'; assert frozen.exists() and sha((OUT.parent/'cohort/shifts.csv').read_bytes()) in frozen.read_text(), 'Expect a frozen shift manifest/hash before reading discharge'
  opt.cache.mkdir(exist_ok=True,parents=True);q=[];logs=[]
  with ThreadPoolExecutor(6) as pool:
   for rows,l in pool.map(lambda j:fetch(*j,opt.cache),jobs):q+=rows;logs.append(l)
  mem=io.StringIO(newline='');w=csv.DictWriter(mem,fieldnames=list(q[0]));w.writeheader();w.writerows(q);sp.write_bytes(gzip.compress(mem.getvalue().encode(),mtime=0));sn.write_text(json.dumps(dict(shifts_sha256=sha((OUT.parent/'cohort/shifts.csv').read_bytes()),stations_sha256=sha(station_path.read_bytes()),samples_sha256=sha(sp.read_bytes()),sources=logs),indent=1)+'\n')
 src=json.loads(sn.read_text());assert src['samples_sha256']==sha(sp.read_bytes()) and src['shifts_sha256']==sha((OUT.parent/'cohort/shifts.csv').read_bytes()) and src['stations_sha256']==sha(station_path.read_bytes())
 with gzip.open(sp,'rt',newline='') as f:obs=list(csv.DictReader(f))
 by={}
 for r in obs:by.setdefault((r['shift_id'],r['site']),[]).append(r)
 res=[result(sh,st,by.get((sh['shift_id'],st['site']),[])) for sh,st in jobs];csv_write(OUT/'response.csv',res);print(f'{len(obs)} records / {len(res)} site-shifts / {sum(x["eligible"] for x in res)} usable')
if __name__=='__main__':main()
