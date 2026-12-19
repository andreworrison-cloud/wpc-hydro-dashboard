"""Preserve bounded archive inventory probes for gaps without selecting replacement cases."""
from pathlib import Path
from datetime import datetime,timezone
from urllib.request import urlopen
import json,hashlib
P=Path(__file__).resolve().parent
ops='https://noaa-rrfs-ops-pds.s3.amazonaws.com/'
proto='https://noaa-rrfs-pds.s3.amazonaws.com/'
urls={}
for d in ['20260710','20260717']:
 for tag,b in [('ops',ops),('prototype',proto)]:
  for prefix in ([f'rrfs.{d}/'] if tag=='ops' else [f'rrfs.{d}/',f'rrfs_a/rrfs.{d}/']):
   key=f'{tag}-{d}-'+('a' if prefix.startswith('rrfs_a') else 'root')
   urls[key]=b+'?list-type=2&max-keys=5&prefix='+prefix
for h in [3,9]:
 urls[f'tuc-subhour-f{h:03}']=ops+f'rrfs.20260831/13/rrfs.t13z.2dfld.3km.subh.f{h:03}.conus.grib2.idx'
urls['tuc-hourly-inventory']=ops+'?list-type=2&max-keys=10&prefix=rrfs.20260831/13/rrfs.t13z.2dfld.3km.f'
out={}
for k,u in urls.items():
 j={'url':u,'request_utc':datetime.now(timezone.utc).isoformat()}
 try:
  with urlopen(u,timeout=15) as f:
   b=f.read(1000001);assert len(b)<=1000000
   j.update(status=f.status,retrieved_utc=datetime.now(timezone.utc).isoformat(),modified=f.headers.get('Last-Modified'),sha256=hashlib.sha256(b).hexdigest(),response=b.decode())
 except Exception as e:j.update(error=str(e),failed_utc=datetime.now(timezone.utc).isoformat())
 out[k]=j
(P/'gap-probes.json').write_text(json.dumps(out,indent=2)+'\n')
