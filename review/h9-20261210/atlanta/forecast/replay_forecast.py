"""Atlanta numerical desk replay; run from package folder, Python GDAL/NumPy/pyproj.
Writes only compact case output here; original source records cached in ../cache/raw.
"""
import argparse,csv,datetime as dt, hashlib,json,math,time
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.request import Request,urlopen
from osgeo import gdal
import numpy as np
from pyproj import Transformer
gdal.UseExceptions()
ROOT=Path(__file__).resolve().parent
O=ROOT; C=ROOT.parent/'cache/raw'; C.mkdir(exist_ok=True,parents=True)
UTC=dt.timezone.utc
def utc(h):return dt.datetime(2026,12,4,h,tzinfo=UTC)
def z(t):return t.isoformat().replace('+00:00','Z')
def sha(b):return hashlib.sha256(b).hexdigest()
def get(p,u,rg=None):
    side=p.with_suffix(p.suffix+'.json')
    if side.exists() and p.exists():
        j=json.loads(side.read_text())
        if j['url']==u and j['range']==rg and sha(p.read_bytes())==j['sha256']:return j
    for i in range(3):
        try:
            with urlopen(Request(u,headers={'Range':'bytes=%d-%d'%tuple(rg)} if rg else {}),timeout=40) as r:
                b=r.read(5000001);assert len(b)<=5000000 and (rg is None or (r.status==206 and r.headers['Content-Range'].startswith('bytes %d-%d/'%tuple(rg)) and len(b)==rg[1]-rg[0]+1))
                lm=parsedate_to_datetime(r.headers['Last-Modified']) if r.headers.get('Last-Modified') else None
            j=dict(url=u,range=rg,bytes=len(b),sha256=sha(b),last_modified=z(lm) if lm else None)
            p.write_bytes(b);side.write_text(json.dumps(j));return j
        except Exception:
            if i==2:raise
            time.sleep(i+1)
BASE='https://raw.githubusercontent.com/andreworrison-cloud/wpc-hydro-dashboard/'
ARCH={
12:('b78b233ec542b2c9f3f408ad4e75c787610d2788','2026120413-6225625c01834c65b7f3c30fab8ebe1f0e82e5a7c68b339270e998bccdac042c-rfc-ffg-ingest-v0.2-mercator'),
15:('6f7f141eba668f5b35a525420e01f010590672db','2026120416-9a774408fad5894f19e8c6ae9cbe4847152305c7bb7f90e9b0120b2dc85c3afc-rfc-ffg-ingest-v0.2-mercator')}
MODEL='https://noaa-hrrr-bdp-pds.s3.amazonaws.com/hrrr.20261204/conus/'
def gt_info(ds):
    proj=ds.GetProjection()
    return (ds.RasterXSize,ds.RasterYSize,ds.GetGeoTransform(),proj)
def readwin(b,window=None):
    a=b.ReadAsArray(*window) if window else b.ReadAsArray()
    a=a.astype('float64');a[a==b.GetNoDataValue()]=np.nan;return a
