"""Independent ecCodes nearest-point audit of first report site and Nancy Creek gauge.
Run after replay_forecast.py with eccodes.
"""
from pathlib import Path
import csv,json,math,datetime as dt
import eccodes as ec
import numpy as np
O=Path(__file__).resolve().parent
C=O.parent/'cache/raw'
def lookup(p,point,d=None):
    with p.open('rb') as f:
        while (g:=ec.codes_grib_new_from_file(f)):
            try:
                if d is not None and ec.codes_get(g,'lengthOfTimeRange')!=d: continue
                x=ec.codes_grib_find_nearest(g,*point)[0];return float(x['value']), (float(x['lat']),float(x['lon']))
            finally:ec.codes_release(g)
    raise ValueError(p)
def main():
    table=list(csv.DictReader((O/'forecast_points.csv').open()));stat=[]
    for row in table:
        if row['site'] not in ('2 NE Bolton','02336360') or not int(row['eligible']):continue
        c=int(row['cycle_utc'][11:13]);s=int(row['window_start_utc'][11:13]);e=int(row['window_end_utc'][11:13]);p=(float(row['lat']),float(row['lon']));data=C/f'{c:02d}';q=0
        for h in range(s-c+1,e-c+1):
            val,gridpoint=lookup(data/f'{h:02d}-APCP.grb2',p)
            q+=val/25.4
        f=lookup(data/'ffg.g2',gridpoint,e-s)[0]/25.4
        err=np.array([q-f,q,f])-np.array([float(row[k]) for k in ('surplus_in','qpf_in','ffg_in')])
        assert max(abs(err))<.00002,(row,err)
        stat.append(dict(site=row['site'],cycle_utc=row['cycle_utc'],window=[row['window_start_utc'],row['window_end_utc']],qpf_in=q,ffg_in=f,delta_in=q-f))
    assert len(stat)==20
    (O/'independent_points.json').write_text(json.dumps(dict(method='ecCodes nearest HRRR point at report or gauge coordinate; nearest original FFG point to that HRRR center; independently decoded/summed APCP. Two sites x five windows x two runs.',results=stat),indent=2)+'\n')
if __name__=='__main__':main()
