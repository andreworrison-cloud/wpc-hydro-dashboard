"""Atlanta 2026-12-04: archive-availability replay of native MRMS radar products.
Python 3.11+, NumPy and OSGeo GDAL built with GRIB support. Run in this folder.
"""
import concurrent.futures as cf,csv,gzip,hashlib,io,json,os,time,threading
from datetime import datetime,timedelta,timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.request import Request,urlopen
from xml.etree import ElementTree as ET
from osgeo import gdal
import numpy as np
gdal.UseExceptions();gdal.SetCacheMax(64*1024**2)
BASE='https://noaa-mrms-pds.s3.amazonaws.com/'
NAMES={'PrecipRate':(2,'[mm/hr]'),'RadarOnly_QPE_15M':(15,'[mm]'),'RadarOnly_QPE_01H':(10,'[mm]'),'RadarQualityIndex':(10,'[non-dim]')}
ROOT=Path(__file__).resolve().parent
CACHE=ROOT/'transient'; CACHE.mkdir(exist_ok=True)
OUT=ROOT/'derived'; OUT.mkdir(exist_ok=True)
RANGE=('2026-12-04T16:00:00Z','2026-12-04T19:10:00Z')
def utc(t):return t.isoformat(timespec='seconds').replace('+00:00','Z')
def dt(t):return datetime.fromisoformat(t.replace('Z','+00:00'))
def request(url):
 for i in range(4):
  try:
   with urlopen(Request(url,headers={'User-Agent':'WPC-Hydro-Research/Atlanta-replay'}),timeout=65) as r:return r.read(),dict(r.headers)
  except Exception:
   if i==3:raise
   time.sleep(1.2*(i+1))
def inventory(name):
 pref=f'CONUS/{name}_00.00/20261204/MRMS_{name}_00.00_20261204-'
 root=ET.fromstring(request(BASE+'?list-type=2&prefix='+pref)[0])
 assert root.findtext('{*}IsTruncated')=='false'
 listed={c.findtext('{*}Key'):c for c in root.findall('{*}Contents')}
 step,unit=NAMES[name]; t,end=map(dt,RANGE); jobs=[]
 while t<=end:
  key=pref+t.strftime('%H%M%S')+'.grib2.gz'
  c=listed.get(key)
  if c is None:jobs.append({'name':name,'valid':utc(t),'url':BASE+key,'missing':True})
  else:jobs.append({'name':name,'valid':utc(t),'url':BASE+key,'published':utc(dt(c.findtext('{*}LastModified'))),'bytes':int(c.findtext('{*}Size')),'etag':c.findtext('{*}ETag').strip('"')})
  t+=timedelta(minutes=step)
 return jobs
# One GRIB decoder at a time; network reads in parallel. Save tiny native regional grids only.
decode=threading.Lock()
def grid(j):
 name=j['name']; stem=name+'-'+j['valid'][11:16].replace(':',''); a=CACHE/(stem+'.npy'); m=CACHE/(stem+'.json')
 if m.exists() and a.exists():
  z=json.loads(m.read_text())
  if all(z.get(k)==j[k] for k in j):return z
 raw,heads=request(j['url'])
 assert len(raw)==j['bytes']
 headers={k.lower():v for k,v in heads.items()}
 assert headers['etag'].strip('"')==j['etag'] and utc(parsedate_to_datetime(headers['last-modified']))==j['published']
 obj=gzip.decompress(raw); j['sha256_gz']=hashlib.sha256(raw).hexdigest()
 with decode:
  path='/vsimem/atl-grib2'
  gdal.FileFromMemBuffer(path,obj)
  try:
   d=gdal.Open(path);b=d.GetRasterBand(1); md=b.GetMetadata();gt=d.GetGeoTransform()
   assert d.RasterCount==1 and (d.RasterXSize,d.RasterYSize)==(7000,3500)
   assert md['GRIB_ELEMENT']==name and md['GRIB_UNIT']==NAMES[name][1] and utc(datetime.fromtimestamp(int(md['GRIB_VALID_TIME']),timezone.utc))==j['valid']
   assert np.allclose(gt,[-130,.01,0,55,0,-.01],atol=1e-6,rtol=0) and d.GetSpatialRef().IsGeographic()
   w=b.ReadAsArray(4500,2050,120,120).astype('f4') # edges [-85,-83.8] x [33.3,34.5]
   w[w<0]=np.nan
   if name=='RadarQualityIndex': assert np.nanmax(w)<=1.001
   np.save(a,w);j['unit']=md['GRIB_UNIT'];j['missing_regional_cells']=int(np.isnan(w).sum())
  finally:
   b=d=None;gdal.Unlink(path)
 m.write_text(json.dumps(j))
 return j
