"""Independently rank all nonoverlapping airport-screened opportunities on actual basin rainfall.
No stream responses are read. New windows exclude the original eight, which retain their role.
"""
import csv,json,math
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from osgeo import gdal
import numpy as np
from sources import ROOT,R,UTC,H,sha
from drainages import stations,geom
from metrics import weights,table
def main():
 rows=[];missing=[];cache={}
 for e in json.load(open(ROOT/'upstream-candidate-windows.json')):
  p=R/(e['id']+'-screen.gz')
  crop=R/(e['id']+'-screen.npz')
  if not p.exists() and not crop.exists():missing.append(e['id']);continue
  meta=json.load(open(str(p)+'.source'));assert meta['url']==e['url']
  w,s,ee,n=json.load(open(ROOT/'boxes.json'))[e['city']]
  x=int(np.floor((w+130)*100))-3;y=int(np.floor((55-n)*100))-3
  width=int(np.ceil((ee+130)*100))-x+3;height=int(np.ceil((55-s)*100))-y+3
  gt=[-130+.01*x,.01,0,55-.01*y,0,-.01]
  if p.exists():
   assert meta['sha256']==sha(p.read_bytes())
   ds=gdal.Open('/vsigzip/'+str(p));b=ds.GetRasterBand(1);m=b.GetMetadata()
   t=datetime.strptime(e['end'],'%Y%m%d%H').replace(tzinfo=UTC).timestamp()
   assert m['GRIB_ELEMENT']=='MultiSensor_QPE_06H_Pass2' and m['GRIB_UNIT']=='[mm]' and int(m['GRIB_VALID_TIME'])==int(m['GRIB_REF_TIME'])==t
   assert np.allclose(ds.GetGeoTransform(),[-130,.01,0,55,0,-.01],atol=1e-6,rtol=0)
   a=b.ReadAsArray(x,y,width,height).astype(float);a[(a<0)|~np.isfinite(a)|(a==b.GetNoDataValue())]=np.nan
  else:
   with np.load(crop) as z:
    a=z['mm'];assert json.loads(z['meta'].item())==meta and a.shape==(height,width) and np.allclose(z['transform'],gt)
  for st in stations():
   if st['city']!=e['city']:continue
   if st['site'] not in cache:cache[st['site']]=weights(geom(st),[-130+.01*x,.01,0,55-.01*y,0,-.01],a.shape)
   wg=cache[st['site']];mask=(wg>0)&np.isfinite(a);cov=wg[mask].sum()
   val=float(np.average(a[mask],weights=wg[mask])/25.4) if cov>=.9 else None
   rows.append(dict(shift=e['id'],city=e['city'],site=st['site'],pass2_in=round(val,5)if val is not None else None,coverage=round(float(cov),5)))
  print(e['id'],flush=True)
  if p.exists():np.savez_compressed(crop,mm=a,transform=gt,meta=json.dumps(meta))
 table('upstream-opportunities',rows)
 by=defaultdict(list);summ=[]
 for r in rows:by[r['shift']].append(r)
 for k,l in by.items():
  values=[r['pass2_in']for r in l if r['pass2_in']is not None]
  summ.append(dict(shift=k,city=l[0]['city'],n=len(l),covered=len(values),median_in=round(float(np.median(values)),5)if values else None,max_in=round(max(values),5)if values else None,wet_count=sum(v>=.2 for v in values)))
 table('upstream-summary',summ)
 print('missing',missing)
 for city in ('avl','tpa'):
  a=sorted([r for r in summ if r['city']==city and r['n']==r['covered']],key=lambda x:(-x['median_in'],x['shift']))
  print(city,a[:5],flush=True)
if __name__=='__main__':main()
