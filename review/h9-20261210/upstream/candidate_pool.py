"""Regenerate the independent airport-screened candidate list without any flow data."""
import csv,json
from collections import defaultdict
from datetime import datetime
from sources import ROOT,R,CITIES,UTC,H,tagtime,save,graball
def main():
 existing={e['id']for e in json.load(open(ROOT/'events.json'))};p='MultiSensor_QPE_06H_Pass2_00.00';jobs=[]
 for k,city,box,station,state,wfo in CITIES:
  q=defaultdict(list)
  for a in csv.DictReader((R/(k+'-rain.csv')).open()):
   v=a['p01i']
   if v in ('M','null',''):continue
   t=datetime.strptime(a['valid'],'%Y-%m-%d %H:%M').replace(tzinfo=UTC)
   if 45<=t.minute<=59:q[t.replace(minute=0)].append(0 if v=='T' else round(float(v)*100))
  rain={t:v[0]for t,v in q.items()if len(v)==1 and 0<=v[0]<3000};pool=[]
  bins=[]
  for t in sorted(rain):
   if t.hour%6 or not all(t+i*H in rain for i in range(6)):continue
   cent=sum(rain[t+i*H]for i in range(6))
   if cent>=25:bins.append((-cent,t))
  for neg,t in sorted(bins):
   if all(abs(t-start)>=72*H for _,start in pool):pool.append((neg,t))
  for ix,(neg,t)in enumerate(pool):
   end=t+6*H;id=k+'-'+t.strftime('%m%d%H')
   if id in existing:continue
   jobs.append(dict(city=k,id=id,start=tagtime(t),end=end.strftime('%Y%m%d%H'),airport_in=-neg/100,rank=ix+1,pool=len(pool),url=f'https://noaa-mrms-pds.s3.amazonaws.com/CONUS/{p}/{end:%Y%m%d}/MRMS_{p}_{end:%Y%m%d-%H0000}.grib2.gz'))
 if (ROOT/'upstream-candidate-windows.json').exists():assert jobs==json.load(open(ROOT/'upstream-candidate-windows.json'))
 save(ROOT/'upstream-candidate-windows.json',jobs)
if __name__=='__main__':main()
