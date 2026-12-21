"""Fetch original NOAA MRMS GRIBs and retain numeric native crops. Run after cohort freeze; stdlib + GDAL + NumPy."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone,timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.request import urlopen,Request
from urllib.error import HTTPError
from xml.etree import ElementTree as ET
import argparse,csv,gzip,hashlib,time,json,threading
import numpy as np
from osgeo import gdal
from replay import ROOT,W,E,S,N,NC,NR,iso,sec
gdal.UseExceptions();gdal.SetCacheMax(60<<20)
C,R=round((W+130)*100),round((55-N)*100)
BASE='https://noaa-mrms-pds.s3.amazonaws.com/'
Q='RadarOnly_QPE_15M';P='MultiSensor_QPE_06H_Pass2';lock=threading.Lock()
def request(url):
    for n in range(4):
        try:
            with urlopen(Request(url,headers={'User-Agent':'WPC-Hydro-DeskResearch/2026.12'}),timeout=35) as f:return f.read(),{k.lower():v for k,v in f.headers.items()}
        except Exception:
            if n==3:raise
            time.sleep(1+n)
def read_shift():
    with (ROOT.parent/'cohort/shifts.csv').open() as f:return list(csv.DictReader(f))
def ut(t):return datetime.fromtimestamp(t,timezone.utc)
def pref(name,t):return f"CONUS/{name}_00.00/{ut(t):%Y%m%d}/MRMS_{name}_00.00_{ut(t):%Y%m%d}-"
def inventory(p):
    raw,h=request(BASE+'?list-type=2&prefix='+p);x=ET.fromstring(raw);assert x.findtext('{*}IsTruncated')=='false';return {a.findtext('{*}Key'):dict(archive_utc=iso(sec(a.findtext('{*}LastModified'))),bytes=int(a.findtext('{*}Size')),etag=a.findtext('{*}ETag').strip('"')) for a in x.findall('{*}Contents')}
def extract(j,cache):
    if j.get('missing'):return j
    stem=Path(j['key']).name;meta=cache/(stem+'.json');dest=cache/(stem+'.npy')
    if dest.exists() and meta.exists():
        old=json.loads(meta.read_text())
        if all(old.get(k)==v for k,v in j.items()) and hashlib.sha256(dest.read_bytes()).hexdigest()==old.get('crop_sha256_npy'):return old
    raw,h=request(BASE+j['key']);assert len(raw)==j['bytes'] and h['etag'].strip('"')==j['etag'] and iso(parsedate_to_datetime(h['last-modified']).timestamp())==j['archive_utc']
    assert sec(j['archive_utc'])>=sec(j['valid_utc'])
    obj=gzip.decompress(raw);j['source_sha256_gz']=hashlib.sha256(raw).hexdigest()
    with lock:
        path='/vsimem/charlotte-mrms.grib2';gdal.FileFromMemBuffer(path,obj)
        try:
            d=gdal.Open(path);b=d.GetRasterBand(1);md=b.GetMetadata();gt=d.GetGeoTransform()
            assert d.RasterCount==1 and (d.RasterXSize,d.RasterYSize)==(7000,3500)
            assert np.allclose(gt,[-130,.01,0,55,0,-.01],rtol=0,atol=1e-6) and d.GetSpatialRef().IsGeographic()
            assert (md['GRIB_ELEMENT'],md['GRIB_UNIT'],int(md['GRIB_VALID_TIME']))==(j['product'],'[mm]',int(sec(j['valid_utc']))),md
            v=b.ReadAsArray(C,R,NC,NR).astype('f4');v[v<0]=np.nan;np.save(dest,v)
            j['crop_sha256_npy']=hashlib.sha256(dest.read_bytes()).hexdigest();j['crop_missing_cells']=int(np.isnan(v).sum())
        finally:
            b=d=None;gdal.Unlink(path)
    meta.write_text(json.dumps(j));return j
def main(cache):
    cache.mkdir(exist_ok=True,parents=True);(ROOT/'fields').mkdir(exist_ok=True);shifts=read_shift()
    plan=[]
    for row in shifts:
        t=sec(row['start_utc']);end=sec(row['end_utc']);assert end-t==21600
        for name,idx in [(Q,np.arange(-195,361,15)),(P,[360,720])]:
            for delta in idx:
                tt=t+int(delta)*60;p=pref(name,tt);key=p+ut(tt).strftime('%H%M%S')+'.grib2.gz'
                plan.append(dict(shift_id=row['shift_id'],product=name,valid_utc=iso(tt),key=key))
    prefixes=sorted({pref(j['product'],sec(j['valid_utc'])) for j in plan})
    with ThreadPoolExecutor(6) as ex:cats=dict(zip(prefixes,ex.map(inventory,prefixes)))
    for j in plan:j.update(cats[pref(j['product'],sec(j['valid_utc']))].get(j['key'],{'missing':True}))
    with ThreadPoolExecutor(8) as ex:arr=list(ex.map(lambda j:extract(j,cache),plan))
    def native(j):return np.full((NR,NC),np.nan,'f4') if j.get('missing') else np.load(cache/(Path(j['key']).name+'.npy'))
    for row in shifts:
        k=row['shift_id'];jj=[j for j in arr if j['shift_id']==k];q=[j for j in jj if j['product']==Q];p,f=[j for j in jj if j['product']==P]
        np.savez_compressed(ROOT/'fields'/f'{k}.npz',lat=np.round(N-(.5+np.arange(NR))*.01,3),lon=np.round(W+(.5+np.arange(NC))*.01,3),mm=np.stack([native(j) for j in q]),valid_utc=np.array([j['valid_utc'] for j in q]),archive_utc=np.array([j.get('archive_utc','') for j in q]),pass2_mm=native(p),pass2_valid_utc=p['valid_utc'],pass2_archive_utc=p.get('archive_utc',''),pass2_next6h_mm=native(f),pass2_next6h_valid_utc=f['valid_utc'],pass2_next6h_archive_utc=f.get('archive_utc',''))
    (ROOT/'sources.json').write_text(json.dumps(dict(origin=BASE,product_units='mm',crop_edges_w_e_s_n=[W,E,S,N],objects=arr),indent=1)+'\n')
    print('Downloaded or checked',len(arr),'numerical frames; missing',sum(bool(j.get('missing')) for j in arr))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--cache',type=Path,required=True);main(p.parse_args().cache)
