"""Research sampler. Poll once; persist local receipt clock, hash, numerical slice and gauge sample versions."""
import argparse,csv,datetime as dt,hashlib,io,json,math,re,sqlite3,sys,tempfile
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request,urlopen
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from osgeo import gdal,osr
gdal.UseExceptions()
HERE=Path(__file__).resolve().parent
FFG='https://ftp-wpc.ncep.noaa.gov/workoff/ffg/'
USGS='https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/items?'
STATIONS={s['site']:s['q_series_id'] for s in json.loads((HERE/'stations.json').read_text())}
def now():return dt.datetime.now(dt.timezone.utc)
def stamp(t):return t.astimezone(dt.timezone.utc).isoformat(timespec='microseconds').replace('+00:00','Z')
def parse(t):return dt.datetime.fromisoformat(t.replace('Z','+00:00'))
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(b):return hashlib.sha256(b).hexdigest()
def get(url,cap):
    with urlopen(Request(url,headers={'User-Agent':'WPC-H9-silent-research/1','Cache-Control':'no-cache'}),timeout=35) as r:
        b=r.read(cap+1);seen=stamp(now())
        if len(b)>cap:raise ValueError('size cap exceeded')
        return b,dict(url=url,received_utc=seen,source_last_modified=r.headers.get('Last-Modified'),source_etag=r.headers.get('ETag'),sha256=sha(b),bytes=len(b))
def ffg():
    listing,ls=get(FFG,1500000);cut=parse(ls['received_utc']).strftime('%Y%m%d%H');names=[s for s in re.findall(r'href="(5kmffg_(\d{10})\.g2)"',listing.decode()) if s[1]<=cut]
    name,h=max(names); b,meta=get(FFG+name,25000000)
    snap=stamp(dt.datetime.strptime(h,'%Y%m%d%H').replace(tzinfo=dt.timezone.utc))
    off=0
    while off<len(b):
        n=int.from_bytes(b[off+8:off+16],'big')
        if b[off:off+4]!=b'GRIB' or b[off+7]!=2 or n<20 or off+n>len(b) or b[off+n-4:off+n]!=b'7777':raise ValueError('partial GRIB2')
        off+=n
    with tempfile.NamedTemporaryFile(suffix='.grib2') as f:
        f.write(b);f.flush();g=gdal.Open(f.name);s=g.GetSpatialRef();src=osr.SpatialReference();src.ImportFromEPSG(4326)
        src.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
        w,e,so,n=-90.85,-89.95,38.25,39.05
        transformer=osr.CoordinateTransformation(src,s)
        pts=transformer.TransformPoints([(x,y) for x in np.linspace(w,e,32) for y in [so,n]]+[(x,y) for x in [w,e] for y in np.linspace(so,n,32)])
        if s.IsGeographic() and g.GetGeoTransform()[0]>=0:pts=[(xx%360,yy,zz) for xx,yy,zz in pts]
        gt=g.GetGeoTransform();inv=gdal.InvGeoTransform(gt);pix=np.array([gdal.ApplyGeoTransform(inv,x,y) for x,y,_ in pts])
        x0,y0=np.floor(pix.min(0)).astype(int);x1,y1=np.ceil(pix.max(0)).astype(int);assert 0<=x0<x1<=g.RasterXSize and 0<=y0<y1<=g.RasterYSize
        fields={};refs=set();missing={};band_info={}
        for k in range(1,g.RasterCount+1):
            band=g.GetRasterBand(k);t=band.GetMetadata()
            if t.get('GRIB_ELEMENT')!='FFLDG' or t.get('GRIB_UNIT')!='[kg/(m^2)]' or t.get('GRIB_PDS_PDTN')!='8' or not re.search(r'\bSUBCENTER=(?:5\(|255\b)',t['GRIB_IDS']) or 'CENTER=7(US-NCEP)' not in t['GRIB_IDS']:raise ValueError('unrecognized FFG')
            p=list(map(int,t['GRIB_PDS_TEMPLATE_ASSEMBLED_VALUES'].split()));assert len(p)==29 and p[21]==p[25]==1
            d=p[26];ref=int(t['GRIB_REF_TIME']);end=int(t['GRIB_VALID_TIME']);assert int(t['GRIB_FORECAST_SECONDS'])==0 and end-ref==d*3600
            if d not in (1,3,6):continue
            assert d not in fields
            a=band.ReadAsArray(int(x0),int(y0),int(x1-x0),int(y1-y0)).astype('float32');nod=band.GetNoDataValue();a[(a==nod)|(a<=0)]=np.nan
            assert np.isfinite(a).any() and not np.isinf(a).any();fields[d]=a;missing[str(d)]=int(np.isnan(a).sum());refs.add(ref);band_info[str(d)]=stamp(dt.datetime.fromtimestamp(end,dt.timezone.utc))
        assert len(refs)==1 and sorted(fields)==[1,3,6]
        ref_time=stamp(dt.datetime.fromtimestamp(refs.pop(),dt.timezone.utc));assert ref_time<=snap
        x,y=gdal.ApplyGeoTransform(gt,int(x0),int(y0));geo=dict(wkt=s.ExportToWkt(),geotransform=[x,gt[1],gt[2],y,gt[4],gt[5]],native_window=[int(v) for v in (x0,y0,x1-x0,y1-y0)],units='mm',duration_hours=[1,3,6])
        file=io.BytesIO();np.savez_compressed(file,grid_json=canonical(geo),mm=np.stack([fields[d] for d in (1,3,6)]));crop=file.getvalue();g=None
    audit=dict(reference_utc=ref_time,snapshot_utc=snap,period_ends=band_info,missing_cells=missing,source=meta,listing=ls,crop_sha256=sha(crop),crop_bytes=len(crop),grid_shape=list(fields[1].shape))
    return [(name,b'FFG',meta['sha256'],meta['received_utc'],audit)],crop,{'source':meta,'listed_at':ls['received_utc']}
