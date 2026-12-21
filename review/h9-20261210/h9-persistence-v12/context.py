from pathlib import Path
import json,hashlib,concurrent.futures,sys,math
from osgeo import gdal,ogr,osr
import numpy as np
from urllib.parse import urlencode
P=Path(__file__).resolve().parent;B=P.parent;R=P/'raw'
a={'__file__':str(P/'acquire.py'),'__name__':'imported'};exec((P/'acquire.py').read_text().rsplit("if __name__=='__main__':",1)[0],a);whole=a['whole'];C=a['C']
s={'__file__':str(B/'work/slope_fetch.py')};exec((B/'work/slope_fetch.py').read_text().split('for c in json.load')[0],s);s['R']=R
# Fixed static retrospective context. 2024 NLCD native 30m request, regional 90m nearest sample via service to constrain size; document sampling.
def imperv(c):
 k=c['region'];w,s,e,n=c['box'];src=osr.SpatialReference();src.ImportFromEPSG(4326);src.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);dst=osr.SpatialReference();dst.ImportFromEPSG(5070);dst.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);tx=osr.CoordinateTransformation(src,dst);xy=[tx.TransformPoint(x,y) for x in [w,e]for y in [s,n]];W,S,E,N=min(x[0]for x in xy),min(x[1]for x in xy),max(x[0]for x in xy),max(x[1]for x in xy)
 W,S,E,N=[f((v+o)/90)*90 for v,o,f in [(W,-500,math.floor),(S,-500,math.floor),(E,500,math.ceil),(N,500,math.ceil)]]
 v='Fractional-Impervious-Surface-Native_conus_year_data';t='2024-01-01T00:00:00.000Z';q=dict(service='WCS',version='1.0.0',request='GetCoverage',coverage='mrlc_'+v+':'+v,crs='EPSG:5070',bbox=','.join(map(str,[W,S,E,N])),resx=90,resy=90,format='GeoTIFF',time=t+'/'+t)
 p=R/(k+'-imperv.tif');whole(p,'https://www.mrlc.gov/geoserver/ows?'+urlencode(q),20<<20);d=gdal.Open(str(p));assert d and d.RasterCount==1;print(k,'imperv',d.GetGeoTransform(),flush=True)
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(4)as e:
  fs=[e.submit(f,*args)for c in C[::2]for f,args in [(imperv,(c,)),(s['slope'],(c['region'],c['box']))]]
  for f in concurrent.futures.as_completed(fs):
   try:f.result()
   except Exception as e:print('gap',repr(e),flush=True)
