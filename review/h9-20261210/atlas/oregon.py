"""Pre-event desk check only. No replacement of source cycles or surveillance."""
from pathlib import Path
import csv,json,hashlib,sys
import numpy as np
from osgeo import ogr, osr, gdal
from opportunities import REFERENCE, CYCLE, H, HERE, wx_tables
from national import dump

REGION=(-123.85,45.23,-123.21,45.75)
SITES=['14301500','14302480']
NAMES=['Wilson River','Trask River']
BBOX='/vsimem'
def warp(src,step,extent):
    x,y,w,h=extent
    return gdal.Warp('',src,format='MEM',dstSRS='EPSG:5070',outputBounds=(x,y,x+step*w,y+step*h),
               width=w,height=h,outputType=gdal.GDT_Float32,dstNodata=-9999,errorThreshold=0,
               resampleAlg='near').ReadAsArray()

def catchment(geo,step,extent):
    x,y,w,h=extent
    out=gdal.GetDriverByName('MEM').Create('',w,h,1,gdal.GDT_Byte)
    out.SetGeoTransform((x,step,0,y+h*step,0,-step))
    dst=osr.SpatialReference()
    dst.ImportFromEPSG(5070)
    out.SetProjection(dst.ExportToWkt())
    layer=ogr.GetDriverByName('Memory').CreateDataSource('')
    poly=layer.CreateLayer('basins',srs=dst)
    for i,g in enumerate(geo):
        feat=ogr.Feature(poly.GetLayerDefn());feat.SetGeometry(g)
        poly.CreateFeature(feat);gdal.RasterizeLayer(out,[1],poly,burn_values=[1])
    return out.ReadAsArray().astype(bool)


def compile_data(src,ref):
    manifest=json.loads((HERE/'opportunities-sources.json').read_text())
    other=json.loads((HERE/'oregon-sources.json').read_text())
    def checked(f,h):
        assert hashlib.sha256(f.read_bytes()).hexdigest()==h
        return f
    def f(n):
        return checked(src/n,manifest[n]['sha256']) if n in manifest else checked(ref/n,other[n]['sha256'])
    def open_grid(n):
        return gdal.Open(str(f(n)))
    meta={a['properties']['id'][5:]:a for a in json.loads(f('tilla-sites.json').read_text())['features']}
    sample=json.loads(f('tilla.json').read_text())['features']
    gauges=[]
    for site in SITES+['14302900','14303200']:
        oid='USGS-'+site
        a=meta[site]
        info=a['properties']
        doc=json.loads(f(site+'.geojson').read_text())
        assert len(doc['features'])==1
        geom=doc['features'][0]['geometry']
        sf=ogr.CreateGeometryFromJson(json.dumps(geom))
        assert sf.IsValid()
        ll=osr.SpatialReference();ll.ImportFromEPSG(4326);ll.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
        dst=osr.SpatialReference();dst.ImportFromEPSG(5070)
        sf.AssignSpatialReference(ll)
        sf.TransformTo(dst)
        area=sf.Area()/2589988.110336
        obs=[v['properties'] for v in sample if v['properties']['monitoring_location_id']==oid]
        assert all(r['approval_status']=='Provisional' and r['parameter_code']=='00060'
                   and r['unit_of_measure']=='ft^3/s' and r['statistic_id']=='00011' for r in obs)
        last=max(obs,key=lambda r:r['time'])
        ok=5<=info['drainage_area']<=200 and abs(area/info['drainage_area']-1)<=.2
        assert ok==(site in SITES)
        gauges.append(dict(site=site,name=info['monitoring_location_name'],area=info['drainage_area'],
          polygon_area=round(area,3),eligible=ok,records=len(obs),last=last['time'],q=float(last['value']),
          status=last['approval_status'],source_updated=last['last_modified'],point=a['geometry']['coordinates'],
          geometry=geom if ok else None))
    def crop(ds,j,assert_valid,code):
        m=ds.GetRasterBand(j).GetMetadata()
        assert int(m['GRIB_VALID_TIME'])==assert_valid and m['GRIB_ELEMENT']==code
        if code not in ('FFLDG','SPoRT'):
            assert int(m['GRIB_REF_TIME'])==(CYCLE if code=='APCP06' else REFERENCE)
        j_band=j
        w,s,e,n=REGION
        # Project the entire surrounding rectangle, not just its NW and SE corners:
        # the native grids are rotated relative to geographic north.
        native=ds.GetSpatialRef()
        ll=native.CloneGeogCS();ll.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
        xy=osr.CoordinateTransformation(ll,native)
        inv=gdal.InvGeoTransform(ds.GetGeoTransform())
        corners=[gdal.ApplyGeoTransform(inv,*xy.TransformPoint(lon,lat)[:2])
                 for lon in np.linspace(w,e,10) for lat in np.linspace(s,n,10)]
        i,j=np.floor(np.min(corners,axis=0)).astype(int)-3
        a,b=np.ceil(np.max(corners,axis=0)).astype(int)+3
        assert i>=0 and j>=0 and a<=ds.RasterXSize and b<=ds.RasterYSize
        return gdal.Translate('',ds,format='MEM',bandList=[j_band],srcWin=list(map(int,[i,j,a-i,b-j])))
    end=CYCLE+12*H
    data={}
    for name,k,elm,t in [('p06m_2026121800f012.grb','wpc','APCP06',1),('paired-qpf.bin','ndfd','QPF',2),
                      ('iceaccum.bin','ice','IceAccum',2),('snow.bin','snow','SnowAmt',2)]:
        ds=open_grid(name)
        data[k]=crop(ds,t,end,elm)
    phase=open_grid('wx.bin')
    tables=list(wx_tables(f('wx.bin')))
    for hour in range(6,13):
        j=hour-1
        ds=crop(phase,j,CYCLE+hour*H,'Wx')
        vals=ds.ReadAsArray()
        codes=[{g.split(':')[1] for g in s.split('^')} for s in tables[j-1]]
        def code(g):
            if g-{'<NoWx>','F','R','RW','L','T','K','BD'}:return -1
            return int(bool({'R','RW','L'}&g))
        lut=np.array([code(g) for g in codes]+[-1],np.int16)
        use=(vals>=0)&(vals<len(lut)-1)
        state=lut[np.where(use,vals,-1).astype(int)]
        out=gdal.GetDriverByName('MEM').Create('',ds.RasterXSize,ds.RasterYSize,1,gdal.GDT_Int16)
        out.SetGeoTransform(ds.GetGeoTransform())
        out.SetProjection(ds.GetProjection())
        out.GetRasterBand(1).WriteArray(state)
        data['wx'+str(hour)]=out
    ds=open_grid('ffg.g2')
    for j in range(1,ds.RasterCount+1):
        b=ds.GetRasterBand(j)
        m=b.GetMetadata()
        info=list(map(int,m['GRIB_PDS_TEMPLATE_ASSEMBLED_VALUES'].split()))
        assert m['GRIB_ELEMENT']=='FFLDG' and m['GRIB_UNIT']=='[kg/(m^2)]'
        assert int(m['GRIB_REF_TIME'])==CYCLE and m['GRIB_PDS_PDTN']=='8'
        if info[25:27]==[1,6]:
            assert 'ffg' not in data and int(m['GRIB_FORECAST_SECONDS'])==0
            data['ffg']=crop(ds,j,CYCLE+6*H,'FFLDG')
    for item in json.loads((HERE/'snapshot.json').read_text())['sources'][:3]:
        name=item['name']
        source=checked(ref/(name+'.tif'),item['hash'])
        data[name]=gdal.Open(str(source))
    return gauges,data

