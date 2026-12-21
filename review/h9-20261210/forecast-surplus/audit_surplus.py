#!/usr/bin/env python3
"""Offline-repeatable numerical audit (Python 3, GDAL, numpy, pyproj, matplotlib).
Default case: Dec 10 HRRR 14Z + WPC 15Z snapshot, decision 15:55Z, windows begin 16Z.
No publication or scheduling. Run: python3 audit_surplus.py [--work DIR] [--out DIR].
"""
import argparse, datetime as dt, hashlib, json, re, time
from email.utils import parsedate_to_datetime
from urllib.request import Request,urlopen
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from osgeo import gdal
import numpy as np
from pyproj import Transformer
gdal.UseExceptions()
UTC=dt.timezone.utc
ARCHIVE = 'https://raw.githubusercontent.com/andreworrison-cloud/wpc-hydro-dashboard/6f7f141eba668f5b35a525420e01f010590672db'
CASES = {
 'dec10': ('2026121014','2026121015-bddf600c4dcbb73e38eac73527dec6fc79df6ed0d7f25089066b9cfd0105a357-rfc-ffg-ingest-v0.2-mercator'),
 'dec05': ('2026120505','2026120506-62669431c9b2e82b6d26f8e88109a6d7f10d25ab04de6c4fe99919d34fb59bb6-rfc-ffg-ingest-v0.2-mercator'),
 'nov22': ('2026112209','2026112210-f91cd33f3dc3abfe3acd45040a80d10c71de3417d73fe5970d437873a0425d88-rfc-ffg-ingest-v0.2-mercator'),
 'nov21': ('2026112121','2026112122-ec0307445a08357b80e244add88fa934cf9aa3219db985d3aed92acd3dbd0b97-rfc-ffg-ingest-v0.2-mercator')
}
def z(t): return t.isoformat().replace('+00:00','Z')
def digest(b):return hashlib.sha256(b).hexdigest()
def get(url, rg=None, cap=5_000_000):
    for attempt in range(3):
        try:
            hdr={'Range':'bytes=%s-%s'%rg} if rg else {}
            with urlopen(Request(url,headers=hdr),timeout=35) as r:
                if rg and (r.status!=206 or not (r.headers.get('Content-Range') or '').startswith('bytes %s-%s/'%rg)):raise ValueError('range not honored '+url)
                data=r.read(cap+1)
                if len(data)>cap or (rg and len(data)!=rg[1]-rg[0]+1):raise ValueError('source length mismatch')
                modified=parsedate_to_datetime(r.headers['Last-Modified']) if r.headers.get('Last-Modified') else None
                return data,z(modified) if modified else None
        except Exception:
            if attempt==2:raise
            time.sleep(attempt+1)
def put(path,url,rg=None):
    rec=path.with_suffix(path.suffix+'.receipt.json')
    if rec.exists() and path.exists():
        r=json.loads(rec.read_text())
        if r['url']==url and r['range']==(list(rg) if rg else None) and r['sha256']==digest(path.read_bytes()):return r
    b,t=get(url,rg);r=dict(url=url,range=rg,sha256=digest(b),last_modified=t,retrieved_at=z(dt.datetime.now(UTC)),bytes=len(b))
    path.write_bytes(b);rec.write_text(json.dumps(r));return r
def dataset(path):
    ds=gdal.Open(str(path));assert ds
    return ds
def arr(ds,b=1):
    band=ds.GetRasterBand(b);a=band.ReadAsArray().astype('float32');nd=band.GetNoDataValue()
    if nd is not None:a[a==nd]=np.nan
    return a
def md(ds,b=1):return ds.GetRasterBand(b).GetMetadata()
def newds(grid,a=None):
    d=gdal.GetDriverByName('MEM').Create('',grid.RasterXSize,grid.RasterYSize,1,gdal.GDT_Float32)
    d.SetProjection(grid.GetProjection());d.SetGeoTransform(grid.GetGeoTransform());band=d.GetRasterBand(1);band.SetNoDataValue(-9999);band.Fill(-9999)
    if a is not None:band.WriteArray(np.where(np.isfinite(a),a,-9999))
    return d
def warp(a,src,dest,method):
    ss=newds(src,a);dd=newds(dest)
    if gdal.ReprojectImage(ss,dd,None,None,method)!=0:raise ValueError('GDAL reproject failed')
    return arr(dd)
def grid(ds):
    return (ds.RasterXSize,ds.RasterYSize,ds.GetProjection(),ds.GetGeoTransform())
