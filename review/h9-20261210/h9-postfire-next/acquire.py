from pathlib import Path
import sys,json,hashlib,math
from datetime import datetime,timedelta,timezone
from urllib.request import Request,urlopen
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor,as_completed
from osgeo import gdal
import numpy as np
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'pair'))
from fetch_rrfs import get,base,now
from compare import utc,iso,H
R=P/'raw';cases=json.loads((P/'publish/frozen.json').read_text());gdal.UseExceptions();gdal.SetCacheMax(64<<20)
PHASE=['CRAIN','CSNOW','CICEP','CFRZR']
def fetch_model(c,model,h,first):
 init=utc(c['init']);home=R/c['id']/model;home.mkdir(parents=True,exist_ok=True)
 url=base(init,h) if model=='rrfs' else f'https://noaa-hrrr-bdp-pds.s3.amazonaws.com/hrrr.{init:%Y%m%d}/conus/hrrr.t{init:%H}z.wrfsfcf{h:02}.grib2'
 ip=home/f'f{h:02}.idx';get(ip,url+'.idx');lines=ip.read_text().splitlines();fields=PHASE+(['LAND'] if h==first else ['APCP']);ix={}
 for v in fields:
  step=f'{h-1}-{h} hour acc fcst' if v=='APCP' else f'{h} hour fcst';hits=[i for i,l in enumerate(lines) if f'd={init:%Y%m%d%H}:{v}:surface:{step}:' in l];assert len(hits)==1,(model,h,v,hits);ix[v]=hits[0]
 groups=([[v] for v in fields] if model=='hrrr' else [[fields[-1]],PHASE])
 for group in groups:
  inds=sorted(ix[v] for v in group);assert inds==list(range(min(inds),max(inds)+1));lo=int(lines[min(inds)].split(':')[1]);hi=int(lines[max(inds)+1].split(':')[1])-1
  p=home/f'f{h:02}_{group[0] if len(group)==1 else "phase"}.grib2';j=get(p,url+f'?part={lo}',[lo,hi]);j['index_entries']=[lines[i] for i in inds];p.with_suffix(p.suffix+'.json').write_text(json.dumps(j)+'\n')
def whole(p,url,limit=35<<20):
 j={'url':url,'requested_utc':now()};p.parent.mkdir(parents=True,exist_ok=True)
 try:
  with urlopen(Request(url,headers={'User-Agent':'WPC-H9-research/1.0'}),timeout=45) as r:
   b=r.read(limit);assert 0<len(b)<limit and len(b)==int(r.headers.get('Content-Length',len(b)));j.update(status=r.status,modified=r.headers.get('Last-Modified'),retrieved_utc=now(),sha256=hashlib.sha256(b).hexdigest(),bytes=len(b));p.write_bytes(b);return b,j
 except Exception as e:j.update(error=str(e),failed_utc=now());raise
 finally:p.with_suffix(p.suffix+'.json').write_text(json.dumps(j)+'\n')
def mrms(c,i,product,t):
 home=R/c['id'];p=home/(i+'.gz');url=f'https://noaa-mrms-pds.s3.amazonaws.com/CONUS/{product}_00.00/{t:%Y%m%d}/MRMS_{product}_00.00_{t:%Y%m%d-%H%M00}.grib2.gz';b,m=whole(p,url);assert b[:2]==b'\x1f\x8b'
 d=gdal.Open('/vsigzip/'+str(p));a=d.GetRasterBand(1);md=a.GetMetadata();assert (d.RasterXSize,d.RasterYSize)==(7000,3500) and np.allclose(d.GetGeoTransform(),[-130,.01,0,55,0,-.01]);assert md['GRIB_ELEMENT']==product and md['GRIB_UNIT']=='[mm]' and int(md['GRIB_VALID_TIME'])==int(md['GRIB_REF_TIME'])==int(t.timestamp())
 W,S,E,N=c['box'];x=math.floor((W+130)*100+1e-7);y=math.floor((55-N)*100+1e-7);w=math.ceil((E+130)*100-1e-7)-x;h=math.ceil((55-S)*100-1e-7)-y
 z=a.ReadAsArray(x,y,w,h).astype(np.float32);z[(z<0)|~np.isfinite(z)|(z==a.GetNoDataValue())]=np.nan;m.update(valid=iso(t),product=product,window=[x,y,w,h]);np.savez_compressed(home/(i+'.npz'),mm=z,transform=[-130+.01*x,.01,0,55-.01*y,0,-.01],meta=json.dumps(m));a=d=None
 # retain full raw gzip in private evidence

def ffg(c):
 t=utc(c['ffg']);u=f'https://mesonet.agron.iastate.edu/archive/data/{t:%Y/%m/%d}/model/ffg/5kmffg_{t:%Y%m%d%H}.grib2';whole(R/c['id']/'ffg.grib2',u)
def lsr(c):
 t=utc(c['start']);u='https://mesonet.agron.iastate.edu/geojson/lsr.php?'+urlencode(dict(sts=(t-3*H).strftime('%Y%m%d%H%M'),ets=(t+12*H).strftime('%Y%m%d%H%M'),wfos=c['wfo']));whole(R/c['id']/'reports.json',u)
if __name__=='__main__':
 jobs=[]
 with ThreadPoolExecutor(8) as e:
  for c in cases:
   first=int((utc(c['start'])-utc(c['init']))/H)
   for m in ['hrrr','rrfs']:
    for h in range(first,first+7):jobs.append((c['id'],f'{m}-{h}',e.submit(fetch_model,c,m,h,first)))
   for j in range(1,25):jobs.append((c['id'],f'q{j:02}',e.submit(mrms,c,f'q{j:02}','RadarOnly_QPE_15M',utc(c['start'])+j*H/4)))
   jobs.extend([(c['id'],'pass2',e.submit(mrms,c,'pass2','MultiSensor_QPE_06H_Pass2',utc(c['end']))),(c['id'],'ffg',e.submit(ffg,c)),(c['id'],'reports',e.submit(lsr,c))])
  rows=[]
  for k,tag,f in jobs:
   try:f.result();r=dict(case=k,source=tag,status='complete')
   except Exception as ex:r=dict(case=k,source=tag,status='gap',error=repr(ex))
   print(r,flush=True);rows.append(r);(P/'publish/acquisition.json').write_text(json.dumps(rows,indent=2)+'\n')
