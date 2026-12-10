"""Retrieve native numerical legacy 2019 NLCD imperviousness over Charlotte. Requires requests, GDAL/OGR."""
import argparse,hashlib,json,math
from pathlib import Path
from urllib.parse import urlencode
import numpy as np
import requests
from osgeo import gdal,ogr,osr
gdal.UseExceptions();ogr.UseExceptions();osr.UseExceptions();D=Path(__file__).resolve().parent

def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def srs(n):
 s=osr.SpatialReference();s.ImportFromEPSG(n);s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);return s
def get_raw(cache,old=None):
 # Sample four edges of the fixed radar bounds. Pad native WCS request outward to whole native pixels.
 W,E,S,N=-81.15,-80.50,34.90,35.55;tx=osr.CoordinateTransformation(srs(4326),srs(5070));pts=tx.TransformPoints([(a,b) for a in np.linspace(W,E,40) for b in (S,N)]+[(a,b) for b in np.linspace(S,N,40) for a in (W,E)]);xs,ys=zip(*[(a,b) for a,b,c in pts]);xs=(math.floor(min(xs))-90,math.ceil(max(xs))+90);ys=(math.floor(min(ys))-90,math.ceil(max(ys))+90)
 url='https://www.mrlc.gov/geoserver/ows?'+urlencode([('service','WCS'),('request','GetCoverage'),('version','2.0.1'),('coverageid','mrlc_download__NLCD_2019_Impervious_L48'),('format','image/tiff'),('subset','X(%s,%s)'%xs),('subset','Y(%s,%s)'%ys)]);p=cache/'NLCD_2019_Impervious_L48.tif';recp=cache/'static-source.json'
 if not p.exists():
  r=requests.get(url,timeout=(20,180));r.raise_for_status();assert r.content[:4] in (b'II*\x00',b'MM\x00*');p.write_bytes(r.content);recp.write_text(json.dumps(dict(url=url,sha256_raw=digest(p),bytes=len(r.content),last_modified=r.headers.get('Last-Modified'),etag=r.headers.get('ETag')),indent=2)+'\n')
 rec=json.loads(recp.read_text());assert url==rec['url'] and digest(p)==rec['sha256_raw'];ds=gdal.Open(str(p));assert ds.GetSpatialRef().GetAuthorityCode(None)=='5070' and abs(ds.GetGeoTransform()[1]-30)<.01 and abs(ds.GetGeoTransform()[5]+30)<.01 and ds.RasterCount==1
 if old:assert rec['sha256_raw']==old['sha256_raw'],'static raster source has changed'
 return p,rec
if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--cache',type=Path,required=True);args=ap.parse_args();args.cache.mkdir(parents=True,exist_ok=True);print(get_raw(args.cache))
