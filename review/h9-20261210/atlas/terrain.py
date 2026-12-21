"""Read just the native terrain windows from NASA NLDAS-3's static MERIT data."""
from pathlib import Path
import io,json,math,os
import h5py, numpy as np
from urllib.request import urlopen,Request

ROOT=Path(__file__).resolve().parent
CACHE=ROOT/'cache'
URL='https://nasa-waterinsight.s3.us-west-2.amazonaws.com/NLDAS3/static/lis_input.nldas3.noahmp401.1km.hymap.nc'
ETAG='"1021e6c5d54f792b105414b5dc9c9278-290"'
class Blocks(io.RawIOBase):
 def __init__(self):
  h=urlopen(Request(URL,headers={'Range':'bytes=0-1023'}),timeout=30);h.read(1024)
  assert h.headers['ETag']==ETAG
  self.size=int(h.headers['Content-Range'].split('/')[-1]);self.pos=0;self.block=1024*1024;self.mem={}
 def seekable(self):return True
 def readable(self):return True
 def tell(self):return self.pos
 def seek(self,p,w=0): self.pos=(0,self.pos,self.size)[w]+p;return self.pos
 def readinto(self,b):
  n=min(len(b),self.size-self.pos); i=0
  while i<n:
   k,j=divmod(self.pos,self.block);lo=k*self.block;hi=min(lo+self.block,self.size)-1
   if k not in self.mem:
    r=urlopen(Request(URL,headers={'Range':f'bytes={lo}-{hi}','If-Match':ETAG}),timeout=40);data=r.read(self.block+1)
    if r.status!=206 or len(data)!=hi-lo+1 or r.headers['Content-Range']!=f'bytes {lo}-{hi}/{self.size}':raise ValueError("Bad partial response")
    self.mem[k]=data
   t=min(self.block-j,n-i);b[i:i+t]=self.mem[k][j:j+t];self.pos+=t;i+=t
  return n
def extract():
 with Blocks() as b,h5py.File(b,'r') as f:
  a=f['SLOPE'];assert a.attrs['standard_name'].decode()=="MERIT '1K' slope"
  scalar=lambda k:float(np.asarray(f.attrs[k]).item())
  dx,dy,lon,lat=map(scalar,('DX','DY','SOUTH_WEST_CORNER_LON','SOUTH_WEST_CORNER_LAT'))
  print(a.shape,a.chunks,dx,dy,lon,lat,flush=True)
  for name,(w,s,e,n) in {'clt':(-81.15,34.9,-80.50,35.55),'stl':(-90.59,38.4,-90.07,38.9)}.items():
   x0=int(np.floor((w-lon)/dx))-1;x1=int(np.ceil((e-lon)/dx))+2
   y0=int(np.floor((s-lat)/dy))-1;y1=int(np.ceil((n-lat)/dy))+2
   t=a[y0:y1,x0:x1][::-1].copy()
   assert list(t.shape)==[y1-y0,x1-x0]
   transform=[lon+(x0-.5)*dx,dx,0,lat+(y1-.5)*dy,0,-dy]
   np.savez_compressed(ROOT/(name+'-slope.npz'),data=t,transform=transform)
   print(name,t.shape,'blocks used',len(b.mem),np.nanmin(t),np.nanmax(t),flush=True)
if __name__=='__main__':extract()
