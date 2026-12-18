"""Spatial jurisdiction for the study rectangle from source-era NWS CWA and county polygons."""
import argparse,hashlib,json,zipfile
from pathlib import Path
from urllib.request import urlopen
from osgeo import ogr
p=Path(__file__).resolve().parent
B=(-81.15,34.90,-80.50,35.55);x,y,X,Y=B
g=ogr.CreateGeometryFromWkt(f'POLYGON (({x} {y},{x} {Y},{X} {Y},{X} {y},{x} {y}))')
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--cache',type=Path,required=True);args=ap.parse_args();cache=args.cache.resolve();cache.mkdir(parents=True,exist_ok=True);out={}
 for d,name,key in [('WSOM','w_18mr25','office'),('County','c_18mr25','county')]:
  url=f'https://www.weather.gov/source/gis/Shapefiles/{d}/{name}.zip';blob=cache/(name+'.zip')
  if not blob.exists():blob.write_bytes(urlopen(url,timeout=60).read())
  data=blob.read_bytes();shp=next(n for n in zipfile.ZipFile(blob).namelist() if n.lower().endswith('.shp'));ds=ogr.Open('/vsizip/'+str(blob)+'/'+shp);l=ds.GetLayer(0);ext={};l.SetSpatialFilterRect(*B)
  for f in l:
   q=f.GetGeometryRef();area=q.Intersection(g).Area();v=f.items();
   if area>0:
    info={k:v[k] for k in ['CWA','WFO','COUNTYNAME','FIPS','STATE','LON','LAT'] if k in v};ext[(v.get('CWA') or v.get('WFO') or '-')+(('_'+str(v.get('FIPS') or v.get('COUNTYNAME'))) if key=='county' else '')]=info
  out[key]=dict(url=url,sha256=hashlib.sha256(data).hexdigest(),records=ext)
 (p/'offices.json').write_text(json.dumps(out,indent=2)+'\n');print(out['office']['records'].keys(),out['county']['records'].keys())
if __name__=='__main__':main()
