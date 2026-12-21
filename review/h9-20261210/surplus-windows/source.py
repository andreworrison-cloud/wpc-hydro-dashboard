"""Shift-start forecasts from NOAA HRRR and the preceding nominal IEM FFG cycle; never forward-fill missing signed data. Python 3, GDAL, NumPy, pyproj."""
from pathlib import Path
import argparse,csv,json,re,time,hashlib,datetime as dt
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
from urllib.request import Request,urlopen
from threading import Lock
import numpy as np
from osgeo import gdal
from pyproj import Transformer
O=Path(__file__).resolve().parent;UTC=dt.timezone.utc;gdal.UseExceptions();LOCK=Lock();PCT=['CRAIN','CSNOW','CICEP','CFRZR']
def z(t):return t.astimezone(UTC).strftime('%Y-%m-%dT%H:%M:%SZ')
def tm(t):return dt.datetime.fromisoformat(t.replace('Z','+00:00'))
def sha(b):return hashlib.sha256(b).hexdigest()
def get(p,url,byte=None):
 side=p.with_suffix(p.suffix+'.json');
 if p.exists() and side.exists():
  j=json.loads(side.read_text());assert j['url']==url and j.get('bytes_requested')==byte and sha(p.read_bytes())==j['sha256'];return j
 for i in range(3):
  try:
   with urlopen(Request(url,headers={'User-Agent':'WPC-H9-review/1.0',**({'Range':'bytes=%s-%s'%tuple(byte)} if byte else {})}),timeout=38) as r:
    b=r.read(8_000_001);assert len(b)<=8_000_000
    if byte:assert r.status==206 and r.headers['Content-Range'].startswith('bytes %d-%d/'%tuple(byte)) and len(b)==byte[1]-byte[0]+1
    j=dict(url=url,bytes_requested=byte,sha256=sha(b),last_modified=z(parsedate_to_datetime(r.headers['Last-Modified'])),etag=r.headers.get('ETag'),length=len(b));p.write_bytes(b);side.write_text(json.dumps(j));return j
  except Exception:
   if i==2:raise
   time.sleep(i+1)
def fetch_shift(cache,shift):
 start=tm(shift['start_utc']);init=start-dt.timedelta(hours=3);hh=init.strftime('%Y%m%d%H');folder=cache/shift['shift_id'];folder.mkdir(exist_ok=True,parents=True)
 def gethour(h):
  pref='https://noaa-hrrr-bdp-pds.s3.amazonaws.com/hrrr.%s/conus/hrrr.t%02dz.wrfsfcf%02d.grib2'%(init.strftime('%Y%m%d'),init.hour,h);ip=folder/f'f{h:02}.idx';meta=get(ip,pref+'.idx');lines=ip.read_text().splitlines();fields={}
  for v in (['LAND'] if h==3 else ['APCP'])+PCT:
   step=f'{h-1}-{h} hour acc fcst' if v=='APCP' else f'{h} hour fcst';matches=[i for i,l in enumerate(lines) if f'd={hh}:{v}:surface:{step}:' in l];assert len(matches)==1,(hh,v,step);i=matches[0];ran=[int(lines[i].split(':')[1]),int(lines[i+1].split(':')[1])-1];p=folder/f'f{h:02}_{v}.grib2';fields[v]=dict(**get(p,pref+'?part='+str(ran[0]),ran),index_entry=lines[i]);
  return h,dict(index=meta,fields=fields)
 with ThreadPoolExecutor(max_workers=3) as pool:data=dict(pool.map(gethour,range(3,10)))
 directories=[];candidates=[]; cutoff=start.strftime('%Y%m%d%H');seen=set()
 for stamp in [start-dt.timedelta(hours=1),start-dt.timedelta(hours=24)]:
  dayurl=stamp.strftime('https://mesonet.agron.iastate.edu/archive/data/%Y/%m/%d/model/ffg/')
  if dayurl in seen:continue
  seen.add(dayurl);listing=folder/f'listing_{stamp:%Y%m%d}.html';directory=get(listing,dayurl);directories.append(directory);names=sorted(set(re.findall(r'href="(5kmffg_(\d{10})[.]grib2)"',listing.read_text())));candidates.extend((t,dayurl+name) for name,t in names if t<cutoff and t>=(start-dt.timedelta(hours=24)).strftime('%Y%m%d%H'))
 assert candidates;nom,url=max(candidates);ff=folder/'ffg.grib2';fg=get(ff,url);return dict(model_init=z(init),hrrr=data,ffg_listings=directories,ffg=fg,ffg_selected_snapshot=z(dt.datetime.strptime(nom,'%Y%m%d%H').replace(tzinfo=UTC)),earlier_snapshots=sorted(set(candidates)))
