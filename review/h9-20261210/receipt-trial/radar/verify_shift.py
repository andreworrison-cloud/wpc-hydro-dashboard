"""Numerical, retrospective MRMS MultiSensor six-hour Pass 2 verification. Never a live desk receipt."""
from __future__ import annotations
import argparse, gzip, io, json, os, sys, tempfile, urllib.error
from datetime import timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path
import numpy as np
from osgeo import gdal
from observe import METROS,ROOT,digest,now,request,stamp,tm
PRODUCT='MultiSensor_QPE_06H_Pass2'
P=Path(__file__).resolve().parent
def require(condition,reason):
    if not condition:raise ValueError(reason)
def validate(start,end):
    require(end-start==timedelta(hours=6) and end.minute==end.second==end.microsecond==0,'shift must be six complete hours, ending on the UTC hour')
def calc(vals,ws):
    require(np.isfinite(ws).all() and (ws>=0).all() and ws.shape==vals.shape and ws.sum()>0,'invalid or incompatible basin weights')
    good=np.isfinite(vals);frac=ws[good].sum(dtype='f8')/ws.sum(dtype='f8')
    if frac<.9:return float(frac),None
    return float(frac),float(np.average(vals[good].astype('f8')/25.4,weights=ws[good].astype('f8')))
def verify(start,end):
    validate(start,end);ts=now()
    key=f'CONUS/{PRODUCT}_00.00/{end:%Y%m%d}/MRMS_{PRODUCT}_00.00_{end:%Y%m%d-%H%M%S}.grib2.gz';url=ROOT+key
    meta=P.parent/'decision/weights.json';weights=P.parent/'decision/weights.npz';basins=json.loads(meta.read_text())
    require(set(basins)==set(METROS) and all(len(v['sites'])==10 for v in basins.values()),'need both frozen ten-basin cohorts')
    base=dict(status='unknown',use='independent retrospective six-hour verification product only; Pass 2 may include gauges and is not independent of all radar or gauge errors; never substitute for prospective desk receipts',product=PRODUCT,start_utc=stamp(start),end_utc=stamp(end),requested_utc=stamp(ts),source=url,units='inches',weights_sha256=digest(weights.read_bytes()),weights_meta_sha256=digest(meta.read_bytes()),eligible_area_fraction=.9,wet_basin_mark_in=.4,adequate_basins_for_metro=8)
    def missing(reason):
        base.update(reason=reason,finished_utc=stamp(now()),metros={k:{'total_basins':len(v['sites']),'eligible_basins':None,'wet_basin_count':None,'wet_result':'unknown','maximum_eligible_basin_mean_in':None,'basins':{x:{'coverage_fraction':None,'mean_in':None,'at_least_0_40_in':None} for x in v['sites']}} for k,v in basins.items()});return base
    if end>ts:return missing('window has not ended')
    try:
        raw,done,headers=request(url,32<<20);base.update(retrieved_utc=done,bytes=len(raw),payload_sha256=digest(raw),etag=headers.get('etag','').strip('"'),source_modified_utc=stamp(parsedate_to_datetime(headers['last-modified'])))
        require(len(raw)==int(headers.get('content-length',len(raw))),'short response')
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f:data=f.read((64<<20)+1)
        require(len(data)<=64<<20 and data[:4]==b'GRIB' and data[7]==2 and len(data)==int.from_bytes(data[8:16],'big') and data[-4:]==b'7777','short or oversized GRIB2')
        mem='/vsimem/h9_pass2_'+base['payload_sha256'];gdal.FileFromMemBuffer(mem,data);ds=band=None
        try:
            ds=gdal.Open(mem);band=ds.GetRasterBand(1);m=band.GetMetadata()
            require(ds.RasterCount==1 and (ds.RasterXSize,ds.RasterYSize)==(7000,3500) and np.allclose(ds.GetGeoTransform(),[-130,.01,0,55,0,-.01],rtol=0,atol=1e-6) and ds.GetSpatialRef().IsGeographic(),'unexpected native grid')
            require((m['GRIB_ELEMENT'],m['GRIB_UNIT'],m['GRIB_DISCIPLINE'])==(PRODUCT,'[mm]','209') and int(m['GRIB_VALID_TIME'])==end.timestamp() and int(m['GRIB_REF_TIME'])==end.timestamp() and '6-hour' in m['GRIB_COMMENT'] and m['GRIB_PDS_TEMPLATE_NUMBERS'].split()[:2]==['6','39'],'unexpected MRMS duration, product, units or report time')
            base['grib']={'dimensions':[ds.RasterXSize,ds.RasterYSize],'native_deg':0.01,'element':m['GRIB_ELEMENT'],'comment':m['GRIB_COMMENT'],'raw_units':m['GRIB_UNIT'],'valid_utc':stamp(end),'discipline_category_number':[209,6,39]}
            metros={}
            with np.load(weights,allow_pickle=False) as z:
                for name,(w,e,s,n) in METROS.items():
                    require(list((w,e,s,n))==basins[name]['edges_wesn'],'basin/crop mismatch')
                    v=band.ReadAsArray(round((w+130)*100),round((55-n)*100),round((e-w)*100),round((n-s)*100)).astype('f8');nd=band.GetNoDataValue()
                    if nd is not None:v[v==nd]=np.nan
                    v[(v<0)|~np.isfinite(v)]=np.nan
                    sites={}
                    for site in basins[name]['sites']:
                        k,mean=calc(v,z[site])
                        sites[site]={'coverage_fraction':round(k,8),'mean_in':round(mean,8) if mean is not None else None,'at_least_0_40_in':bool(mean>=.4) if mean is not None else None}
                    ok=[r for r in sites.values() if r['mean_in'] is not None];nwet=sum(r['at_least_0_40_in'] for r in ok);u=len(sites)-len(ok)
                    metros[name]=dict(total_basins=len(sites),eligible_basins=len(ok),unknown_basins=u,wet_basin_count=nwet,wet_basin_count_definition='among eligible basins only',wet_result=('unknown' if len(ok)<8 else 'qualifying_basin_present' if nwet else 'unknown' if u else 'all_below'),maximum_eligible_basin_mean_in=max((r['mean_in'] for r in ok),default=None),basins=sites)
        finally:band=ds=None;gdal.Unlink(mem)
        base.update(status='verified',finished_utc=stamp(now()),metros=metros);return base
    except (OSError,ValueError,KeyError,RuntimeError) as exc:return missing(f'{type(exc).__name__}: {str(exc)[:500]}')
def save(result,out):
    out.mkdir(exist_ok=True,parents=True);target=out/'pass2-shift.json'
    if target.exists():
        old=json.loads(target.read_text())
        require((old['start_utc'],old['end_utc'])==(result['start_utc'],result['end_utc']),'output directory belongs to another shift')
        if old['status']=='verified' and result['status']!='verified':return target
    with tempfile.NamedTemporaryFile('w',dir=out,delete=False) as f:
        f.write(json.dumps(result,indent=1,allow_nan=False)+'\n');f.flush();os.fsync(f.fileno());tmp=f.name
    os.replace(tmp,target);return target
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--start',required=True);p.add_argument('--end',required=True);p.add_argument('--out',required=True,type=Path);a=p.parse_args()
    if any(not s.endswith('Z') for s in [a.start,a.end]):p.error('use UTC timestamps ending Z')
    try:res=verify(tm(a.start),tm(a.end));f=save(res,a.out)
    except (ValueError,OSError) as e:p.error(str(e))
    print(json.dumps({'file':str(f),'attempt_status':res['status'],'reason':res.get('reason'),'recorded_status':json.loads(f.read_text())['status']}));sys.exit(0 if res['status']=='verified' else 2)