def reportpoints():
 pts=list(csv.DictReader((ROOT/'reports.csv').open()))
 for k,(name,lat,lon) in enumerate([('USGS 02336300 Peachtree Creek',33.8203056,-84.4076389),('USGS 02336360 Nancy Creek',33.8691667,-84.3788889)]):
  pts.append({'location':name,'lat':lat,'lon':lon,'valid_utc':''})
 # choose nearest cell-center, ties deterministic south/east for coordinates on native cell edges.
 for p in pts:
  p['lat'],p['lon']=float(p['lat']),float(p['lon'])
  p['col']=int(np.floor(round((p['lon']+85)*100,7)));p['row']=int(np.floor(round((34.5-p['lat'])*100,7)))
 return pts
def savecsv(name,rows,cols):
 with (OUT/name).open('w') as f:
  w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows(rows)
def main():
 jobs=sum(list(cf.ThreadPoolExecutor(4).map(inventory,NAMES)),[])
 real=[j for j in jobs if not j.get('missing')]
 with cf.ThreadPoolExecutor(7) as ex:
  for i,j in enumerate(ex.map(grid,real)):
   if i%20==0:print(i+1,'/',len(real),j['name'],j['valid'],flush=True)
 pts=reportpoints(); series=[];snapshots={}; regions={}; status=[]
 for n in NAMES:
  items=sorted([json.loads((CACHE/(n+'-'+j['valid'][11:16].replace(':','')+'.json')).read_text()) if not j.get('missing') else j for j in jobs if j['name']==n],key=lambda j:j['valid'])
  status+=items; cube=[]
  for j in items:
   w=np.full((120,120),np.nan,'f4') if j.get('missing') else np.load(CACHE/(n+'-'+j['valid'][11:16].replace(':','')+'.npy'))
   cube.append(w)
   for p in pts:
    val=w[p['row'],p['col']]
    series.append({'site':p['location'],'site_time_utc':p['valid_utc'],'lat':p['lat'],'lon':p['lon'],'grid_lat':round(34.495-p['row']*.01,3),'grid_lon':round(-84.995+p['col']*.01,3),'product':n,'valid_utc':j['valid'],'archive_time_utc':j.get('published',''),'value':round(float(val),3) if np.isfinite(val) else '', 'unit':NAMES[n][1]})
  regions[n]=np.array(cube);regions[n+'_valid']=np.array([j['valid'] for j in items]);regions[n+'_archive']=np.array([j.get('published','') for j in items])
 np.savez_compressed(OUT/'rainfall-native-crops.npz',**regions,lon=np.round(-84.995+np.arange(120)*.01,3),lat=np.round(34.495-np.arange(120)*.01,3))
 savecsv('point-series.csv',series,list(series[0]))
 (OUT/'sources.json').write_text(json.dumps({'case':'Atlanta December 4, 2026','window':RANGE,'receipts':status,'grid':{'w':-85,'e':-83.8,'s':33.3,'n':34.5,'step_degrees':0.01,'rows':'north to south'},'cadence_minutes':{n:v[0] for n,v in NAMES.items()}},indent=1)+'\n')
if __name__=='__main__':main()
