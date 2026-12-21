from pathlib import Path
from datetime import datetime, timezone
from urllib.request import urlopen,Request
from urllib.parse import urlencode
import json,hashlib,csv,io,concurrent.futures
P=Path(__file__).resolve().parent
# Calendar list frozen before querying. Pick first day in this fixed order with <0.01 in at both stations.
spec={'hou':dict(network='TX_ASOS',stations=['IAH','HOU'],dates=['2024-05-09','2024-05-16','2024-05-23','2024-05-30'],start='2024-05-09',end='2024-05-31'),'tpa':dict(network='FL_ASOS',stations=['TPA','SRQ'],dates=['2024-08-12','2024-08-19','2024-08-26','2024-08-29'],start='2024-08-12',end='2024-08-30')}
(p:=P/'screen-spec.json').write_text(json.dumps(dict(frozen_utc=datetime.now(timezone.utc).isoformat(),rule='first listed calendar day with both local-day ASOS totals numeric and <0.01 inches (airport screen, not basin truth)',regions=spec),indent=2)+'\n')
def fetch(r,s,station):
 u='https://mesonet.agron.iastate.edu/cgi-bin/request/daily.py?'+urlencode(dict(network=s['network'],stations=station,sts=s['start'],ets=s['end'],vars='precip',format='csv'))
 p=P/'raw'/f'{r}-{station}-daily.csv';start=datetime.now(timezone.utc).isoformat()
 try:
  with urlopen(Request(u,headers={'User-Agent':'WPC-H9-research/1.0'}),timeout=30) as a:b=a.read();m=dict(status=a.status,sha256=hashlib.sha256(b).hexdigest(),bytes=len(b))
  p.write_bytes(b);print(r,station,b[:250],flush=True)
 except Exception as e:m=dict(error=repr(e));print(r,station,repr(e))
 p.with_suffix('.meta.json').write_text(json.dumps(dict(url=u,requested_utc=start,retrieved_utc=datetime.now(timezone.utc).isoformat(),**m),indent=2)+'\n')
with concurrent.futures.ThreadPoolExecutor(4) as ex:list(ex.map(lambda a:fetch(*a),[(r,s,station)for r,s in spec.items()for station in s['stations']]))
