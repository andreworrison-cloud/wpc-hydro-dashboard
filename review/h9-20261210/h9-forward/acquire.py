"""Bounded historical evidence retrieval. Native MRMS crop retains parent source hashes."""
from pathlib import Path
from datetime import timedelta,datetime,timezone
from urllib.request import urlopen,Request
from urllib.parse import urlencode
from email.utils import parsedate_to_datetime
from concurrent.futures import ThreadPoolExecutor
import sys,hashlib,json,math,base64
import numpy as np
from osgeo import gdal,ogr
P=Path(__file__).resolve().parent;ROOT=P.parent;R=P/'raw'
sys.path.insert(0,str(ROOT/'geographic-prototype'));from build import utc,iso
sys.path.insert(0,str(ROOT/'national'));from evaluate import projected
gdal.UseExceptions();gdal.SetCacheMax(32<<20)
cases=json.loads((P/'cases.json').read_text()); D={'regions':json.loads((P/'regions.json').read_text())}
H=timedelta(hours=1);Q=H/4
def get(url,limit=35<<20):
 with urlopen(Request(url,headers={'User-Agent':'H9-hydrology-research/1.0'}),timeout=60)as r:
  b=r.read(limit);assert 0<len(b)<limit and len(b)==int(r.headers.get('Content-Length',len(b)))
  return b,dict(url=url,accessed=iso(datetime.now(timezone.utc)),modified=r.headers.get('Last-Modified'),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(p,b,m):
 p.write_bytes(b);p.with_suffix(p.suffix+'.source').write_text(json.dumps(m,indent=2)+'\n')
def mrms(c,index,product,t):
 p=R/(c['id']+'-'+index+'.npz');url=f'https://noaa-mrms-pds.s3.amazonaws.com/CONUS/{product}_00.00/{t:%Y%m%d}/MRMS_{product}_00.00_{t:%Y%m%d-%H%M00}.grib2.gz'
 if p.exists():return
 b,m=get(url);assert b[:2]==b'\x1f\x8b'
 temp='/vsimem/'+c['id']+'-'+index+'.gz';gdal.FileFromMemBuffer(temp,b)
 try:
  d=gdal.Open('/vsigzip/'+temp);a=d.GetRasterBand(1);md=a.GetMetadata();assert (d.RasterXSize,d.RasterYSize)==(7000,3500)
  assert np.allclose(d.GetGeoTransform(),[-130,.01,0,55,0,-.01],atol=1e-6,rtol=0);assert md['GRIB_ELEMENT']==product and md['GRIB_UNIT']=='[mm]'
  assert int(md['GRIB_VALID_TIME'])==int(md['GRIB_REF_TIME'])==int(t.timestamp())
  W,S,E,N=D['regions'][c['city']]['box'];i=math.floor((W+130)*100)-3;j=math.floor((55-N)*100)-3
  w=math.ceil((E+130)*100)+3-i;h=math.ceil((55-S)*100)+3-j
  z=a.ReadAsArray(i,j,w,h).astype(np.float32);z[(z<0)|~np.isfinite(z)|(z==a.GetNoDataValue())]=np.nan
  m.update(valid=iso(t),product=product,window=[i,j,w,h])
  np.savez_compressed(p,mm=z,transform=[-130+.01*i,.01,0,55-.01*j,0,-.01],meta=json.dumps(m))
 finally:
  a=d=None;gdal.Unlink(temp)
def obs(c,kind):
 t=utc(c['start']);home=ROOT/('upstream' if c['city'] in ('avl','tpa')else 'transfer')
 p=R/(c['id']+'-'+kind+'.json')
 if p.exists():return
 if kind=='flow':
  city=D['regions'][c['city']]
  q=dict(f='json',bbox=','.join(map(str,city['query'])),parameter_code='00060',datetime=iso(t-H)+ '/'+iso(t+7*H),limit=10000)
  url='https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/items?'+urlencode(q)
 else:
  url='https://mesonet.agron.iastate.edu/geojson/lsr.php?'+urlencode(dict(sts=(t-3*H).strftime('%Y%m%d%H%M'),ets=(t+9*H).strftime('%Y%m%d%H%M'),wfos=c['wfo']))
 b,m=get(url);j=json.loads(b);assert j['type']=='FeatureCollection'
 assert not any(x.get('rel')=='next'for x in j.get('links',[]))
 save(p,b,m)
def soil(c):
 p=R/(c['id']+'-soil.json');out=R/(c['id']+'-top.tif')
 if p.exists() and out.exists():return
 t=utc(c['start'])-2*H;obj=f'nwm.{t:%Y%m%d}%2Fanalysis_assim%2Fnwm.t{t:%H}z.analysis_assim.land.tm00.conus.nc'
 q=f'https://storage.googleapis.com/storage/v1/b/national-water-model/o/{obj}'
 b,_=get(q);m=json.loads(b);assert utc(m['timeCreated'])<=t+2*H
 url=f'https://storage.googleapis.com/download/storage/v1/b/national-water-model/o/{obj}?generation={m["generation"]}&alt=media'
 b,src=get(url,180<<20);assert len(b)==int(m['size']) and base64.b64encode(hashlib.md5(b).digest()).decode()==m['md5Hash']
 tmp=Path('/tmp')/(c['id']+'-h9.nc');tmp.write_bytes(b);del b
 try:
  d=gdal.Open(f'NETCDF:"{tmp}":SOILSAT_TOP');r=d.GetRasterBand(1)
  assert d.GetMetadata()['NC_GLOBAL#model_output_valid_time']==t.strftime('%Y-%m-%d_%H:00:00') and int(r.GetMetadata()['NETCDF_DIM_time'])*60==t.timestamp()
  assert r.GetUnitType()=='1' and abs(r.GetScale()-.001)<1e-9 and r.GetOffset()==0
  w,s,e,n=D['regions'][c['city']]['box'];g=projected(dict(type='Polygon',coordinates=[[[w,s],[w,n],[e,n],[e,s],[w,s]]]),d.GetSpatialRef())
  W,E,S,N=g.GetEnvelope();x,dx,_,y,_,dy=d.GetGeoTransform();i=math.floor((W-x)/dx)-2;j=math.floor((N-y)/dy)-2
  width=math.ceil((E-x)/dx)-i+2;height=math.ceil((S-y)/dy)-j+2
  z=gdal.GetDriverByName('GTiff').Create(str(out),width,height,1,gdal.GDT_Int32)
  z.SetProjection(d.GetProjection());z.SetGeoTransform([x+dx*i,dx,0,y+dy*j,0,dy]);z.SetMetadata(dict(parent_sha256=src['sha256'],valid=iso(t),field='SOILSAT_TOP',window=f'{i},{j},{width},{height}'))
  z.GetRasterBand(1).WriteArray(r.ReadAsArray(i,j,width,height));z=None
  p.write_text(json.dumps(dict(**src,valid=iso(t),generation=m['generation'],timeCreated=m['timeCreated'],md5Hash=m['md5Hash']),indent=2)+'\n')
 finally:tmp.unlink(missing_ok=True)
def run(a):
 kind,c,*arg=a
 try:
  if kind=='mrms':mrms(c,*arg)
  elif kind=='soil':soil(c)
  else:obs(c,kind)
  return None
 except Exception as e:
  return dict(case=c['id'],kind=kind,args=[str(x)for x in arg],error=repr(e))
def main():
 import argparse
 a=argparse.ArgumentParser();a.add_argument('kind',choices=['radar','soil','obs']);a.add_argument('--city');args=a.parse_args()
 jobs=[]
 for c in cases:
  if args.city and c['city']!=args.city:continue
  t=utc(c['start'])
  if args.kind=='radar':
   # 3h warm-up, 6h evaluation; includes quarter ending at the evaluation endpoint.
   jobs += [('mrms',c,f'q{j:+03d}','RadarOnly_QPE_15M',t+j*Q)for j in range(-11,25)]
   jobs += [('mrms',c,'prior','MultiSensor_QPE_06H_Pass2',t),('mrms',c,'pass2','MultiSensor_QPE_06H_Pass2',t+6*H)]
  elif args.kind=='soil':jobs.append(('soil',c))
  else:jobs.extend([(k,c)for k in ('flow','lsr')])
 errors=[]
 with ThreadPoolExecutor(2 if args.kind in ('soil','radar')else 6)as pool:
  for i,r in enumerate(pool.map(run,jobs)):
   if r:errors.append(r);print(r,flush=True)
   if (i+1)%12==0 or i+1==len(jobs):print(args.kind,i+1,'/',len(jobs),'gaps',len(errors),flush=True)
 (P/(args.kind+('-'+args.city if args.city else '')+'-gaps.json')).write_text(json.dumps(errors,indent=2)+'\n')
if __name__=='__main__':main()
