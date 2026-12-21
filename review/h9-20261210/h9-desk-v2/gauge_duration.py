"""Compare same contiguous native radar and independent USGS precipitation intervals.
No threshold fit; provisional stations remain distinct from approved streamflow.
"""
from pathlib import Path
import csv,statistics
from datetime import datetime,timedelta
from collections import defaultdict
P=Path(__file__).parent;src=P.parent/'h9-forward/gauge-comparison.csv'
def read():return list(csv.DictReader(src.open()))
def t(s):return datetime.fromisoformat(s.replace('Z','+00:00'))
by=defaultdict(dict)
for r in read():
 if r['network']!='USGS decumulated' or r['interval_min']!='15' or r['radar_in']=='':continue
 assert r['end']==r['radar_end'] and r['offset_min']=='0'
 key=r['shift'],r['station'],r['approval'];end=t(r['end']);assert end not in by[key];by[key][end]=(float(r['gauge_in']),float(r['radar_in']))
out=[];summary=[]
for (shift,station,status),a in sorted(by.items()):
 for n in (1,2,4,12):
  z=[]
  for end in sorted(a):
   times=[end-timedelta(minutes=15*i)for i in range(n)]
   if not all(x in a for x in times):continue
   g,r=[sum(a[x][i]for x in times)for i in (0,1)];z.append((end,g,r))
   out.append(dict(shift=shift,station=station,status=status,duration_min=n*15,end=end.isoformat(),gauge_in=round(g,5),radar_in=round(r,5),error_in=round(r-g,5)))
  if not z:continue
  gt,gmax,_=max(z,key=lambda q:q[1]);rt,_,rmax=max(z,key=lambda q:q[2])
  summary.append(dict(shift=shift,station=station,status=status,duration_min=n*15,pairs=len(z),gauge_max_in=round(gmax,5),radar_max_in=round(rmax,5),median_signed_error_in=round(statistics.median(r-g for _,g,r in z),5),gauge_max_end=gt.isoformat(),radar_max_end=rt.isoformat()))
for file,v in [('gauge-duration-windows.csv',out),('gauge-duration-summary.csv',summary)]:
 with (P/file).open('w')as f:
  w=csv.DictWriter(f,list(v[0]),lineterminator='\n');w.writeheader();w.writerows(v)
print(*summary,sep='\n')
