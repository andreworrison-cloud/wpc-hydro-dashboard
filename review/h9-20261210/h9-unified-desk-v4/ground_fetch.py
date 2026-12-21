from pathlib import Path
import sys,json,math,concurrent.futures
from urllib.parse import urlencode
from osgeo import ogr,osr
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'phase4'))
import acquire as a
R=P/'raw'
s=osr.SpatialReference();s.ImportFromEPSG(4326);s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);d=osr.SpatialReference();d.ImportFromEPSG(5070);d.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);ct=osr.CoordinateTransformation(s,d)
boxes={}
for k in ('eat2025','pal2025','brd2024','ms'):
 p=(P.parent/'phase4/raw'/(k+'-layer2')) if k!='ms' else P.parent/'phase4/publish/ms-basins.geojson'
 gs=json.loads(p.read_text())['features'];env=[]
 for f in gs:
  g=ogr.CreateGeometryFromJson(json.dumps(f['geometry']));g.Transform(ct);env.append(g.GetEnvelope())
 w=min(z[0]for z in env);e=max(z[1]for z in env);ss=min(z[2]for z in env);n=max(z[3]for z in env);boxes[k]=[math.floor((w-330)/30)*30+15,math.floor((ss-330)/30)*30+15,math.ceil((e+330)/30)*30+15,math.ceil((n+330)/30)*30+15]
def one(k):
 box=boxes[k];pix=(box[2]-box[0])*(box[3]-box[1])/900
 # cap at 10M native 30m pixels, preserve missing rather than downsample.
 if pix>10_000_000:print(k,'extent cap; no request',pix,flush=True);return
 for tag in ('imperv','land'):
  v={'imperv':'Fractional-Impervious-Surface','land':'Land-Cover'}[tag]+'-Native_conus_year_data';t='2024-01-01T00:00:00.000Z'
  q=dict(service='WCS',version='1.0.0',request='GetCoverage',coverage='mrlc_'+v+':'+v,crs='EPSG:5070',bbox=','.join(map(str,box)),resx=30,resy=30,format='GeoTIFF',time=t+'/'+t)
  try:
   b,j=a.whole(R/(k+'-'+tag+'.tif'),'https://www.mrlc.gov/geoserver/ows?'+urlencode(q),35<<20);assert b[:4] in (b'II*\x00',b'MM\x00*');print(k,tag,len(b),flush=True)
  except Exception as e:print(k,tag,repr(e),flush=True)
with concurrent.futures.ThreadPoolExecutor(3)as t:list(t.map(one,boxes))
(R/'nlcd-boxes.json').write_text(json.dumps(boxes,indent=2)+'\n')
