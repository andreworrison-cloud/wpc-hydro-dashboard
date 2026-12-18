"""H9 exploratory case search. Compare fixed six-hour windows; never select a live trial.
Run /usr/bin/python3 opportunities.py SOURCE_DIRECTORY DEST_DIRECTORY.
Inputs are the exact, hash-pinned pre-window downloads. No network or side effects.
"""
import csv, hashlib, json, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from osgeo import gdal, ogr, osr
from national import ABBR, dump, geo

HERE=Path(__file__).resolve().parent
UTC=timezone.utc
CYCLE=int(datetime(2026,12,18,tzinfo=UTC).timestamp())
REFERENCE=CYCLE+5400
H=3600
def iso(t): return datetime.fromtimestamp(t,UTC).isoformat().replace('+00:00','Z')


def wx_tables(src):
    """Section 2: one group, 7-bit simple packing of null-terminated ASCII keys."""
    data=src.read_bytes()
    pos=0
    while (pos:=data.find(b'GRIB',pos))!=-1:
        assert data[pos+7]==2
        end=pos+int.from_bytes(data[pos+8:pos+16],'big')
        assert data[end-4:end]==b'7777'
        s=pos+16
        assert data[s+4]==1
        s+=int.from_bytes(data[s:s+4],'big')
        assert data[s+4:s+8].hex()=='02010001' and data[s+12:s+20].hex()=='0000000000000701'
        n=int.from_bytes(data[s+8:s+12],'big')
        raw=data[s+20:s+int.from_bytes(data[s:s+4],'big')]
        assert (n*7+7)//8==len(raw)
        bits=np.unpackbits(np.frombuffer(raw,np.uint8))[:n*7].reshape(n,7)
        decoded=np.packbits(np.pad(bits,((0,0),(1,0))),axis=1).tobytes().decode('ascii')
        assert decoded.endswith('\0')
        yield decoded[:-1].split('\0')
        pos=end


def land(ds,src):
    crs=ds.GetSpatialRef()
    geo_crs=crs.CloneGeogCS()
    geo_crs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    trans=osr.CoordinateTransformation(geo_crs,crs)
    data=ogr.GetDriverByName('Memory').CreateDataSource('')
    layer=data.CreateLayer('land',srs=crs)
    county={}
    for f in json.loads(src.read_text())['features']:
        props=f['properties']
        state=ABBR.get(props['STATE'])
        if not state: continue
        shape=geo(f['geometry'])
        shape.Transform(trans)
        ft=ogr.Feature(layer.GetLayerDefn())
        ft.SetGeometry(shape)
        layer.CreateFeature(ft)
        county[ft.GetFID()]=(props['NAME'],state)
    mem=gdal.GetDriverByName('MEM').Create('',ds.RasterXSize,ds.RasterYSize,1,gdal.GDT_Byte)
    mem.SetProjection(ds.GetProjection())
    mem.SetGeoTransform(ds.GetGeoTransform())
    gdal.RasterizeLayer(mem,[1],layer,burn_values=[1])
    return mem.ReadAsArray()>0,county,data,osr.CoordinateTransformation(crs,geo_crs)


def box(x): # 3×3 pattern at 5 native Lambert cells spacing
    return np.stack([
        x[i:i+5*274:5,j:j+5*427:5] for i in [0,5,10] for j in [0,5,10]])


def find_county(x,y,data,names):
    layer=data.GetLayer()
    p=ogr.Geometry(ogr.wkbPoint)
    p.AddPoint_2D(x,y)
    layer.SetSpatialFilter(p)
    for f in layer:
        if f.GetGeometryRef().Intersects(p):
            return names[f.GetFID()]
    raise ValueError((x,y))

