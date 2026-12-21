from pathlib import Path
import sys,json,hashlib,re,datetime,concurrent.futures,xml.etree.ElementTree as ET
from urllib.request import urlopen,Request
from urllib.parse import urlencode
P=Path(__file__).resolve().parent;B=P.parent;R=P/'raw'
sys.path.insert(0,str(B/'inputs/v5/pair'))
from fetch_rrfs import get
from email.utils import parsedate_to_datetime
def dt(s):
 try:return datetime.datetime.fromisoformat(s.replace('Z','+00:00'))
 except ValueError:return parsedate_to_datetime(s)
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def whole(p,u,limit=16<<20):
 p.parent.mkdir(parents=True,exist_ok=True);m={'url':u,'requested_utc':now()}
 try:
  with urlopen(Request(u,headers={'User-Agent':'WPC-H9-research/1.0'}),timeout=40) as r:
   b=r.read(limit+1);assert len(b)<=limit and len(b)==int(r.headers.get('Content-Length',len(b)));m.update(status=r.status,modified=r.headers.get('Last-Modified'),etag=r.headers.get('ETag'),sha256=hashlib.sha256(b).hexdigest(),bytes=len(b),retrieved_utc=now());p.write_bytes(b)
  return b,m
 except Exception as e:m.update(error=repr(e),failed_utc=now());raise
 finally:p.with_suffix(p.suffix+'.json').write_text(json.dumps(m)+'\n')
FIELD={'pw':'PWAT:entire atmosphere (considered as a single layer)','cape':'CAPE:180-0 mb above ground','u850':'UGRD:850 mb','v850':'VGRD:850 mb','q850':'SPFH:850 mb','om700':'VVEL:700 mb','ps':'PRES:surface'}
def hrrr(c):
 k=c['id'];home=R/k/'env';home.mkdir(parents=True,exist_ok=True);t=dt(c['init']);url=f'https://noaa-hrrr-bdp-pds.s3.amazonaws.com/hrrr.{t:%Y%m%d}/conus/hrrr.t{t:%H}z.wrfprsf02.grib2'
 idx=home/'f02.idx';get(idx,url+'.idx');ls=idx.read_text().splitlines();out=[]
 for key,p in FIELD.items():
  try:
   hits=[i for i,l in enumerate(ls)if f'd={t:%Y%m%d%H}:{p}:2 hour fcst:' in l]
   assert len(hits)==1,(key,hits);i=hits[0];lo=int(ls[i].split(':')[1]);hi=int(ls[i+1].split(':')[1])-1;raw=home/(key+'.grib2');m=get(raw,url+f'?part={lo}',[lo,hi]);m['index_entry']=ls[i];raw.with_suffix('.grib2.json').write_text(json.dumps(m)+'\n');out.append({'case':k,'field':key,'status':'complete'})
  except Exception as e:out.append({'case':k,'field':key,'status':'gap','error':repr(e)})
 return out
def stamp(k,tag):
 # NOAA s/e/c year + day-of-year + HHMMSS + tenth-second
 x=re.search('_'+tag+r'(\d{14})',k).group(1);return datetime.datetime.strptime(x[:13],'%Y%j%H%M%S').replace(tzinfo=datetime.timezone.utc)+datetime.timedelta(seconds=int(x[13])/10)
def satellite(c):
 k=c['id'];home=R/k/'abi';home.mkdir(parents=True,exist_ok=True);t=dt(c['decision']);sat='19'if t>=dt('2025-04-07T00:00:00Z')else'16';base=f'https://noaa-goes{sat}.s3.amazonaws.com/';entries=[];n={'s':'http://s3.amazonaws.com/doc/2006-03-01/'}
 for hour in [(t-datetime.timedelta(hours=2)).replace(minute=0,second=0),(t-datetime.timedelta(hours=1)).replace(minute=0,second=0)]:
  pre=f'ABI-L2-CMIPC/{hour:%Y/%j/%H}/OR_ABI-L2-CMIPC-M6C13'
  u=base+'?'+urlencode({'list-type':'2','prefix':pre});b,m=whole(home/f'list-{hour:%Y%m%d%H}.xml',u);root=ET.fromstring(b);assert root.findtext('s:IsTruncated',namespaces=n)=='false'
  for el in root.findall('s:Contents',n):
   key=el.findtext('s:Key',namespaces=n);mod=dt(el.findtext('s:LastModified',namespaces=n))
   entries.append(dict(key=key,start=stamp(key,'s').isoformat(),end=stamp(key,'e').isoformat(),created=stamp(key,'c').isoformat(),modified=mod.isoformat()))
 ok=[x for x in entries if dt(x['end'])<=dt(x['created'])<=t and dt(x['end'])<=dt(x['modified'])<=t];last=max(ok,key=lambda x:x['end'],default=None)
 reason=None;older=None
 if not last or t-dt(last['end'])>datetime.timedelta(minutes=20):reason='no recent clock-qualified scan'
 else:
  cand=[x for x in ok if abs((dt(x['end'])-dt(last['end'])).total_seconds()+1800)<=360]
  if cand:older=min(cand,key=lambda x:abs((dt(x['end'])-dt(last['end'])).total_seconds()+1800))
  else:reason='no clock-qualified earlier scan'
 j=dict(case=k,satellite=sat,decision=c['decision'],entries=entries,latest=last,older=older,status='gap' if reason else 'complete',reason=reason,actual_receipt=None)
 (home/'selection.json').write_text(json.dumps(j,indent=2)+'\n')
 if not reason:
  for tag,x in [('latest',last),('older',older)]:
   b,m=whole(home/(tag+'.nc'),base+x['key']);assert dt(m['modified'])==dt(x['modified'])
 return [{'case':k,'field':'ABI_pair','status':j['status'],'error':reason}]
def run(c,typ):
 try:return (hrrr if typ=='hrrr'else satellite)(c)
 except Exception as e:return [{'case':c['id'],'field':typ,'status':'gap','error':repr(e)}]
if __name__=='__main__':
 C=json.load(open(P/'frozen.json'))['cases'];res=[]
 with concurrent.futures.ThreadPoolExecutor(8)as e:
  fs=[e.submit(run,c,typ)for c in C for typ in ('hrrr','abi')]
  for f in concurrent.futures.as_completed(fs):
   a=f.result();res+=a;print(a,flush=True);(P/'acquisition.json').write_text(json.dumps(res,indent=2)+'\n')