def summarize(stations,fields,step):
    result=[]
    polygons=[]
    for r in stations:
        if not r['eligible']:continue
        g=ogr.CreateGeometryFromJson(json.dumps(r['geometry']))
        s=osr.SpatialReference();s.ImportFromEPSG(4326);s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
        t=osr.SpatialReference();t.ImportFromEPSG(5070)
        g.AssignSpatialReference(s);g.TransformTo(t)
        polygons.append(g)
        w,e,b,n=g.GetEnvelope()
        win=(w-step,b-step,int(np.ceil((e-w)/step))+2,int(np.ceil((n-b)/step))+2)
        ok=catchment([g],step,win)
        assert abs(ok.sum()*step*step/g.Area()-1)<.002
        a={k:warp(v,step,win)[ok] for k,v in fields.items()}
        phase=np.stack([a['wx'+str(i)] for i in range(6,13)])
        liquid=(phase.min(axis=0)>=0)&(phase.max(axis=0)==1)&(a['ice']==0)&(a['snow']==0)
        valid={k:(np.isfinite(v)&(v!=-9999)&(v!=9999)) for k,v in a.items()}
        qmask=valid['wpc']&valid['ndfd']&(a['wpc']>=0)&(a['ndfd']>=0)
        fmask=valid['ffg']&(a['ffg']>0)
        common=liquid&qmask&fmask
        def avg(z,mask):return round(float(z[mask].mean(dtype='f8')),5) if mask.mean()>=.9 else None
        item=dict(site=r['site'],rsm=avg(a['current'],valid['current']),
                  day=avg(a['current']-a['prior'],valid['current']&valid['prior']),
                  week=avg(a['deepchange'],valid['deepchange']),
                  soil_pct=round(100*(valid['current']&valid['prior']&valid['deepchange']).mean(),3),
                  wsp=avg(a['wpc']/25.4,qmask),nsp=avg(a['ndfd']/25.4,qmask),
                  qpf_pct=round(100*qmask.mean(),3),liquid_pct=round(100*liquid.mean(),3),
                  guidance_pct=round(100*fmask.mean(),3),shared_pct=round(100*common.mean(),3))
        for k in ('wpc','ndfd','ffg'):
            item[k]=avg(a[k]/25.4,common)
            if k!='ffg':item[k+'_difference']=avg((a[k]-a['ffg'])/25.4,common)
        result.append(item)
    assert len(polygons)==2 and polygons[0].Intersection(polygons[1]).Area()<1e-5
    return result


if __name__=='__main__':
    src,ref,out=map(Path,sys.argv[1:])
    gauges,grids=compile_data(src,ref)
    values=summarize(gauges,grids,50)
    audit=summarize(gauges,grids,100)
    print(values,audit)
    dump(out/'oregon.json',dict(stations=gauges[:2],stats=values))
    dump(HERE/'oregon-audit.json',dict(stations=[{k:v for k,v in a.items() if k!='geometry'} for a in gauges],
         value_50m=values,check_100m=audit))
