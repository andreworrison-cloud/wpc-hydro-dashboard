"""Rebuild native MRMS crops, July 26 2022. Python 3.11+, GDAL GRIB, NumPy. Raw responses are not retained."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone,timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.request import urlopen,Request
from xml.etree import ElementTree as ET
import gzip,hashlib,time,json,threading,os
import numpy as np
from osgeo import gdal
gdal.UseExceptions();gdal.SetCacheMax(64<<20)
ROOT=Path(__file__).resolve().parent
CACHE=Path(os.environ.get('STL_RAIN_CACHE',str(ROOT/'transient')));CACHE.mkdir(exist_ok=True,parents=True)
BASE='https://noaa-mrms-pds.s3.amazonaws.com/'
# Native edges; broad enough to enclose the urban tributaries on both sides of the river.
W,E,S,N=-91.3,-89.6,38.0,39.3
NC,NR=round((E-W)*100),round((N-S)*100)
C,R=round((W+130)*100),round((55-N)*100)
lock=threading.Lock()
def request(url):
 for i in range(4):
  try:
   with urlopen(Request(url,headers={'User-Agent':'Hydro-Dashboard-research-StLouis-replay'}),timeout=40) as f:return f.read(),{k.lower():v for k,v in f.headers.items()}
  except Exception:
   if i==3:raise
   time.sleep(1+i)
def iso(t):return t.isoformat(timespec='seconds').replace('+00:00','Z')
def dt(s):return datetime.fromisoformat(s.replace('Z','+00:00'))
day=dt('2022-07-26T00:00:00Z')
q='RadarOnly_QPE_15M';r='RadarQualityIndex';m='MultiSensor_QPE_12H_Pass2';o='MultiSensor_QPE_06H_Pass2'
names={q:('[mm]',range(0,18*60+1,15)),r:('[non-dim]',range(0,18*60+1,60)),m:('[mm]',[12*60,15*60,18*60]),o:('[mm]',[6*60,9*60,12*60,15*60,18*60])}
def inventory(name):
 pref=f'CONUS/{name}_00.00/20220726/MRMS_{name}_00.00_20220726-'
 x=ET.fromstring(request(BASE+'?list-type=2&prefix='+pref)[0]);assert x.findtext('{*}IsTruncated')=='false'
 catalog={it.findtext('{*}Key'):it for it in x.findall('{*}Contents')};jobs=[]
 for minutes in names[name][1]:
  t=day+timedelta(minutes=minutes);key=pref+t.strftime('%H%M%S')+'.grib2.gz';item=catalog.get(key)
  row={'product':name,'valid':iso(t),'key':key}
  if item is None:row['missing']=True
  else:row.update(published=iso(dt(item.findtext('{*}LastModified'))),bytes=int(item.findtext('{*}Size')),etag=item.findtext('{*}ETag').strip('"'))
  jobs.append(row)
 return jobs
def extract(j):
 if j.get('missing'):return j
 stem=j['product']+j['valid'][11:16].replace(':','');meta=CACHE/(stem+'.json');dest=CACHE/(stem+'.npy')
 if dest.exists() and meta.exists():
  old=json.loads(meta.read_text())
  if all(old.get(k)==v for k,v in j.items()):return old
 raw,h=request(BASE+j['key']);assert len(raw)==j['bytes'] and h['etag'].strip('"')==j['etag'] and iso(parsedate_to_datetime(h['last-modified']))==j['published']
 assert dt(j['published'])>=dt(j['valid'])
 obj=gzip.decompress(raw);j['sha256_gz']=hashlib.sha256(raw).hexdigest()
 with lock:
  path='/vsimem/stl-rain.grib2';gdal.FileFromMemBuffer(path,obj)
  try:
   d=gdal.Open(path);b=d.GetRasterBand(1);md=b.GetMetadata();gt=d.GetGeoTransform()
   assert d.RasterCount==1 and (d.RasterXSize,d.RasterYSize)==(7000,3500)
   assert np.allclose(gt,[-130,.01,0,55,0,-.01],rtol=0,atol=1e-6) and d.GetSpatialRef().IsGeographic(),gt
   assert (md['GRIB_ELEMENT'],md['GRIB_UNIT'],int(md['GRIB_VALID_TIME']))==(j['product'],names[j['product']][0],int(dt(j['valid']).timestamp())),md
   v=b.ReadAsArray(C,R,NC,NR).astype('f4');v[v<0]=np.nan
   j['n_missing_crop']=int(np.isnan(v).sum());j['unit']=md['GRIB_UNIT']
   if j['product']==r:assert np.nanmax(v)<=1.001
   np.save(dest,v)
  finally:
   b=d=None;gdal.Unlink(path)
 meta.write_text(json.dumps(j));return j
def main():
 with ThreadPoolExecutor(4) as p:jobs=sum(p.map(inventory,names),[])
 with ThreadPoolExecutor(6) as p:
  jobs=list(p.map(extract,jobs))
 fields={'lat':np.round(N-(.5+np.arange(NR))*.01,3),'lon':np.round(W+(.5+np.arange(NC))*.01,3)}
 for n in names:
  it=[j for j in jobs if j['product']==n];fields[n]=np.array([np.full((NR,NC),np.nan,'f4') if j.get('missing') else np.load(CACHE/(n+j['valid'][11:16].replace(':','')+'.npy')) for j in it]);fields[n+'_valid']=np.array([j['valid'] for j in it]);fields[n+'_archive']=np.array([j.get('published','') for j in it])
 np.savez_compressed(ROOT/'native-crops.npz',**fields)
 (ROOT/'sources.json').write_text(json.dumps(dict(archive=BASE,edges_w_e_s_n=[W,E,S,N],cellsize_deg=.01,frames=jobs),indent=1)+'\n')
 print([(n,sum(j['product']==n and not j.get('missing') for j in jobs)) for n in names],flush=True)
if __name__=='__main__':main()
