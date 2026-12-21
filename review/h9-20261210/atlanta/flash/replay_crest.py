"""Atlanta FLASH-CREST diagnostic; run from any cwd with Python GDAL and NumPy."""
import csv,datetime as dt,gzip,hashlib,io,json,math,tempfile,urllib.request,time,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from xml.etree import ElementTree as ET
from osgeo import gdal
import numpy as np
gdal.UseExceptions()
gdal.SetCacheMax(32*1024*1024)
P=Path(__file__).resolve().parent
base='https://noaa-mrms-pds.s3.amazonaws.com/'
prefix='CONUS/FLASH_CREST_MAXUNITSTREAMFLOW_00.00/20261204/'
def get(url):
 for n in range(3):
  try:
   with urllib.request.urlopen(url,timeout=40) as r:return r.read()
  except Exception:
   if n==2:raise
   time.sleep(1+n)
def utc(t):return t.astimezone(dt.timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')
def stamp(k):return dt.datetime.strptime(k.rsplit('_',1)[1][:15],'%Y%m%d-%H%M%S').replace(tzinfo=dt.timezone.utc)
def run():
 with (P/'sites.csv').open() as f:s=[(r['location'],float(r['lat']),float(r['lon']),r['valid_utc']) for r in csv.DictReader(f)]
 s.extend([('Peachtree Creek USGS 02336300',33.8203056,-84.4076389,''),('Nancy Creek USGS 02336360',33.8691667,-84.3788889,'')])
 root=ET.fromstring(get(base+'?list-type=2&prefix='+prefix))
 objects=[(c.find('{*}Key').text,c.find('{*}LastModified').text,int(c.find('{*}Size').text)) for c in root.findall('{*}Contents')]
 objects=[r for r in objects if 1600<=int(stamp(r[0]).strftime('%H%M'))<=2000]
 assert len(objects)==25 and all(stamp(b[0])-stamp(a[0])==dt.timedelta(minutes=10) for a,b in zip(objects,objects[1:]))
 def fetch(obj):
  k,lm,size=obj
  b=get(base+k)
  assert len(b)==size
  return b
 receipts=[];vals=[];tiles=[]; grid=None
 with ThreadPoolExecutor(max_workers=5) as exe:
  for (key,lm,size),b in zip(objects,exe.map(fetch,objects)):
   t=stamp(key);posted=dt.datetime.fromisoformat(lm.replace('Z','+00:00'))
   assert t<=posted<t+dt.timedelta(minutes=12)
   with tempfile.NamedTemporaryFile(suffix='.grib2') as f:
    f.write(gzip.decompress(b));f.flush()
    ds=gdal.Open(f.name); band=ds.GetRasterBand(1);meta=band.GetMetadata()
    assert meta['GRIB_ELEMENT']=='FLASH_CREST_MAXUNITSTREAMFLOW' and meta['GRIB_UNIT']=='[m^3/s/km^2]' and int(meta['GRIB_VALID_TIME'])==int(t.timestamp())==int(meta['GRIB_REF_TIME'])
    gt=ds.GetGeoTransform();assert ds.RasterXSize==7000 and ds.RasterYSize==3500 and abs(gt[1]-.01)<.000001 and abs(gt[5]+.01)<.000001
    # Preserve native grid (covers 33.3–34.5N, 85.0–83.8W, with a cell of padding).
    c0,r0=4499,2049;w,h=122,122
    a=band.ReadAsArray(c0,r0,w,h).astype('float32')
    a[a<0]=np.nan
    assert np.isfinite(a).any()
    band=None;ds=None
   ax=gt[0]+(c0+np.arange(w)+.5)*gt[1];ay=gt[3]+(r0+np.arange(h)+.5)*gt[5]
   # For 0.01-degree-rounded LSRs the nearest two/four centers may be effectively
   # tied. Choose the containing GDAL pixel consistently; add a 2-km radius maximum.
   for name,lat,lon,occ in s:
    c=math.floor((lon-gt[0])/gt[1])-c0;r=math.floor((lat-gt[3])/gt[5])-r0
    dist=np.hypot((ay[:,None]-lat)*111.2,(ax[None,:]-lon)*111.2*math.cos(math.radians(lat)))
    v=a[r,c];near=a[dist<=2]
    vals.append([utc(t),utc(posted),name,lat,lon,occ,round(float(ay[r]),5),round(float(ax[c]),5),str(round(float(v),3)) if np.isfinite(v) else '',round(float(np.nanmax(near)),3) if np.isfinite(near).any() else '',int(np.isfinite(near).sum())])
   tiles.append(a);receipts.append(dict(valid=utc(t),archived_last_modified=utc(posted),key=key,size=size,sha256_gzip=hashlib.sha256(b).hexdigest(),valid_cells=int(np.isfinite(a).sum())))
 np.savez_compressed(P/'crest_windows.npz',values=np.stack(tiles),longitude=ax,latitude=ay,valid_utc=[r['valid'] for r in receipts])
 with (P/'crest_points.csv').open('w') as f:
  w=csv.writer(f);w.writerow(['runtime_utc','s3_available_utc','site','lat','lon','report_occurrence_utc','cell_lat','cell_lon','unit_flow_m3_s_km2','radius_2km_max_m3_s_km2','radius_2km_valid_cells']);w.writerows(vals)
 (P/'crest_receipts.json').write_text(json.dumps(receipts,indent=2)+'\n')
if __name__=='__main__':run()
