"""St Louis July 26 2022. Python GDAL, pyproj, NumPy. Cache: --cache DIR."""
import argparse, datetime as dt, hashlib, json, time, gzip
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.request import urlopen,Request
from osgeo import gdal
import numpy as np
from pyproj import Transformer
gdal.UseExceptions()
O=Path(__file__).resolve().parent
REF=1658793600 # 2022-07-26T00Z
WINDOWS=[(3,9),(9,12)]
EXTENT=(-91.05,38.20,-89.65,39.20)
HR='https://noaa-hrrr-bdp-pds.s3.amazonaws.com/hrrr.20220726/conus/hrrr.t00z.wrfsfcf'
FFG='https://mesonet.agron.iastate.edu/archive/data/2022/07/26/model/ffg/5kmffg_2022072600.grib2'
MR='https://noaa-mrms-pds.s3.amazonaws.com/CONUS/{p}_00.00/20220726/MRMS_{p}_00.00_20220726-{h:02d}0000.grib2.gz'
KT=(-90.3734,38.7525)
def sha(b):return hashlib.sha256(b).hexdigest()
def get(p,url,rng=None):
    side=p.with_suffix(p.suffix+'.json')
    if p.exists() and side.exists():
        j=json.loads(side.read_text())
        if j['url']==url and j['range']==rng and sha(p.read_bytes())==j['sha256']:return j
    for n in range(4):
        try:
            with urlopen(Request(url,headers={'Range':'bytes=%s-%s'%tuple(rng)} if rng else {}),timeout=35) as f:
                b=f.read(7_000_001);assert len(b)<=7_000_000
                if rng:assert f.status==206 and f.headers['Content-Range'].startswith('bytes %s-%s/'%tuple(rng)) and len(b)==rng[1]-rng[0]+1
                lm=parsedate_to_datetime(f.headers['Last-Modified']).isoformat().replace('+00:00','Z')
            j=dict(url=url,range=rng,last_modified=lm,bytes=len(b),sha256=sha(b))
            p.write_bytes(b);side.write_text(json.dumps(j));return j
        except Exception:
            if n==3:raise
            time.sleep(n+1)
