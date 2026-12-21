from pathlib import Path
import json,concurrent.futures,datetime
from urllib.parse import urlencode
P=Path(__file__).resolve().parent;R=P/'raw'/'source-audit';s={'__file__':str(P.parent/'synergy/acquire.py'),'__name__':'imported'};exec((P.parent/'synergy/acquire.py').read_text().split("if __name__=='__main__':")[0],s);whole=s['whole'];dt=s['dt'];MST=datetime.timezone(datetime.timedelta(hours=-7));H=datetime.timedelta(hours=1)
C=[c for c in json.load(open(P/'frozen.json'))['cases'] if c['region']=='tus'];jobs=[]
for c in C:
 t=dt(c['decision'])
 for h in [1,3]:
  url='https://alert.rfcd.pima.gov/datawise/xdw/php/getCurrentDataHistorical.php?historical=true&start='+t.astimezone(MST).strftime('%Y-%m-%d%%20%H:%M')+'&end='+(t+h*H).astimezone(MST).strftime('%Y-%m-%d%%20%H:%M')
  jobs.append((c['id'],h,'https://alertmap.rfcd.pima.gov/gmap/gmap_files/php/histTotalRainfall.php?'+urlencode({'url':url})))
def get(x):
 k,h,u=x;p=R/f'pima-proxy-{k}-{h}h.json'
 try:
  b,m=whole(p,u,8<<20);j=json.loads(b);j=json.loads(j)if isinstance(j,str)else j;print(k,h,type(j).__name__,list(j)[:5]if isinstance(j,dict)else len(j),flush=True)
 except Exception as e:print(k,h,repr(e),flush=True)
with concurrent.futures.ThreadPoolExecutor(4)as e:list(e.map(get,jobs))