def run(src,dest):
    manifest=json.loads((HERE/'opportunities-sources.json').read_text())
    def file(name):
        f=src/name
        assert hashlib.sha256(f.read_bytes()).hexdigest()==manifest[name]['sha256']
        return f
    source=file('paired-qpf.bin')
    base=gdal.Open(str(source))
    grid=base.GetGeoTransform()
    assert (base.RasterYSize,base.RasterXSize)==(1377,2145)
    landmask,names,data,inv=land(base,file('counties.json'))
    footprint=box(landmask)
    def read(name,element):
        ds=gdal.Open(str(file(name)))
        nominal=CYCLE if element=='APCP06' else REFERENCE
        assert ds.GetProjection()==base.GetProjection() and ds.RasterXSize==2145
        g=ds.GetGeoTransform()
        offset=round((grid[3]-g[3])/g[5])
        assert offset==(220 if element=='APCP06' else 0)
        assert ds.RasterYSize==1377+offset
        assert abs(g[3]+offset*g[5]-grid[3])<4 and abs(g[5]-grid[5])<.002
        assert abs(g[0]-grid[0])<1 and abs(g[1]-grid[1])<.002 and g[2]==g[4]==0
        results={}
        for j in range(1,ds.RasterCount+1):
            band=ds.GetRasterBand(j)
            m=band.GetMetadata()
            assert m['GRIB_ELEMENT']==element and int(m['GRIB_REF_TIME'])==nominal
            if element!='Wx':
                tmpl=list(map(int,m['GRIB_PDS_TEMPLATE_ASSEMBLED_VALUES'].split()))
                assert m['GRIB_PDS_PDTN']=='8' and tmpl[21]==1 and tmpl[23]==1 and tmpl[25:27]==[1,6]
                if element in ('QPF','APCP06'):assert m['GRIB_UNIT']=='[kg/(m^2)]'
            t=int(m['GRIB_VALID_TIME'])
            assert t not in results
            # Only keep the 12.7 km lattice nodes. Use the native values, no smoothing.
            a=band.ReadAsArray(0,offset,2145,1377)[::5,::5].copy()
            a[(a==band.GetNoDataValue())|(a<0)|(a>9000)]=np.nan
            results[t]=np.stack([a[i:i+274,j:j+427] for i in range(3) for j in range(3)])
        return results
    q=read('paired-qpf.bin','QPF')
    snow=read('snow.bin','SnowAmt')
    ice=read('iceaccum.bin','IceAccum')
    w=read('wx.bin','Wx')
    tables=list(wx_tables(src/'wx.bin'))
    assert len(tables)==len(w)
    for t,table in zip(w,tables):
        a=w[t]
        ok=np.isfinite(a)
        assert np.equal(a[ok],np.rint(a[ok])).all() and a[ok].max()<len(table)
        groups=[{g.split(':')[1] for g in s.split('^')} for s in table]
        # Unrecognized or wintry code anywhere at a point vetoes its liquid classification.
        rain={'R','RW','L'}
        allowed={'<NoWx>','T','F','K','BD'}|rain
        state=np.array([(int(bool(g&rain)) if g<=allowed else -1) for g in groups]+[-1],dtype=np.int8)
        w[t]=state[np.where(ok,a,-1).astype(int)]
    rows=[];windows=[]
    for lead in range(12,73,6):
        end=CYCLE+lead*H
        start=end-6*H
        assert all(datetime.fromisoformat(d['received'].replace('Z','+00:00')).timestamp()<=start-3*H for d in manifest.values())
        f='p06m_2026121800f%03d.grb'%lead
        wp=read(f,'APCP06')
        assert list(wp)==[end]
        a,b=wp[end]/25.4,q[end]/25.4
        stamps=[t for t in w if start<=t<=end]
        complete=stamps==list(range(start,end+1,H))
        if not complete:
            windows.append(dict(start=iso(start),end=iso(end),status='incomplete hourly phase',covered=None,both=None,liquid=None))
            continue
        flags=np.stack([w[t] for t in stamps])
        eligible=np.isfinite(a)&np.isfinite(b)&footprint
        coverage=eligible.all(axis=0)
        liquid=(flags.min(axis=0)>=0)&(flags.max(axis=0)==1)&(snow[end]==0)&(ice[end]==0)
        both=(a>=.4)&(b>=.4)
        good=both&liquid
        count=good.sum(axis=0)
        candidates=coverage&(count>=5)&good[4]
        windows.append(dict(start=iso(start),end=iso(end),status='complete hourly phase',covered=int(coverage.sum()),
                   both=int((coverage&(both.sum(axis=0)>=5)&both[4]).sum()),liquid=int(candidates.sum())))
        # Rank by the median of pointwise lesser amounts (including sub-threshold points), then y,x.
        # At most five separated examples per window; no significance attached to this ordering.
        iy,ix=np.where(candidates)
        ranking=np.median(np.minimum(a[:,iy,ix],b[:,iy,ix]),axis=0)
        keep=[]
        for k in np.argsort(-ranking,kind='stable'):
            i,j=int(iy[k]),int(ix[k])
            if any((i-m)**2+(j-n)**2 < 12**2 for m,n in keep): continue
            keep.append((i,j))
            x,y=gdal.ApplyGeoTransform(grid,5*(j+1)+.5,5*(i+1)+.5)
            lon,lat,_=inv.TransformPoint(x,y)
            name,state=find_county(x,y,data,names)
            assert good[4,i,j]
            rows.append(dict(start=iso(start),end=iso(end),county=name,state=state,lat=round(lat,5),lon=round(lon,5),
                      hits=int(count[i,j]),wpc=round(float(np.median(a[:,i,j])),4),ndfd=round(float(np.median(b[:,i,j])),4),
                      matched_median=round(float(ranking[k]),4),grid_row=5*(i+1),grid_col=5*(j+1),
                      coords=[[round(v,6) for v in inv.TransformPoint(*gdal.ApplyGeoTransform(grid,5*(j+z%3)+.5,5*(i+z//3)+.5))[:2]] for z in range(9)],
                      points=[[round(float(a[z,i,j]),4),round(float(b[z,i,j]),4),bool(liquid[z,i,j])] for z in range(9)]))
            if len(keep)==5:break
    assert len(windows)==11
    dump(dest/'search.json',dict(windows=windows,examples=rows))
    for tag,records in [('opportunities',rows),('coverage',windows)]:
        with (HERE/(tag+'.csv')).open('w') as f:
            writer=csv.DictWriter(f,fieldnames=[k for k in records[0] if k not in ('points','coords')],extrasaction='ignore',lineterminator='\n')
            writer.writeheader();writer.writerows(records)
    print('Complete and screened:',sum(w['covered'] is not None for w in windows),len(rows))

if __name__=='__main__':
    run(Path(sys.argv[1]), Path(sys.argv[2]))
