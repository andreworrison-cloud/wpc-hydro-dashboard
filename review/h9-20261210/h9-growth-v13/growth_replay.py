"""H9 v13 developmental replay on verified v11/v12 archives.
No newly independent cases, calibration, operational publication or forecasts.
Run /usr/bin/python3 growth_replay.py --root path/to/restored/archives --out output
"""
import argparse,csv,hashlib,json,math
from pathlib import Path
from collections import Counter
from datetime import datetime
import numpy as np
from scipy.ndimage import shift
from osgeo import gdal,ogr,osr
gdal.UseExceptions()
ARCHIVES={'v11.zip':'c92309b726ec2e43ce288bf2915fac9cde747e028e3f4c2c5e784d14b74c9160','v12.zip':'fee6f90692df597f60e34e7d97e25da3abad829ec50b67504bd7099a606be682'}
def readcsv(p):
    with p.open() as f:return list(csv.DictReader(f))
def savecsv(p,rows):
    with p.open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n');w.writeheader();w.writerows(rows)
def iso(s): return datetime.fromisoformat(s.replace('Z','+00:00'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def weights(geo,gt,shape,oversample=12):
    # Polygon fraction on a cropped oversampled geographic raster, latitude area weighting.
    # This is a new approximation, not a claim of identical v12 quadrature.
    g=ogr.CreateGeometryFromJson(json.dumps(geo))
    a,b,c,d=g.GetEnvelope();x,dx,_,y,_,dy=gt
    assert dx>0 and dy<0 and gt[2]==gt[4]==0
    i0=int(math.floor((a-x)/dx));i1=int(math.ceil((b-x)/dx))
    j0=int(math.floor((d-y)/dy));j1=int(math.ceil((c-y)/dy))
    if min(i0,j0)<0 or i1>shape[1] or j1>shape[0]:raise ValueError('basin outside frozen grid')
    ny,nx=j1-j0,i1-i0
    ds=gdal.GetDriverByName('MEM').Create('',nx*oversample,ny*oversample,1,gdal.GDT_Byte)
    ds.SetGeoTransform((x+i0*dx,dx/oversample,0,y+j0*dy,0,dy/oversample))
    srs=osr.SpatialReference();srs.ImportFromEPSG(4326);srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);ds.SetProjection(srs.ExportToWkt())
    v=ogr.GetDriverByName('Memory').CreateDataSource('');ly=v.CreateLayer('basin',srs=srs)
    feature=ogr.Feature(ly.GetLayerDefn());feature.SetGeometry(g);ly.CreateFeature(feature)
    gdal.RasterizeLayer(ds,[1],ly,burn_values=[1])
    fine=ds.ReadAsArray().reshape(ny,oversample,nx,oversample).mean((1,3))
    fine*=np.cos(np.deg2rad(y+(np.arange(j0,j1)+.5)*dy))[:,None]
    w=np.zeros(shape);w[j0:j1,i0:i1]=fine
    if not w.sum()>0:raise ValueError('empty polygon raster')
    return w/w.sum()
def sample(w,fields,minimum=.99):
    m=np.logical_and.reduce([np.isfinite(a) for a in fields]);cov=float(w[m].sum())
    if cov<minimum-1e-10:return cov,[None]*len(fields)
    return cov,[float(np.sum(w[m]*a[m])/cov) for a in fields]
def advect(a,dy,dx,steps):return shift(a,(dy*steps,dx*steps),order=1,mode='constant',cval=np.nan,prefilter=False)
def growth(latest,residual,dy,dx,age_min,h):
    # Residual = latest minus motion-corrected earlier 30-min mean per 15 min.
    # Damped signed perturbation, bounded by local latest amount; cannot create
    # echoes from zero. Relax perturbation with 30-min half-life after 30 min
    # from the center of the observed window. No thresholds tuned to outcomes.
    valid=np.isfinite(latest)&np.isfinite(residual)
    capped=np.where(valid,np.clip(residual,-latest,latest),np.nan)
    motion=[];candidate=[]
    for i in range(1,4*h+1):
        steps=(age_min+15+(i-.5)*15)/15
        factor=min(steps/2,1)*2**(-max(steps-2,0)/2)
        a=advect(latest,dy,dx,steps)
        delta=advect(capped,dy,dx,steps)*factor
        motion.append(a);candidate.append(np.maximum(0,a+delta))
    return np.sum(motion,axis=0),np.sum(candidate,axis=0),np.sum(candidate[:4],axis=0)
def scores(rows,methods):
    result=[]
    for h in (1,3):
      for group in ('v11 development','SW transfer','all'):
       for role in ('documented event','calendar comparison; not presumed dry','all'):
        for label,names in methods.items():
         q=[r for r in rows if r['horizon']==h and (group=='all' or r['group']==group) and (role=='all' or r['role']==role) and r.get(label+'_eligible')]
         if not q:continue
         n=Counter(r['case'] for r in q);weights=np.array([1/n[r['case']]/len(n) for r in q])
         o=np.array([r[label+'_obs'] for r in q])
         for method in names:
          a=np.array([r[label+'_'+method] for r in q])
          result.append(dict(horizon=h,group=group,role=role,comparison=label,method=method,rows=len(q),cases=len(n),mae=float(weights@abs(a-o)),bias=float(weights@(a-o)),wet_n=int(sum(o>=.5)),wet_miss=int(sum((o>=.5)&(a<.5))),dry_n=int(sum(o<=.05)),dry_heavy=int(sum((o<=.05)&(a>=.5)))))
    return result
def main(root,out):
    out.mkdir(parents=True,exist_ok=True)
    for f,digest in ARCHIVES.items():
        if sha(root/f)!=digest:raise ValueError(f'archive mismatch: {f}')
    p12=root/'persistence12';groups={'v11 development':root/'transfer11','SW transfer':p12}
    joined=readcsv(p12/'out/joined-basins.csv');old={(r['case'],r['site'],int(r['horizon'])):r for r in joined}
    rows=[];checks=[];maps=[]
    for group,base in groups.items():
        cases=json.load(open(base/'frozen.json'))['cases'];geoms=json.load(open(base/'geometry.json'))['features']
        clocks={r['case']:r for r in readcsv(base/'out/clocks.csv')}
        for c in cases:
            case=c['id'];clock=clocks[case];persist=p12/'out'/f'{case}-persistence.npz'
            for h in (1,3):
                name=f'{case}-{h}h';f=base/'out'/f'{name}.npz'
                with np.load(f) as z: fields={k:z[k] for k in z.files}
                gt=fields['transform'];obs=fields.get('pass2')
                if obs is None:raise ValueError('expected archive Pass2')
                # Original comparison only uses fields from prior published archive.
                forecast={k:fields[k] for k in ('stationary','motion','hrrr','blend') if k in fields}
                if persist.exists() and all(k in forecast for k in ('stationary','motion','blend')) and clock.get('radar_last') and clock.get('radar_archive'):
                    age=(iso(c['decision'])-iso(clock['radar_last'])).total_seconds()/60
                    assert 0<=age<=30 and iso(clock['radar_last'])<=iso(clock['radar_archive'])<=iso(c['decision'])
                    with np.load(persist) as p:
                        assert np.array_equal(gt,p['transform'])
                        if 'motion_residual' in p:
                            latest=forecast['stationary']/(4*h)
                            if np.nanmin(latest)<0:raise ValueError('negative rain')
                            dy,dx=float(clock['global_dy']),float(clock['global_dx'])
                            rec,g,first=growth(latest,p['motion_residual'],dy,dx,age,h)
                            m=forecast['motion'];common=np.isfinite(rec)&np.isfinite(m)
                            maxerr=float(np.max(abs(rec[common]-m[common]))) if common.any() else None
                            assert common.any() and maxerr<1e-5 and np.array_equal(np.isfinite(rec),np.isfinite(m)),(case,h,maxerr)
                            m1=forecast['motion'] if h==1 else np.load(base/'out'/f'{case}-1h.npz')['motion']
                            forecast['growth_motion']=g
                            forecast['growth_blend']=np.maximum(0,forecast['blend']+.5*(first-m1))
                            checks.append(dict(case=case,horizon=h,maximum_motion_reconstruction_error_in=maxerr,global_boundary=clock.get('global_boundary'),radar_age_min=age))
                            np.savez_compressed(out/f'{name}-growth.npz',transform=gt,growth_motion=g,growth_blend=forecast['growth_blend'])
                for geom in (x for x in geoms if x['properties']['region']==c['region']):
                    site=geom['properties']['id'];prior=old[case,site,h];w=weights(geom['geometry'],gt,obs.shape)
                    row={k:prior[k] for k in ('case','site','name','role','region','group','mode','decision','flow_status','rise','provisional_inclusive_rise','pw','cape','abi_frac','glm_earlier','glm_latest','near_count','prior2h','count','change60','motion_residual','imperv','slope','soil_top_saturation_pct')}
                    row.update(horizon=h,actual_receipt=None,original_v12_common=prior['eligible']=='True')
                    for tag,names in METHODS.items():
                        ok=all(n in forecast for n in names)
                        cov,vals=sample(w,[obs]+[forecast[n] for n in names]) if ok else (0.,[None]*(len(names)+1))
                        row[tag+'_eligible']=vals[0] is not None
                        row[tag+'_coverage_pct']=100*cov
                        row[tag+'_obs']=vals[0]
                        for n,v in zip(names,vals[1:]):row[tag+'_'+n]=v
                    rows.append(row)
    assert len(rows)==len(joined)==120 and len({(r['case'],r['site'],r['horizon']) for r in rows})==120
    savecsv(out/'basin-comparisons.csv',rows);savecsv(out/'growth-reconstruction.csv',checks)
    savecsv(out/'case-balanced-metrics.csv',scores(rows,METHODS))
    coverage=[]
    for case in sorted({r['case'] for r in rows}):
        for h in (1,3):
            rr=[r for r in rows if r['case']==case and r['horizon']==h]; row=dict(case=case,group=rr[0]['group'],role=rr[0]['role'],horizon=h,opportunities=len(rr),v12_all_method=sum(r['original_v12_common'] for r in rr))
            for k in METHODS:row[k]=sum(r[k+'_eligible'] for r in rr)
            coverage.append(row)
    savecsv(out/'coverage-audit.csv',coverage)
    low=[]
    for r in rows:
        # Exploratory stratum defined using antecedent observed rainfall, not future outcome.
        if r['motion_growth_pair_eligible'] and r['prior2h'] and float(r['prior2h'])<=.10:
            low.append({k:r[k] for k in ('case','site','name','role','horizon','prior2h','abi_frac','glm_earlier','glm_latest','motion_growth_pair_motion','motion_growth_pair_growth_motion','motion_growth_pair_obs')})
    for r in low:
        r['later_obs_ge_050']=r['motion_growth_pair_obs']>=.50
    savecsv(out/'low-antecedent-exploratory.csv',low)
    print('rows=',len(rows),'reconstruction_checks=',len(checks))
METHODS={'hrrr_pair':['hrrr'],'motion_pair':['motion'],'blend_pair':['blend'],'motion_growth_pair':['motion','growth_motion'],'blend_growth_pair':['blend','growth_blend'],'four_baseline':['stationary','motion','hrrr','blend'],'all_growth':['stationary','motion','hrrr','blend','growth_motion','growth_blend']}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--root',type=Path,required=True);a.add_argument('--out',type=Path,required=True);x=a.parse_args();main(x.root,x.out)