def gauges(anchor):
    end=anchor.replace(second=0,microsecond=0);start=end-dt.timedelta(hours=2)
    url=USGS+urlencode(dict(f='json',bbox='-90.59,38.40,-90.07,38.90',parameter_code='00060',datetime=stamp(start)+'/'+stamp(end),limit=10000))
    b,m=get(url,12000000);d=json.loads(b);assert d['numberReturned']==len(d['features']) and not any(l.get('rel')=='next' for l in d['links']);items=[]
    for f in d['features']:
        p=f['properties'];site=p['monitoring_location_id'].removeprefix('USGS-')
        if site not in STATIONS or p['time_series_id']!=STATIONS[site]:continue
        assert p['parameter_code']=='00060' and p['unit_of_measure']=='ft^3/s'
        t=stamp(parse(p['time']));assert start<=parse(t)<=end and parse(t)<=parse(m['received_utc'])
        payload={k:p[k] for k in ('time_series_id','statistic_id','value','unit_of_measure','qualifier','approval_status','last_modified','method_category')};payload.update(site=site,valid_utc=t)
        if payload['value'] is not None:assert math.isfinite(float(payload['value']))
        items.append((site+'/'+t,b'USGS',sha(canonical(payload).encode()),m['received_utc'],payload))
    if len({it[0] for it in items})!=len(items):raise ValueError('duplicate site/time')
    return items,None,dict(source=m,source_query_timestamp=d.get('timeStamp'),stations_with_samples=sorted({it[4]['site'] for it in items}),station_count=len(STATIONS))
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--state',required=True,type=Path);args=parser.parse_args();root=args.state;root.mkdir(exist_ok=True,parents=True)
    cropdir=root/'crops';cropdir.mkdir(exist_ok=True);db=sqlite3.connect(root/'ledger.sqlite3',timeout=60)
    db.executescript('CREATE TABLE IF NOT EXISTS versions (source TEXT, logical_key TEXT, version TEXT, first_utc TEXT, payload TEXT, PRIMARY KEY(source,logical_key,version)); CREATE TABLE IF NOT EXISTS polls (began_utc TEXT,source TEXT,details TEXT,PRIMARY KEY(began_utc,source));')
    anchor=now();out={};bad=False
    with ThreadPoolExecutor(max_workers=2) as pool:
        work={'ffg':pool.submit(ffg),'usgs':pool.submit(gauges,anchor)}
        for label,res in work.items():
            try:
                rows,crop,info=res.result()
                if crop:
                    cid=rows[0][4]['crop_sha256'];path=cropdir/(cid+'.npz')
                    if not path.exists():
                        with tempfile.NamedTemporaryFile(dir=cropdir,delete=False) as f:f.write(crop);temp=Path(f.name)
                        temp.replace(path)
                    if sha(path.read_bytes())!=cid:raise ValueError('crop checksum')
                added=0
                with db:
                    for key,source,ver,when,p in rows:
                        cur=db.execute('INSERT OR IGNORE INTO versions VALUES (?,?,?,?,?)',(source.decode(),key,ver,when,canonical(p)));added+=cur.rowcount
                    info.update(status='ok',records=len(rows),inserted=added)
                    if label=='usgs' and len(info['stations_with_samples'])!=len(STATIONS):info['status']='partial';bad=True
                    db.execute('INSERT INTO polls VALUES (?,?,?)',(stamp(anchor),label,canonical(info)))
                out[label]={k:info[k] for k in ('status','records','inserted')}
            except Exception as e:
                bad=True;detail=dict(status='error',error=str(e),ended_utc=stamp(now()))
                with db:db.execute('INSERT INTO polls VALUES (?,?,?)',(stamp(anchor),label,canonical(detail)))
                out[label]=detail
    print(canonical(dict(started_utc=stamp(anchor),poll=out)));db.close();return int(bad)
if __name__=='__main__':sys.exit(main())
