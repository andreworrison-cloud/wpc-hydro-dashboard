from pathlib import Path
import sys,json, numpy as np
from osgeo import gdal
P=Path(__file__).resolve().parent;ROOT=P.parent;R=P/'raw'
sys.path.insert(0,str(ROOT/'h9-interactions'));from extract import subset,coverage_average,projected_weights,weights
ss=json.loads((P/'selected.json').read_text())
for s in ss:
 g=s['geometry'];sid=s['site'];c=s['city'];ip=sl=None;ic=sc=0.;errors=[]
 try:
  land=gdal.Open(str(R/(sid+'-land.tif')));imp=gdal.Open(str(R/(sid+'-imperv.tif')))
  assert np.allclose(land.GetGeoTransform(),imp.GetGeoTransform(),atol=.01,rtol=0)
  z,box=subset(land,g);w=projected_weights(g,z,3);l=land.GetRasterBand(1).ReadAsArray(*box);i=imp.GetRasterBand(1).ReadAsArray(*box)
  known=np.isin(l,[11,12,21,22,23,24,31,41,42,43,52,71,81,82,90,95]);mask=known&(l!=11)
  if w[known].sum()>=.9 and w[mask].sum()>=.25:ip,ic=coverage_average(np.where(i<=100,i,np.nan),w*mask/w[mask].sum())
 except Exception as e:errors.append('NLCD: '+repr(e))
 try:
  with np.load(R/(c+'-slope.npz')) as z:
   a=z['data'].astype(float);w=weights(g,z['transform'],a.shape,80);sl,sc=coverage_average(np.where(a>=0,a*100,np.nan),w)
 except Exception as e:errors.append('slope: '+repr(e))
 s.update(imperv=ip,impervCoverage=ic*100,slope=sl,slopeCoverage=sc*100,errors=errors)
 print(sid,ip,sl,errors,flush=True)
(P/'static.json').write_text(json.dumps(ss,separators=(',',':'))+'\n')
