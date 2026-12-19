"""Range-only RRFS archive recovery, matching frozen HRRR initializations and windows."""
from pathlib import Path
from datetime import datetime,timedelta,timezone
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from concurrent.futures import ThreadPoolExecutor
import hashlib,json
P=Path(__file__).resolve().parent
H=timedelta(hours=1)
ROOT='https://noaa-rrfs-ops-pds.s3.amazonaws.com/'
def now():return datetime.now(timezone.utc).isoformat()
def sha(b):return hashlib.sha256(b).hexdigest()
def get(p,url,ran=None):
 meta=p.with_suffix(p.suffix+'.json')
 if p.exists() and meta.exists():
  j=json.loads(meta.read_text());assert j['url']==url and j['range']==ran and sha(p.read_bytes())==j['sha256'];return j
 j={'url':url,'range':ran,'requested_utc':now()}
 try:
  headers={'User-Agent':'WPC-H9-research/1.0'}
  if ran:headers['Range']=f'bytes={ran[0]}-{ran[1]}'
  with urlopen(Request(url,headers=headers),timeout=30) as f:
   b=f.read(4_000_001);assert 0<len(b)<=4_000_000
   if ran:assert f.status==206 and f.headers['Content-Range'].startswith(f'bytes {ran[0]}-{ran[1]}/') and len(b)==ran[1]-ran[0]+1
   j.update(retrieved_utc=now(),status=f.status,modified=f.headers.get('Last-Modified'),etag=f.headers.get('ETag'),bytes=len(b),sha256=sha(b))
  p.write_bytes(b);return j
 except Exception as e:
  j.update(failed_utc=now(),error=str(e));raise
 finally:meta.write_text(json.dumps(j)+'\n')
def base(init,h):
 return ROOT+f'rrfs.{init:%Y%m%d}/{init:%H}/rrfs.t{init:%H}z.2dfld.3km.f{h:03d}.conus.grib2'
def hour(init,h,home):
 u=base(init,h);ip=home/f'f{h:02}.idx';get(ip,u+'.idx')
 lines=ip.read_text().splitlines()
 fields=['CRAIN','CSNOW','CICEP','CFRZR']+(['LAND'] if h==3 else ['APCP'])
 ix={}
 for v in fields:
  step=f'{h-1}-{h} hour acc fcst' if v=='APCP' else f'{h} hour fcst'
  hits=[i for i,l in enumerate(lines) if f'd={init:%Y%m%d%H}:{v}:surface:{step}:' in l]
  assert len(hits)==1,(h,v,hits)
  ix[v]=hits[0]
 for group in (['LAND'] if h==3 else ['APCP'],['CSNOW','CICEP','CFRZR','CRAIN']):
  inds=sorted(ix[v] for v in group)
  if len(inds)>1:assert inds==list(range(min(inds),max(inds)+1))
  lo=int(lines[min(inds)].split(':')[1]);hi=int(lines[max(inds)+1].split(':')[1])-1
  tag=group[0] if len(group)==1 else 'phase'
  p=home/f'f{h:02}_{tag}.grib2'
  j=get(p,u+f'?part={lo}',[lo,hi]);j['index_entries']=[lines[i] for i in inds];p.with_suffix(p.suffix+'.json').write_text(json.dumps(j)+'\n')
 print(home.name,h,'ok',flush=True)
def main():
 cases=json.loads((P/'frozen.json').read_text())
 results=[]
 for c in cases:
  k=c['shift_id'];init=datetime.fromisoformat(c['start_utc'].replace('Z','+00:00'))-3*H
  home=P/'rrfs'/k;home.mkdir(parents=True,exist_ok=True)
  try:
   get(home/'f04.idx',base(init,4)+'.idx')
  except Exception as e:
   print(k,'missing hourly product',str(e),flush=True)
   results.append(dict(shift=k,status='missing hourly index',error=str(e)));continue
  errors=[]
  with ThreadPoolExecutor(3) as pool:
   jobs=[(h,pool.submit(hour,init,h,home)) for h in range(3,10)]
   for h,job in jobs:
    try:job.result()
    except Exception as e:errors.append([h,str(e)]);print(k,h,str(e),flush=True)
  results.append(dict(shift=k,status='incomplete' if errors else 'complete',errors=errors))
  (P/'fetch-status.json').write_text(json.dumps(results,indent=2)+'\n')
 (P/'fetch-status.json').write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':main()
