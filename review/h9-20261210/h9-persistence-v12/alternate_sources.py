from pathlib import Path
import json,datetime,concurrent.futures
from urllib.parse import urlencode
P=Path(__file__).resolve().parent;R=P/'raw/source-audit';s={'__file__':str(P.parent/'synergy/acquire.py'),'__name__':'imported'};exec((P.parent/'synergy/acquire.py').read_text().split("if __name__=='__main__':")[0],s);whole=s['whole'];dt=s['dt']
C=json.load(open(P/'frozen.json'))['cases'];jobs=[]
for c in C:
 t=dt(c['decision']);cy=t-datetime.timedelta(hours=6);u=f'https://iem.weather.im/archive/data/{cy:%Y/%m/%d}/model/ffg/5kmffg_{cy:%Y%m%d%H}.grib2';jobs.append((c['id']+'-mirror-ffg.grib2',u))
for i in [0,4]:jobs.append((f'ffg-layer-{i}.json',f'https://mapservices.weather.noaa.gov/raster/rest/services/precip/rfc_gridded_ffg/MapServer/{i}?f=pjson'))
# Public original-feed listings; no credentialed or third-party writes.
with concurrent.futures.ThreadPoolExecutor(6)as e:
 for k,u in jobs:pass
 fs={e.submit(whole,R/k,u,16<<20):k for k,u in jobs}
 for f in concurrent.futures.as_completed(fs):
  try:b,m=f.result();print(fs[f],m['modified'],len(b),flush=True)
  except Exception as ex:print(fs[f],repr(ex),flush=True)
