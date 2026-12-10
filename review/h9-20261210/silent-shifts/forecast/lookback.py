"""Check HTTP Last-Modified on the four synoptic 5-km FFG snapshots strictly before each start."""
import urllib.request as u,datetime as dt,concurrent.futures as c,csv,email.utils as eu,json,time
from pathlib import Path
P=Path(__file__).resolve().parent;r=list(csv.DictReader((P.parent/'cohort/shifts.csv').open()));jobs=[]
for s in r:
 st=dt.datetime.fromisoformat(s['start_utc'].replace('Z','+00:00'))
 for n in range(6,25,6):
  t=st-dt.timedelta(hours=n);url=t.strftime('https://mesonet.agron.iastate.edu/archive/data/%Y/%m/%d/model/ffg/5kmffg_%Y%m%d%H.grib2');jobs.append((s['shift_id'],st,t,url))
def get(x):
 k,st,t,url=x
 for n in range(3):
  try:
   with u.urlopen(u.Request(url,method='HEAD'),timeout=25) as r:
    stamp=eu.parsedate_to_datetime(r.headers['Last-Modified']);return dict(sid=k,lag_h=(st-t).total_seconds()/3600,url=url,nom=t.isoformat(),lm=stamp.isoformat(),available=stamp<=st)
  except Exception:
   if n==2:raise
   time.sleep(2**n)
if __name__=='__main__':
 with c.ThreadPoolExecutor(4) as pool:res=list(pool.map(get,jobs))
 (P/'ffg-lookback.json').write_text(json.dumps(res,indent=1)+'\n')
