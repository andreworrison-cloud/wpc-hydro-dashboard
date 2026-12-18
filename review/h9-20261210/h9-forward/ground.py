from inventory import *
import numpy as np,math
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor
S=json.loads((P/'selected.json').read_text())
def one(x):
 c,tag,b=x;t='2024-01-01T00:00:00.000Z'
 k={'imperv':'Fractional-Impervious-Surface','land':'Land-Cover'}[tag]+'-Native_conus_year_data'
 q=dict(service='WCS',version='1.0.0',request='GetCoverage',coverage='mrlc_'+k+':'+k,crs='EPSG:5070',bbox=b,resx=30,resy=30,format='GeoTIFF',time=t+'/'+t)
 try:
  z=get(R/(c+'-'+tag+'.tif'),'https://www.mrlc.gov/geoserver/ows?'+urlencode(q),90<<20)
  assert z[:4] in (b'II*\x00',b'MM\x00*')
  print(c,tag,len(z),flush=True)
 except Exception as e:print(c,tag,repr(e),flush=True)
if __name__=='__main__':
 jobs=[];boxes={}
 for c in D:
  gg=[s['geometry'] for s in S if s['city']==c]
  if not gg:continue
  aa=np.array([geo(g).GetEnvelope() for g in gg]);b=','.join(str(fn((v-15)/30)*30+15) for fn,v in zip([math.floor]*2+[math.ceil]*2,[aa[:,0].min()-300,aa[:,2].min()-300,aa[:,1].max()+300,aa[:,3].max()+300]))
  bb=np.array([ogr.CreateGeometryFromJson(json.dumps(g)).GetEnvelope() for g in gg]);boxes[c]=[float(v)for v in [bb[:,0].min(),bb[:,2].min(),bb[:,1].max(),bb[:,3].max()]]
  jobs.extend((c,tag,b) for tag in ('land','imperv'))
 (P/'boxes.json').write_text(json.dumps(boxes,indent=2)+'\n')
 with ThreadPoolExecutor(2)as p:list(p.map(one,jobs))
