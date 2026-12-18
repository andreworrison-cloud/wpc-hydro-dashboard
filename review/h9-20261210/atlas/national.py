"""Build the dated map from numeric grids. /usr/bin/python3 with GDAL, Pillow, NumPy."""
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen
import argparse
import numpy as np
from osgeo import gdal, ogr, osr
from PIL import Image

gdal.UseExceptions()
HERE = Path(__file__).resolve().parent
DATA = json.loads((HERE/'snapshot.json').read_text())
W, H = 2680, 1710
# Albers equal area, spherical. Browser uses the same forward/inverse transform.
R = 6371000
PROJ = '+proj=aea +lat_1=29.5 +lat_2=45.5 +lat_0=37.5 +lon_0=-96 +R=6371000 +units=m +no_defs'
BOUNDS = (-2520000,-1460000,2572000,1789000)
ABBR = dict(zip('01 04 05 06 08 09 10 11 12 13 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 41 42 44 45 46 47 48 49 50 51 53 54 55 56'.split(),
                'AL AZ AR CA CO CT DE DC FL GA ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY'.split()))


def sources(cache):
    cache.mkdir(parents=True,exist_ok=True)
    for item in DATA['sources']:
        key = item['name']
        path = cache/(key+('.json' if key in ['counties','rivers'] else '.tif'))
        if not path.is_file():
            with urlopen(Request(item['stored'], headers={'User-Agent':'H9-Archive-Review/1'}), timeout=55) as stream:
                body = stream.read()
            if hashlib.sha256(body).hexdigest()!=item['hash']:
                raise ValueError('source changed: '+key)
            path.write_bytes(body)
        if hashlib.sha256(path.read_bytes()).hexdigest()!=item['hash']:
            raise ValueError('cache mismatch: '+key)
        yield key,path


def geo(s):
    return ogr.CreateGeometryFromJson(json.dumps(s))


def pack(g):
    g=g.GetLinearGeometry()
    geom = json.loads(g.ExportToJson())
    def pts(coords):
        if isinstance(coords[0], (float,int)):
            return [round(c,5) for c in coords[:2]]
        return [pts(seq) for seq in coords]
    return [geom['type'],pts(geom['coordinates'])]


def vectors(src,out):
    states={}
    counties=[]
    for f in json.loads(src['counties'].read_text())['features']:
        p=f['properties']
        state=ABBR.get(p['STATE'])
        if state is None:
            continue
        geom=geo(f['geometry'])
        if not geom.IsValid(): geom=geom.Buffer(0)
        poly=states.setdefault(state,ogr.Geometry(ogr.wkbMultiPolygon))
        if geom.GetGeometryName()=='POLYGON':
            poly.AddGeometry(geom)
        else:
            for part in geom: poly.AddGeometry(part)
        counties.append([state,p['NAME'],*pack(geom.SimplifyPreserveTopology(.009))])
    outlines=[]
    for state,allparts in sorted(states.items()):
        shape=allparts.UnionCascaded()
        outlines.append([state,*pack(shape.SimplifyPreserveTopology(.004))])
    rivers=[]
    for f in json.loads(src['rivers'].read_text())['features']:
        g=geo(f['geometry'])
        w,e,s,n=g.GetEnvelope()
        if w > -65 or e < -126 or s > 51 or n < 23: continue
        if f['properties']['scalerank']<=7:
            rivers.append([f['properties']['name'],*pack(g.Simplify(.004))])
    if len(outlines)!=49: raise ValueError(len(outlines))
    dump(out/'boundaries.json',dict(states=outlines,counties=counties,rivers=rivers))
    print(len(outlines),len(counties),len(rivers))


def dump(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n')

def numeric(src,out):
    a={}
    for name in ('prior','current','deepchange'):
        ds=gdal.Open(str(src[name]))
        z=ds.ReadAsArray().astype('f8')
        assert z.shape==(929,1929) and np.allclose(ds.GetGeoTransform(),[-124.94,.03,0,52.93,0,-.03])
        assert ds.GetSpatialRef().GetAuthorityCode(None)=='4326'
        z[(z==9999)|~np.isfinite(z)]=np.nan
        hi=np.nanmax(z)
        assert np.nanmin(z)>=(-100 if name=='deepchange' else 0) and hi<=100.00001
        a[name]=np.minimum(100,z)
    fields=[a['current'],a['current']-a['prior'],a['deepchange']]
    # Missing markers 255 per channel; neither omitted cells nor unknown values are zero.
    native=[]
    planes=[]
    stats=[]
    for i,z in enumerate(fields):
        source=np.rint(z*2)+(127 if i else 0)
        assert np.nanmin(source)>=0 and np.nanmax(source)<=254
        native.append(np.where(np.isfinite(z),source,255).astype(np.uint8))
        mem=gdal.GetDriverByName('MEM').Create('',1929,929,1,gdal.GDT_Float32)
        mem.SetProjection(ds.GetProjection())
        mem.SetGeoTransform(ds.GetGeoTransform())
        band=mem.GetRasterBand(1)
        band.SetNoDataValue(-9999)
        band.WriteArray(np.nan_to_num(z,nan=-9999).astype('f4'))
        field=gdal.Warp('',mem,format='MEM',dstSRS=PROJ,outputBounds=BOUNDS,width=W,height=H,
                        resampleAlg='near',dstNodata=-9999,errorThreshold=0).ReadAsArray()
        # 0.5 percentage points; changes use signed integers with a +127 offset.
        v=np.rint(field*2)+(127 if i else 0)
        good=field!=-9999
        if v[good].min()<0 or v[good].max()>254:
            raise ValueError('encoding range exceeded')
        planes.append(np.where(good,v,255).astype(np.uint8))
        stats.append(dict(valid_cells=int(np.isfinite(z).sum()),native_min=float(np.nanmin(z)),
                          native_max=float(np.nanmax(z)),displayed=int(good.sum())))
    print(stats)
    Image.fromarray(np.stack(native,axis=-1)).save(out/'native.png',compress_level=9)
    Image.fromarray(np.stack(planes,axis=-1)).save(out/'soil.png',compress_level=9)
    dump(out/'meta.json',dict(valid=DATA['valid'],bounds=BOUNDS,projection=PROJ,width=W,height=H,
                              native_cell_deg=.03,revision=DATA['revision'],channels=stats))


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('cache',type=Path)
    ap.add_argument('output',type=Path)
    opts=ap.parse_args()
    opts.output.mkdir(exist_ok=True,parents=True)
    src=dict(sources(opts.cache))
    numeric(src,opts.output)
    vectors(src,opts.output)
