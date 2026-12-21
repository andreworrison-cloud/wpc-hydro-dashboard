import json,hashlib,sys,concurrent.futures,datetime,math
from pathlib import Path
from urllib.parse import urlencode
from osgeo import gdal
import numpy as np
P=Path(__file__).resolve().parent;B=P.parent;R=P/'raw'
sys.path.insert(0,str(B/'inputs/v5/phase4'))
import acquire as a
a.R=R
C=json.load(open(P/'frozen.json'))['targeted']
def iso(t):return t.isoformat().replace('+00:00','Z')
def utc(t):return datetime.datetime.fromisoformat(t.replace('Z','+00:00'))
H=datetime.timedelta(hours=1)
jobs=[]
for c in C:
 k=c['id'];s=utc(c['start']);d=utc(c['decision']);home=R/k;home.mkdir(exist_ok=True)
 # Include upstream buffer for advection. Source raw gzip may reside in prior verified archives.
 ex=dict(c,box=[c['box'][0]-.8,c['box'][1]-.8,c['box'][2]+.8,c['box'][3]+.8])
 def radar(c,ex,j):
  k=c['id'];s=utc(c['start']);p=R/k/f'q{j:02}.gz'
  old=B/('work/raw' if c['source']=='v6' else 'inputs/v5/phase6/raw')/k/p.name
  t=s+j*H/4
  if c['source'] in ('v5','v6') and old.exists():
   m=json.loads(old.with_suffix('.gz.json').read_text());assert hashlib.sha256(old.read_bytes()).hexdigest()==m['sha256']
   # original expected URL and validity checked again when decoding.
   src=old
  else:
   u=f'https://noaa-mrms-pds.s3.amazonaws.com/CONUS/RadarOnly_QPE_15M_00.00/{t:%Y%m%d}/MRMS_RadarOnly_QPE_15M_00.00_{t:%Y%m%d-%H%M00}.grib2.gz';_,m=a.whole(p,u);src=p
  ds=gdal.Open('/vsigzip/'+str(src));band=ds.GetRasterBand(1);md=band.GetMetadata();assert ds.RasterXSize==7000 and ds.RasterYSize==3500 and np.allclose(ds.GetGeoTransform(),[-130,.01,0,55,0,-.01]);assert md['GRIB_ELEMENT']=='RadarOnly_QPE_15M' and md['GRIB_UNIT']=='[mm]'and int(md['GRIB_VALID_TIME'])==int(t.timestamp())==int(md['GRIB_REF_TIME'])
  w,s,e,n=ex['box'];x=math.floor((w+130)*100+1e-7);y=math.floor((55-n)*100+1e-7);width=math.ceil((e+130)*100-1e-7)-x;height=math.ceil((55-s)*100-1e-7)-y;z=band.ReadAsArray(x,y,width,height).astype(np.float32);z[(z<0)|~np.isfinite(z)|(z==band.GetNoDataValue())]=np.nan
  m.update(valid=iso(t),product='RadarOnly_QPE_15M',raw_path=str(src.relative_to(B)),window=[x,y,width,height])
  np.savez_compressed(R/k/f'q{j:02}.npz',mm=z,transform=[-130+.01*x,.01,0,55-.01*y,0,-.01],meta=json.dumps(m))
 for j in range(9,29):jobs.append((k,f'q{j:02}',radar,(c,ex,j)))
 # HRRR latest fixed cycle t−2; start phase/land at lead 2, future precipitation leads 3–5.
 for h in range(2,6):jobs.append((k,f'hrrr{h}',a.fetch_model,(c,'hrrr',h,2)))
 if c['source']=='new':
  q=dict(f='json',monitoring_location_id=','.join(c['sites']),parameter_code='00060',datetime=iso(d-H)+'/'+iso(d+3*H),limit=10000)
  jobs.append((k,'00060',a.whole,(home/'flow.json','https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/items?'+urlencode(q))))
  jobs.append((k,'lsr',a.lsr,(dict(c,wfo='LSX'),)))
# prioritize new model and radar files for Baltimore and independent dates
def run(x):
 k,n,fn,args=x
 try:fn(*args);return dict(case=k,field=n,status='complete')
 except Exception as e:return dict(case=k,field=n,status='gap',error=repr(e))
jobs.sort(key=lambda j:(0 if j[1].startswith('hrrr') else 1, ['bal-071418','stl-20240716','stl-20240709','kc-071706','avl-20240927','stl-20220726','ky-20220728','kerr-20250704'].index(j[0])))
if __name__=='__main__':
 out=[]
 with concurrent.futures.ThreadPoolExecutor(12)as e:
  for f in concurrent.futures.as_completed([e.submit(run,j)for j in jobs]):
   r=f.result();out.append(r);print(r,flush=True);(P/'acquisition.json').write_text(json.dumps(out,indent=2)+'\n')
