"""Original warning issuance polygons from IEM archive, no follow-up geometry."""
from acquire import *
import zipfile,io
def one(c):
 t=utc(c['start']);p=R/(c['id']+'-warnings.zip')
 if p.exists():return
 q=dict(simple=1,accept='shapefile',location_group='wfo',timeopt=1,phenomena='FF',significance='W',limitps=1,wfo=c['wfo'],sts=iso(t-12*H),ets=iso(t+9*H))
 # Fetch start times from 12h before through +9h. Preserve original issuance, not impact.
 for i,dt in enumerate([t-12*H,t+9*H],1):
  for k in ('year','month','day','hour','minute'):q[k+str(i)]=getattr(dt,k)
 u='https://mesonet.agron.iastate.edu/cgi-bin/request/gis/watchwarn.py?'+urlencode(q)
 b,m=get(u);z=zipfile.ZipFile(io.BytesIO(b));assert z.testzip() is None;save(p,b,m)
 print(c['id'],z.namelist(),flush=True)
if __name__=='__main__':
 with ThreadPoolExecutor(3) as e:
  for c,f in zip(cases,[e.submit(one,c)for c in cases]):
   try:f.result()
   except Exception as ex:print('GAP',c['id'],repr(ex),flush=True)
