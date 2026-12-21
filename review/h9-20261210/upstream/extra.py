"""Take the highest basin-median event per region among the separately screened opportunities.
Freeze selection before acquiring new stream observations. Keep original eight windows separate.
"""
import csv,json,sys,shutil
from datetime import datetime
from urllib.parse import urlencode
from sources import ROOT,R,UTC,H,CITIES,save,graball,tagtime
def frozen():
 rows=list(csv.DictReader(open(ROOT/'upstream-summary.csv')))
 candidates=json.load(open(ROOT/'upstream-candidate-windows.json'))
 assert len(rows)==len(candidates) and all(r['covered']==r['n']for r in rows)
 events=[]
 for k,*_ in CITIES:
  r=sorted([r for r in rows if r['city']==k],key=lambda r:(-float(r['median_in']),r['shift']))[0]
  e=next(e for e in candidates if e['id']==r['shift'])
  events.append(e)
 f=ROOT/'extra-events.json'
 if f.exists():assert events==json.load(open(f))
 save(f,events)
 return events
def inputs(events):
 for e in events:
  k=e['id'];start=datetime.fromisoformat(e['start']);end=start+6*H
  box=next(c[2]for c in CITIES if c[0]==e['city'])
  yield (k+'-flow.json','https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/items?'+urlencode(dict(f='json',bbox=box,parameter_code='00060',datetime=tagtime(start-3*H)+'/'+tagtime(start+12*H),limit=10000)))
  product='MultiSensor_QPE_06H_Pass2_00.00'
  for suffix,t in [('-prior.gz',start),('-0.gz',end),('-6.gz',end+6*H)]:
   yield (k+suffix,f'https://noaa-mrms-pds.s3.amazonaws.com/CONUS/{product}/{t:%Y%m%d}/MRMS_{product}_{t:%Y%m%d-%H0000}.grib2.gz')
def quarter(events):
 p='RadarOnly_QPE_15M_00.00'
 for e in events:
  start=datetime.fromisoformat(e['start'])
  for j in range(24):
   t=start+(j+1)*H/4
   yield (e['id']+f'-q{j:02d}.gz',f'https://noaa-mrms-pds.s3.amazonaws.com/CONUS/{p}/{t:%Y%m%d}/MRMS_{p}_{t:%Y%m%d-%H%M00}.grib2.gz')
if __name__=='__main__':
 events=frozen();print(events,flush=True)
 if sys.argv[1]=='rain':graball(inputs(events),4)
 elif sys.argv[1]=='quarters':
  import sources
  sources.R=ROOT/'cache';graball(quarter(events),4)
