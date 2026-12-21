from pathlib import Path
import json,zipfile,io,hashlib,datetime
from urllib.request import Request,urlopen
P=Path(__file__).resolve().parent;R=P/'raw'
URL='https://zenodo.org/api/records/17836579/files/3_Other_GIS_data.zip/content'
SIZE=701823498;CHUNK=262144;log=[];count=0
class Remote(io.RawIOBase):
 def __init__(self):self.pos=0;self.blocks={};self.etag=None
 def seekable(self):return True
 def readable(self):return True
 def tell(self):return self.pos
 def seek(self,x,w=0):self.pos=(0,self.pos,SIZE)[w]+x;return self.pos
 def readinto(self,b):
  global count
  n=max(0,min(len(b),SIZE-self.pos));i=0
  while i<n:
   k,j=divmod(self.pos,CHUNK);lo=k*CHUNK;hi=min(SIZE,lo+CHUNK)-1
   if k not in self.blocks:
    assert count<12_000_000
    h={'Range':f'bytes={lo}-{hi}','User-Agent':'H9 WPC research'}
    if self.etag:h['If-Range']=self.etag
    t=datetime.datetime.now(datetime.timezone.utc).isoformat()
    with urlopen(Request(URL,headers=h),timeout=25)as f:
     assert f.status==206 and f.headers.get('Content-Range')==f'bytes {lo}-{hi}/{SIZE}',(f.status,f.headers.get('Content-Range'))
     etag=f.headers.get('ETag');assert self.etag in (None,etag);self.etag=etag
     d=f.read(CHUNK+1);assert len(d)==hi-lo+1
     count+=len(d);self.blocks[k]=d
     log.append(dict(start=lo,end=hi,etag=etag,sha256=hashlib.sha256(d).hexdigest(),requested=t,retrieved=datetime.datetime.now(datetime.timezone.utc).isoformat()))
   z=min(n-i,len(self.blocks[k])-j);b[i:i+z]=self.blocks[k][j:j+z];i+=z;self.pos+=z
  return n
try:
 with zipfile.ZipFile(Remote()) as z:
  print([(i.filename,i.file_size)for i in z.infolist()],flush=True)
  for i in z.infolist():
   n=Path(i.filename).name
   if '__MACOSX' not in i.filename and n.startswith(('USGS_Eaton_Basin_Modified_6340','LA_DB_poly_for_volume_calc_6340')) and i.file_size<8_000_000:
    d=z.read(i);(R/n).write_bytes(d);print(n,len(d),flush=True)
finally:(R/'range-zip-log.json').write_text(json.dumps(dict(url=URL,total_bytes=count,parts=log),indent=2)+'\n')