def one(cycle,sites):
    decision=utc(cycle+1)+dt.timedelta(minutes=55)
    def before(t):return t and dt.datetime.fromisoformat(t)<=decision
    root=C/f'{cycle:02d}';root.mkdir(exist_ok=True)
    commit,gen=ARCH[cycle];fm=get(root/'generation.json',BASE+commit+'/public/generations/'+gen+'/generation.json');manifest=json.loads((root/'generation.json').read_text())
    fmeta=get(root/'ffg.g2',BASE+commit+'/science/generations/'+gen+'/source.g2')
    assert fmeta['sha256']==manifest['source_sha256'] and before(manifest['retrieved_at']) and before(manifest['http_modified_time'])
    assert dt.datetime.fromisoformat(manifest['snapshot_time'])==utc(cycle+1) and dt.datetime.fromisoformat(manifest['reference_time'])==utc(12)
    f=gdal.Open(str(root/'ffg.g2'));fts={}
    for i in range(1,f.RasterCount+1):
        b=f.GetRasterBand(i);m=b.GetMetadata();p=list(map(int,m['GRIB_PDS_TEMPLATE_ASSEMBLED_VALUES'].split()));d=p[26]
        assert p[21]==p[25]==1 and m['GRIB_ELEMENT']=='FFLDG' and m['GRIB_UNIT']=='[kg/(m^2)]' and int(m['GRIB_REF_TIME'])==utc(12).timestamp() and int(m['GRIB_VALID_TIME'])==utc(12).timestamp()+d*3600 and d not in fts
        fts[d]=readwin(b)
    assert set(fts)=={1,3,6}
    windows=[(17,18),(18,19),(19,20),(17,20),(14,20) if cycle==12 else (17,23)]
    hours=range(min(a for a,b in windows)-cycle,max(b for a,b in windows)-cycle+1); stamp=utc(cycle).strftime('%Y%m%d%H')
    def fetch(h):
        stem=f'hrrr.t{cycle:02d}z.wrfsfcf{h:02d}.grib2';u=MODEL+stem;i=get(root/(stem+'.idx'),u+'.idx');idx=(root/(stem+'.idx')).read_text().splitlines();assert before(i['last_modified'])
        vals={}
        for var in (['LAND'] if h==hours[0] else ['APCP'])+['CRAIN','CSNOW','CICEP','CFRZR']:
            st=f'{h-1}-{h} hour acc fcst' if var=='APCP' else f'{h} hour fcst'
            selected=[i for i,line in enumerate(idx) if f':d={stamp}:{var}:surface:{st}:' in line];assert len(selected)==1
            k=selected[0];rg=[int(idx[k].split(':')[1]),int(idx[k+1].split(':')[1])-1];p=root/f'{h:02}-{var}.grb2'
            rr=get(p,u+f'?range_start={rg[0]}',rg); assert before(rr['last_modified'])
            ds=gdal.Open(str(p));bb=ds.GetRasterBand(1);m=bb.GetMetadata()
            assert ds.RasterCount==1 and m['GRIB_SHORT_NAME']=='0-SFC' and int(m['GRIB_REF_TIME'])==utc(cycle).timestamp() and int(m['GRIB_VALID_TIME'])==utc(cycle+h).timestamp()
            if var=='APCP':
                ps=list(map(int,m['GRIB_PDS_TEMPLATE_ASSEMBLED_VALUES'].split()))
                assert m['GRIB_ELEMENT'] in ('APCP','APCP01') and m['GRIB_UNIT']=='[kg/(m^2)]' and ps[23]==1 and ps[25:27]==[1,1] and int(m['GRIB_FORECAST_SECONDS'])==(h-1)*3600
            else: assert m['GRIB_ELEMENT']==var and int(m['GRIB_FORECAST_SECONDS'])==h*3600
            vals[var]=(p,dict(index_line=idx[k],**rr))
        return h,vals,i
    with ThreadPoolExecutor(max_workers=6) as ex:records={h:(d,i) for h,d,i in ex.map(fetch,hours)}
    hr=gdal.Open(str(records[hours[0]][0]['LAND'][0])); proj=hr.GetProjection();gt=hr.GetGeoTransform()
    tx=Transformer.from_crs('EPSG:4326',proj,always_xy=True);inv=Transformer.from_crs(proj,'EPSG:4326',always_xy=True)
    def rc(lon,lat):
        x,y=tx.transform(lon,lat); return (math.floor((y-gt[3])/gt[5]),math.floor((x-gt[0])/gt[1]))
    ij=[rc(x,y) for x in (-84.87,-83.80) for y in (33.39,34.44)]; r0,r1=min(i for i,j in ij),max(i for i,j in ij)+1;c0,c1=min(j for i,j in ij),max(j for i,j in ij)+1
    window=(c0,r0,c1-c0,r1-r0); xx,yy=np.meshgrid(gt[0]+(np.arange(c0,c1)+.5)*gt[1],gt[3]+(np.arange(r0,r1)+.5)*gt[5]);lon,lat=inv.transform(xx,yy)
    ft=Transformer.from_crs(proj,f.GetProjection(),always_xy=True); fx,fy=ft.transform(xx,yy);fg=f.GetGeoTransform();fr=np.floor((fy-fg[3])/fg[5]).astype(int);fc=np.floor((fx-fg[0])/fg[1]).astype(int)
    assert fr.min()>=0 and fr.max()<f.RasterYSize and fc.min()>=0 and fc.max()<f.RasterXSize
    assert fg[2]==fg[4]==gt[2]==gt[4]==0
    def a(h,v):
        ds=gdal.Open(str(records[h][0][v][0]));assert gt_info(ds)==gt_info(hr);return readwin(ds.GetRasterBand(1),window)
    land=a(hours[0],'LAND')==1;hdata={}
    for h in hours:
        phase=[a(h,k) for k in ('CRAIN','CSNOW','CICEP','CFRZR')];assert all(np.isin(v[np.isfinite(v)],[0,1]).all() for v in phase)
        hdata[h]=(a(h,'APCP') if h>hours[0] else None,phase[0]==1,~np.isfinite(phase[0])|np.logical_or.reduce([v!=0 for v in phase[1:]]))
    fields={'lon':lon,'lat':lat};rows=[];summary={}
    for start,end in windows:
        d=end-start;hs=list(range(start-cycle+1,end-cycle+1));q=np.zeros(land.shape);eligible=land.copy()
        for h in hs:
            rain,cr,bad=hdata[h];_,prev,prevbad=hdata[h-1];assert np.nanmin(rain)>=0
            q+=rain;eligible&=np.isfinite(rain)&((rain==0)|((prev|cr)&~bad&~prevbad))
        fgrid=fts[d][fr,fc]/25.4
        eligible&=np.isfinite(q)&(fgrid>0)&np.isfinite(fgrid);s=np.where(eligible,q/25.4-fgrid,np.nan)
        key=f'{start:02d}_{end:02d}';fields.update({key+'_qpf':q/25.4,key+'_ffg':fgrid,key+'_surplus':s})
        si=np.unravel_index(np.nanargmax(s),s.shape)
        summary[key]=dict(eligible_cells=int(eligible.sum()),positive_cells=int((s>0).sum()),max_in=round(float(s[si]),4),peak_lon=float(lon[si]),peak_lat=float(lat[si]))
        for site in sites:
            r,c=rc(float(site['lon']),float(site['lat']));i,j=r-r0,c-c0; assert 0<=i<land.shape[0] and 0<=j<land.shape[1];isok=bool(eligible[i,j])
            at=dt.datetime.strptime(site['valid_utc'],'%Y/%m/%d %H:%M').replace(tzinfo=UTC) if site['valid_utc'] else None
            rows.append(dict(cycle_utc=z(utc(cycle)),decision_utc=z(decision),site=site['name'],site_role=site['role'],reported_utc=z(at) if at else '',window_start_utc=z(utc(start)),window_end_utc=z(utc(end)),duration_h=d,contains_report=int(utc(start)<at<=utc(end)) if at else '',window_ends_by_report=int(utc(end)<=at) if at else '',lat=site['lat'],lon=site['lon'],hrrr_row=r,hrrr_col=c,ffg_row=int(fr[i,j]),ffg_col=int(fc[i,j]),land=int(land[i,j]),eligible=int(isok),qpf_in=round(float(q[i,j]/25.4),5),ffg_in=round(float(fgrid[i,j]),5),surplus_in=round(float(s[i,j]),5) if isok else ''))
    np.savez_compressed(O/f'fields_{cycle:02}z.npz',**fields)
    inputs=[dict(lead_h=h,index=i,fields={k:r for k,(p,r) in dd.items()}) for h,(dd,i) in sorted(records.items())]
    latest=max([i['index']['last_modified'] for i in inputs]+[r['last_modified'] for i in inputs for r in i['fields'].values()])
    meta=dict(cycle_utc=z(utc(cycle)),decision_utc=z(decision),windows_utc={k:v for k,v in summary.items()},max_input_hrrr_last_modified=latest,ffg_reference=manifest['reference_time'],ffg_snapshot=manifest['snapshot_time'],ffg_original_http_modified=manifest['http_modified_time'],ffg_historical_retrieved_at=manifest['retrieved_at'],ffg_source=manifest['source_url'],ffg_manifest=fm,ffg_original_grib=fmeta,original_gdal_dataset_wkt=proj,roi_native_grid_window=window,fields_npz_sha256=sha((O/f'fields_{cycle:02}z.npz').read_bytes()),hrrr_sources=inputs)
    return rows,meta
def main():
    with (O/'reports.csv').open() as f: sites=[dict(name=r['location'],lat=r['lat'],lon=r['lon'],role='impact',valid_utc=r['valid_utc']) for r in csv.DictReader(f)]
    for name,lat,lon in [('02336300',33.8203056,-84.4076389),('02336360',33.8691667,-84.3788889)]:sites.append(dict(name=name,lat=lat,lon=lon,role='gauge',valid_utc=''))
    rows=[];doc={}
    for cycle in (12,15):
        result,meta=one(cycle,sites);rows.extend(result);doc[cycle]=meta;print(cycle,meta['windows_utc'],flush=True)
    with (O/'forecast_points.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    (O/'forecast_sources.json').write_text(json.dumps(doc,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