def main(cache):
    cache.mkdir(exist_ok=True,parents=True)
    def hours(h):
        url=HR+f'{h:02d}.grib2';idxp=cache/f'f{h:02d}.idx'; idx=get(idxp,url+'.idx'); lines=idxp.read_text().splitlines();rs={}
        for v in (['LAND'] if h==3 else ['APCP'])+['CRAIN','CSNOW','CICEP','CFRZR']:
            step=f'{h-1}-{h} hour acc fcst' if v=='APCP' else f'{h} hour fcst'
            kk=[i for i,s in enumerate(lines) if f':d=2022072600:{v}:surface:{step}:' in s];assert len(kk)==1
            i=kk[0];r=[int(lines[i].split(':')[1]),int(lines[i+1].split(':')[1])-1]
            p=cache/f'f{h:02d}_{v}.grib2';j=get(p,url+f'?part={r[0]}',r)
            rs[v]=(p,dict(index_entry=lines[i],**j))
        return h,(rs,idx)
    with ThreadPoolExecutor(max_workers=10) as pool:
        hr=dict(pool.map(hours,range(3,13)))
    fp=cache/'ffg.g2';fg=get(fp,FFG);f=gdal.Open(str(fp));assert fg['sha256']=='a80573721f4b436dcc8c4b36b8c7e6ed4c0e8f67e80b12d8039b623caef307f2'
    out={}; points={}; windows={}; obs={}
    def reg(src):
        gt=src.GetGeoTransform()
        return dict(geotransform=list(gt),size=[src.RasterXSize,src.RasterYSize],wkt=src.GetProjection())
    def indices(src,x,y):
        gt=src.GetGeoTransform();assert gt[2]==gt[4]==0
        tx=Transformer.from_crs('EPSG:4326',src.GetProjection(),always_xy=True);xx,yy=tx.transform(x,y)
        if src.GetSpatialRef().IsGeographic() and gt[0]>=0:xx=np.mod(xx,360)
        return np.floor((yy-gt[3])/gt[5]).astype(int),np.floor((xx-gt[0])/gt[1]).astype(int)
    def sampled(src,i,rc):
        rr,cc=rc; r0,r1=rr.min(),rr.max()+1;c0,c1=cc.min(),cc.max()+1
        assert 0<=r0<r1<=src.RasterYSize and 0<=c0<c1<=src.RasterXSize
        b=src.GetRasterBand(i);a=b.ReadAsArray(int(c0),int(r0),int(c1-c0),int(r1-r0)).astype('float64')
        if b.GetNoDataValue() is not None:a[a==b.GetNoDataValue()]=np.nan
        return a[rr-r0,cc-c0]
    mfiles={}
    for start,end in WINDOWS:
        d=end-start;p=f'MultiSensor_QPE_{d:02d}H_Pass2';src=cache/f'{p}_{end:02d}.grib2.gz'
        obs[d]=get(src,MR.format(p=p,h=end));raw=cache/src.stem;raw.write_bytes(gzip.decompress(src.read_bytes()));ds=gdal.Open(str(raw));m=ds.GetRasterBand(1).GetMetadata()
        assert m['GRIB_ELEMENT']==p and m['GRIB_UNIT']=='[mm]' and int(m['GRIB_VALID_TIME'])==REF+3600*end
        mfiles[d]=ds
    ds=mfiles[6];mrgeo=reg(ds);gt=ds.GetGeoTransform();assert np.allclose([gt[1],gt[5]],[0.01,-0.01])
    # Take MRMS centers inside the declared rectangle; sample the fixed airport at its own location.
    xmin,ymin,xmax,ymax=EXTENT
    mallx=(gt[0]+(np.arange(ds.RasterXSize)+.5)*gt[1]+180)%360-180
    mally=gt[3]+(np.arange(ds.RasterYSize)+.5)*gt[5]
    # Half-open convention, with tolerance for rounding in the stored GRIB geotransform.
    xx=mallx[(mallx>=xmin-1e-6)&(mallx<xmax-1e-6)];yy=mally[(mally>ymin+1e-6)&(mally<=ymax+1e-6)]
    xg,yg=np.meshgrid(xx,yy);sx=np.append(xg.ravel(),KT[0]);sy=np.append(yg.ravel(),KT[1])
    out.update(lon=xx,lat=yy)
    hbase=gdal.Open(str(hr[3][0]['LAND'][0]));hgeo=reg(hbase)
    hrc,frc,mrc=indices(hbase,sx,sy),indices(f,sx,sy),indices(ds,sx,sy)
    phases={};apcp={}
    for h,(rows,idx) in hr.items():
        phase=[]
        for v,(path,src) in rows.items():
            hds=gdal.Open(str(path));assert hds.RasterCount==1 and reg(hds)==hgeo
            b=hds.GetRasterBand(1);m=b.GetMetadata();assert m['GRIB_SHORT_NAME']=='0-SFC' and int(m['GRIB_REF_TIME'])==REF and int(m['GRIB_VALID_TIME'])==REF+3600*h
            assert int(m['GRIB_FORECAST_SECONDS'])==3600*(h-(v=='APCP'))
            vals=sampled(hds,1,hrc)
            if v=='APCP':
                pr=list(map(int,m['GRIB_PDS_TEMPLATE_ASSEMBLED_VALUES'].split()));assert m['GRIB_ELEMENT'] in ('APCP01','APCP') and m['GRIB_UNIT']=='[kg/(m^2)]' and pr[23]==1 and pr[25:27]==[1,1] and np.nanmin(vals)>=0
                apcp[h]=vals
            else:
                assert m['GRIB_ELEMENT']==v and np.isin(vals[np.isfinite(vals)],[0,1]).all()
                if v=='LAND': land=vals==1
                else: phase.append(vals)
        phases[h]=(phase[0]==1,~np.isfinite(phase[0])|np.logical_or.reduce([v!=0 for v in phase[1:]]))
    fband={}
    for i in range(1,f.RasterCount+1):
        b=f.GetRasterBand(i);m=b.GetMetadata();p=list(map(int,m['GRIB_PDS_TEMPLATE_ASSEMBLED_VALUES'].split()));d=p[26]
        assert m['GRIB_ELEMENT']=='FFLDG' and m['GRIB_UNIT']=='[kg/(m^2)]' and int(m['GRIB_REF_TIME'])==REF and int(m['GRIB_VALID_TIME'])==REF+3600*d and p[21]==p[25]==1
        fband[d]=i
    def num(x):return round(float(x),5) if np.isfinite(x) else None
    for start,end in WINDOWS:
        d=end-start;key=f'{start:02d}_{end:02d}';sh=xg.shape
        elig=land.copy();q=np.zeros_like(sx);ambiguous=np.zeros(land.shape,dtype=bool);frozen=np.zeros(land.shape,dtype=bool)
        for h in range(start+1,end+1):
            a=apcp[h];cr,bad=phases[h];prev,pbad=phases[h-1]
            elig&=np.isfinite(a)&((a==0)|((cr|prev)&~bad&~pbad));q+=a
            ambiguous|=(a>0)&~(cr|prev);frozen|=(a>0)&(bad|pbad)
        q=q/25.4;ft=sampled(f,fband[d],frc)/25.4;ft[(ft<=0)|(ft>50)]=np.nan
        elig&=np.isfinite(ft);su=np.where(elig,q-ft,np.nan)
        vds=mfiles[d];assert reg(vds)==mrgeo;obsq=sampled(vds,1,mrc)/25.4;obsq[obsq<0]=np.nan
        point={k:num(v[-1]) for k,v in [('qpf',q),('ffg',ft),('surplus',su),('qpe_verify',obsq)]}
        if d==6:
            ref=np.array([1.1502,4.1339,-2.9836,4.5157])
            assert np.allclose(list(point.values()),ref,rtol=0,atol=0.00006),point
        points[key]=point
        for k,v in [('qpf',q),('ffg',ft),('surplus',su),('qpe_verify',obsq)]:out[k+'_'+key]=v[:-1].reshape(sh).astype('float32')
        mask=np.isfinite(su[:-1]);positive=su[:-1]>0;obspositive=obsq[:-1]>ft[:-1]
        windows[key]=dict(duration_h=d,mrms_archive_posted=obs[d]['last_modified'],map_grid_cells=int(mask.size),eligible=int(mask.sum()),model_water=int((~land[:-1]).sum()),missing_or_nonpositive_ffg=int((~np.isfinite(ft[:-1])).sum()),wet_hour_lacking_rain_at_both_sampled_ends=int(ambiguous[:-1].sum()),wet_hour_mixed_frozen_or_missing_at_either_end=int(frozen[:-1].sum()),unmasked_total_water_equivalent_above_ffg=int((q[:-1]>ft[:-1]).sum()),positive=int(positive.sum()),eligible_min=num(np.nanmin(su[:-1])),eligible_max=num(np.nanmax(su[:-1])),eligible_with_qpe_above_ffg=int((mask&obspositive).sum()),positive_with_qpe_above_ffg=int((positive&obspositive).sum()))
    latest=max(v['last_modified'] for h,(rs,ix) in hr.items() for v in [ix,*[s for _,s in rs.values()]])
    assert latest<'2022-07-26T03:00:00Z'
    np.savez_compressed(O/'grid.npz',**out)
    doc=dict(hrrr_init='2022-07-26T00:00:00Z',latest_hrrr_object_or_index=latest,ffg_nominal_cycle='2022-07-26T00:00:00Z',ffg_availability='Historical file posted next day; cannot establish availability or immutability at decision time.',sample_reference='KSTL actual location -90.3734,38.7525; all fields sampled separately in native containing cell.',points=points,analysis_cells=list(xg.shape),map_centers=dict(w=float(xx.min()),e=float(xx.max()),s=float(yy.min()),n=float(yy.max())),windows=windows,ffg=fg,observed_postevent_only=obs,forecast_inputs=[dict(hour=h,index=ix,fields={v:s for v,(_,s) in rs.items()}) for h,(rs,ix) in hr.items()],source_grids={'hrrr':hgeo,'ffg':reg(f),'mrms':mrgeo},npz_sha256=sha((O/'grid.npz').read_bytes()))
    (O/'sources.json').write_text(json.dumps(doc,indent=2,allow_nan=False)+'\n')
    print(latest,points,windows)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--cache',type=Path,default=O.parent.parent/'cache'/'forecast');main(ap.parse_args().cache)