def run():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--work',type=Path,default=Path('audit-cache'));ap.add_argument('--out',type=Path,default=Path('review'));ap.add_argument('--case', choices=CASES, default='dec10');o=ap.parse_args()
    o.work=o.work/o.case;o.out=o.out/o.case
    o.work.mkdir(parents=True,exist_ok=True);o.out.mkdir(parents=True,exist_ok=True)
    stamp,generation=CASES[o.case];cycle=dt.datetime.strptime(stamp,'%Y%m%d%H').replace(tzinfo=UTC);decision=cycle+dt.timedelta(hours=1,minutes=55);start=cycle+dt.timedelta(hours=2);snap=cycle+dt.timedelta(hours=1)
    hours=range(2,9);fpath=o.work/('5kmffg_'+snap.strftime('%Y%m%d%H')+'.g2')
    provpath=o.work/'generation.json'
    pr=put(provpath,ARCHIVE+'/public/generations/'+generation+'/generation.json')
    prov=json.loads(provpath.read_text())
    fmeta=put(fpath,ARCHIVE+'/science/generations/'+generation+'/source.g2')
    assert prov['source_sha256']==fmeta['sha256'] and prov['generation']==generation and dt.datetime.fromisoformat(prov['snapshot_time'])==snap
    fmeta.update(archive_download_last_modified=fmeta['last_modified'],last_modified=z(dt.datetime.fromisoformat(prov['http_modified_time'])),original_wpc_url=prov['source_url'],historical_ingest_retrieved_at=prov['retrieved_at'],generation_manifest=pr['url'])
    def known(tm):return tm is not None and dt.datetime.fromisoformat(tm.replace('Z','+00:00'))<=decision
    assert known(fmeta['last_modified']) and known(fmeta['historical_ingest_retrieved_at']) and snap<=decision<start
    f=dataset(fpath);fg={};ref=None
    for i in range(1,f.RasterCount+1):
        m=md(f,i);p=list(map(int,m['GRIB_PDS_TEMPLATE_ASSEMBLED_VALUES'].split()));r=dt.datetime.fromtimestamp(int(m['GRIB_REF_TIME']),UTC);d=p[26]
        assert m['GRIB_ELEMENT']=='FFLDG' and m['GRIB_UNIT']=='[kg/(m^2)]' and m['GRIB_PDS_PDTN']=='8'
        assert len(p)==29 and p[21]==p[25]==1 and d in (1,3,6) and int(m['GRIB_FORECAST_SECONDS'])==0 and int(m['GRIB_VALID_TIME'])==int(r.timestamp())+3600*d
        assert r<=snap and decision-r<dt.timedelta(hours=9) and decision-snap<dt.timedelta(hours=3) and (ref is None or ref==r)
        a=arr(f,i);assert d not in fg and np.nanmin(a)>0 and np.nanmax(a)<=1000
        ref=r;fg[d]=a
    assert set(fg)=={1,3,6} and ref==dt.datetime.fromisoformat(prov['reference_time'])
    def obtain(h):
        stem=cycle.strftime('hrrr.t%Hz.wrfsfcf')+'%02d.grib2'%h;url='https://noaa-hrrr-bdp-pds.s3.amazonaws.com/hrrr.'+cycle.strftime('%Y%m%d')+'/conus/'+stem;idx=o.work/(stem+'.idx')
        idxmeta=put(idx,url+'.idx');assert known(idxmeta['last_modified'])
        lines=idx.read_text().splitlines();fields={}
        for var in (['APCP'] if h>2 else ['LAND'])+['CRAIN','CSNOW','CICEP','CFRZR']:
            step=('%d-%d hour acc fcst'%(h-1,h)) if var=='APCP' else '%d hour fcst'%h
            ii=[i for i,l in enumerate(lines) if ':d=%s:%s:surface:%s:'%(stamp,var,step) in l];assert len(ii)==1
            i=ii[0];rg=(int(lines[i].split(':')[1]),int(lines[i+1].split(':')[1])-1)
            path=o.work/('%02d-%s.grib2'%(h,var))
            # Query string makes the cache key unique for proxies that incorrectly cache ranges.
            rec=put(path,url+'?range_start=%d'%rg[0],rg)
            assert known(rec['last_modified'])
            ds=dataset(path);m=md(ds);assert ds.RasterCount==1 and m['GRIB_SHORT_NAME']=='0-SFC'
            assert int(m['GRIB_REF_TIME'])==cycle.timestamp() and int(m['GRIB_VALID_TIME'])==cycle.timestamp()+h*3600
            if var=='APCP':
                p=list(map(int,m['GRIB_PDS_TEMPLATE_ASSEMBLED_VALUES'].split()));assert m['GRIB_ELEMENT'] in ('APCP','APCP01') and m['GRIB_UNIT']=='[kg/(m^2)]' and p[23]==1 and p[25:27]==[1,1] and int(m['GRIB_FORECAST_SECONDS'])==(h-1)*3600
            else:assert m['GRIB_ELEMENT']==var and int(m['GRIB_FORECAST_SECONDS'])==h*3600
            fields[var]=dict(path=path,idx_line=lines[i],receipt=rec)
        return h,fields,idxmeta
    with ThreadPoolExecutor(max_workers=5) as ex:inputs={h:(v,m) for h,v,m in ex.map(obtain,hours)}
    hr=dataset(inputs[3][0]['APCP']['path'])
    assert len({grid(dataset(d['path'])) for v,_ in inputs.values() for d in v.values()})==1
    print('HRRR and WPC complete',flush=True)
    def hourly(h,k):return arr(dataset(inputs[h][0][k]['path']))
    def phase(h):
        vv=[hourly(h,k) for k in ('CRAIN','CSNOW','CICEP','CFRZR')]
        assert all(np.isin(x[np.isfinite(x)],[0,1]).all() for x in vv)
        return (vv[0]==1),~np.isfinite(vv[0])|np.logical_or.reduce([(x!=0) for x in vv[1:]])
    def point(a,ind):return round(float(a[ind]/25.4),4)
    receipts=[{'lead':h,'index':m,'records':{k:{'index_line':x['idx_line'],**x['receipt']} for k,x in v.items()}} for h,(v,m) in sorted(inputs.items())]
    latest=max([fmeta['last_modified']]+[r['index']['last_modified'] for r in receipts]+[v['last_modified'] for r in receipts for v in r['records'].values()])
    report={'mode':'retrospective numerical source and arithmetic case; not live guidance or impact verification','model':'NOAA HRRR deterministic ~3 km', 'primitive':'APCP hourly total water-equivalent, phase-screened using model instantaneous endpoint categories; not a continuous liquid-only accumulation','snapshot':z(snap),'ffg_reference':z(ref),'decision_cutoff':z(decision),'cycle':z(cycle),'latest_source_last_modified':latest,'time_evidence':'HTTP Last-Modified of current objects/indexes, not original job first-seen times','ffg_source':fmeta,'hrrr_sources':receipts,'durations':{}}
    land_raw=hourly(2,'LAND');assert np.isin(land_raw,[0,1]).all();land=land_raw==1
    prev_r,prev_bad=phase(2);wet_ok=np.ones(prev_bad.shape,bool);q=np.zeros(prev_bad.shape,np.float32);results={}
    for h in list(hours)[1:]:
        r,bad=phase(h);inc=hourly(h,'APCP');assert np.nanmin(inc)>=0
        wet_ok&=np.isfinite(inc)&((inc==0)|((prev_r|r)&(~prev_bad)&(~bad)))
        q+=inc;prev_r,prev_bad=r,bad;d=h-2
        if d not in fg:continue
        f_native=warp(fg[d],f,hr,gdal.GRA_NearestNeighbour);paired=np.isfinite(q)&np.isfinite(f_native)
        preland=paired & wet_ok;raw_pos=preland & (q>f_native);keep=preland & land;sur=np.where(keep,q-f_native,np.nan);results[d]=sur
        support=warp((wet_ok&land).astype('float32'),hr,f,gdal.GRA_Average)
        mean=warp(np.where(wet_ok&land,q,np.nan),hr,f,gdal.GRA_Average);grid_valid=(support>=.99999)&np.isfinite(mean)&np.isfinite(fg[d]);aver=np.where(grid_valid,mean-fg[d],np.nan)
        def peak(data,qa,fa,gr,choose=None):
            ind=np.unravel_index(np.nanargmax(data if choose is None else choose),data.shape);gt=gr.GetGeoTransform();x,y=gdal.ApplyGeoTransform(gt,ind[1]+.5,ind[0]+.5);lon,lat=Transformer.from_crs(gr.GetProjection(),'EPSG:4326',always_xy=True).transform(x,y)
            return dict(latitude=round(lat,4),longitude=round(lon,4),qpf_in=point(qa,ind),ffg_in=point(fa,ind),surplus_in=point(data,ind))
        report['durations'][d]=dict(window=[z(start),z(cycle+dt.timedelta(hours=h))],pre_land_screen_positive_cells=int(raw_pos.sum()),positive_on_model_water=int((raw_pos&~land).sum()),pre_land_screen_peak=peak(np.where(preland,q-f_native,np.nan),q,f_native,hr),dry_eligible_hrrr_cells=int((keep&(q==0)).sum()),wet_eligible_hrrr_cells=int((keep&(q>0)).sum()),excluded_by_model_land_mask=int((preland&~land).sum()),ffg_valid_native=int(np.isfinite(fg[d]).sum()),paired_hrrr_cells=int(paired.sum()),retained_hrrr_cells=int(keep.sum()),excluded_by_phase_or_unknown=int((paired&~wet_ok).sum()),positive_cells=int((sur>0).sum()),peak=peak(sur,q,f_native,hr),highest_screened_qpf_point=peak(sur,q,f_native,hr,choose=np.where(keep,q,np.nan)),ffg_grid_area_mean=dict(valid_cells=int(grid_valid.sum()),positive_cells=int((aver>0).sum()),peak=peak(aver,mean,fg[d],f)))
    (o.out/'case.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps(report['durations'],indent=2),flush=True)
    plot(o,hr,results,cycle,start,snap,ref)
def plot(o,hr,result,cycle,start,snap,ref):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.colors import BoundaryNorm, ListedColormap
    from matplotlib.patches import Patch
    states=o.work/'us-states.json';put(states,'https://raw.githubusercontent.com/andreworrison-cloud/wpc-hydro-dashboard/main/review/vendor/us-states.json')
    state_data=json.loads(states.read_text());tr=Transformer.from_crs('EPSG:4326',hr.GetProjection(),always_xy=True);gt=hr.GetGeoTransform()
    extent=[gt[0],gt[0]+gt[1]*hr.RasterXSize,gt[3]+gt[5]*hr.RasterYSize,gt[3]]
    colors=['#e2e8ec','#abbcc6','#fff1be','#fdce70','#f08d43','#ca474f','#862758']
    levels=[-np.inf,-.5,0,.25,.5,1,2,np.inf];cmap=ListedColormap(colors);norm=BoundaryNorm(levels,len(colors))
    fig,axes=plt.subplots(1,3,figsize=(16,5.5),dpi=180);fig.patch.set_facecolor('#ffffff')
    fig.text(.035,.92,'How much forecast precipitation exceeds guidance?',fontsize=21,fontweight='bold',color='#152d41')
    fig.text(.035,.855,f"Research replay   •   {start:%d %B %Y}   •   HRRR {cycle:%H}Z   /   WPC {snap:%H}Z snapshot, RFC reference {ref:%H}Z",fontsize=12,color='#38586d')
    rings=[]
    for feature in state_data['features']:
        if feature['id'] in ('02','15','72'):continue
        geo=feature['geometry'];polys=[geo['coordinates']] if geo['type']=='Polygon' else geo['coordinates']
        for poly in polys:
            xs,ys=zip(*poly[0]);rings.append(tr.transform(xs,ys))
    for ax,(d,a) in zip(axes,result.items()):
        ax.set_facecolor('#fff');ax.imshow(a/25.4,extent=extent,cmap=cmap,norm=norm,origin='upper',interpolation='nearest')
        for xs,ys in rings:ax.plot(xs,ys,lw=.38,color='#526875')
        ax.set_xlim(-2450000,2400000);ax.set_ylim(-1600000,1650000);ax.set_aspect('equal');ax.axis('off')
        ax.set_title(f'{d}-hour FFG   |   {start:%d/%H}–{(start+dt.timedelta(hours=d)):%d/%H}Z',color='#143448',fontweight='bold',fontsize=13)
    handles=[Patch(facecolor=c,edgecolor='#888',lw=.4,label=l) for c,l in zip(colors,['< −0.5','−0.5 to <0','0 to <0.25','0.25 to <0.5','0.5 to <1','1 to <2','≥2'])]
    handles.append(Patch(facecolor='white',edgecolor='#888',lw=.4,label='Water / excluded'))
    fig.legend(handles=handles,loc='lower center',bbox_to_anchor=(.5,.125),ncol=8,frameon=False,fontsize=10,handlelength=1.2)
    fig.text(.035,.086,'Signed difference in inches. Each wet hour must have rain at an endpoint and no frozen or mixed type at either endpoint.',fontsize=10,color='#38586d')
    fig.text(.035,.04,'White: water, unknown phase or no paired coverage. Gray shading includes dry land below guidance. Endpoint tests cannot resolve phase between hours.',fontsize=9,color='#38586d')
    fig.subplots_adjust(left=.025,right=.99,bottom=.21,top=.77,wspace=.025);fig.savefig(o.out/'surplus-review.png');plt.close(fig)
if __name__=='__main__':run()
