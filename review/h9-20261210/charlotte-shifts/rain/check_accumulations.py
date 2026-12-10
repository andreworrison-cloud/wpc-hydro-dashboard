"""Cross-product check (not an independent rain observation): native radar-only hour/3h vs sum of 15-minute depths. GDAL+NumPy."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import csv,json,hashlib
import numpy as np
from fetch import pref,ut,inventory,extract
from replay import ROOT, Radar, sec,iso,qualifies_mm

def main(cache):
    shifts=list(csv.DictReader((ROOT.parent/'cohort/shifts.csv').open()));jobs=[]
    for sh in shifts:
        for h in (1,3):
            name=f'RadarOnly_QPE_{h:02d}H';t=sec(sh['start_utc'])+10800;pre=pref(name,t);key=pre+ut(t).strftime('%H%M%S')+'.grib2.gz';jobs.append((sh['shift_id'],h,t,name,pre,key))
    def run(par):
        sid,h,t,name,pre,key=par;j=dict(shift_id=sid,product=name,valid_utc=iso(t),key=key);entry=inventory(pre).get(key)
        if entry is None:return dict(shift_id=sid,valid_utc=iso(t),hour=h,comparison='native source absent')
        j.update(entry);j=extract(j,cache);rr=Radar(sid);k=list(rr.valid).index(t);derived=rr.mm[k-4*h+1:k+1].sum(0);native=np.load(cache/(Path(key).name+'.npy'));good=np.isfinite(derived)&np.isfinite(native);diff=(derived-native)[good];thr=12.7 if h==1 else 25.4
        return dict(shift_id=sid,hour=h,valid_utc=iso(t),source=j,common_pixels=int(good.sum()),mean_abs_diff_mm=round(float(np.mean(np.abs(diff))),6),max_abs_diff_mm=round(float(np.max(np.abs(diff))),6),mean_bias_mm=round(float(np.mean(diff)),6),threshold_disagreement_cells=int(np.count_nonzero((qualifies_mm(derived,thr)!=qualifies_mm(native,thr))&good)),derived_hot_cells=int(np.count_nonzero(qualifies_mm(derived,thr)&good)),native_hot_cells=int(np.count_nonzero(qualifies_mm(native,thr)&good)))
    with ThreadPoolExecutor(5) as ex:out=list(ex.map(run,jobs))
    (ROOT/'accumulation-check.json').write_text(json.dumps(dict(method='Sum of four/twelve consecutive 15min RadarOnly estimates minus the simultaneously ending native radar-only 1h/3h estimate. This checks product construction, not independent precipitation truth; native source archived on its own clock. Threshold differences are diagnostics only.',checks=out),indent=1)+'\n');print([(r['shift_id'],r['hour'],r.get('mean_abs_diff_mm'),r.get('threshold_disagreement_cells')) for r in out])
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--cache',required=True,type=Path);a=p.parse_args();a.cache.mkdir(exist_ok=True,parents=True);main(a.cache)
