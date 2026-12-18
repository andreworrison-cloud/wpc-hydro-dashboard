from pathlib import Path
import json,sys
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'atlas'))
from terrain import ETAG,URL,Blocks,h5py,np
with Blocks() as b,h5py.File(b,'r') as f:
 a=f['SLOPE'];assert a.attrs['standard_name'].decode()=="MERIT '1K' slope"
 scalar=lambda k:float(np.asarray(f.attrs[k]).item())
 dx,dy,lon,lat=map(scalar,('DX','DY','SOUTH_WEST_CORNER_LON','SOUTH_WEST_CORNER_LAT'))
 for name,(w,s,e,n) in json.loads((P/'boxes.json').read_text()).items():
  x0=int(np.floor((w-lon)/dx))-1;x1=int(np.ceil((e-lon)/dx))+2
  y0=int(np.floor((s-lat)/dy))-1;y1=int(np.ceil((n-lat)/dy))+2
  t=a[y0:y1,x0:x1][::-1].copy();gt=[lon+(x0-.5)*dx,dx,0,lat+(y1-.5)*dy,0,-dy]
  np.savez_compressed(P/'raw'/(name+'-slope.npz'),data=t,transform=gt,url=URL,etag=ETAG)
  print(name,t.shape,len(b.mem),flush=True)
