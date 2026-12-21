#!/usr/bin/env python3
"""H9/HRI/ERP prospective bridge; no fitted score, no future outcomes.
Run: /usr/bin/python3 bridge.py INPUT_DIR OUTPUT_DIR
Inputs are the frozen research artifacts described in README.md.
"""
import sys, os, csv, json, gzip, zipfile, hashlib, collections, math
from pathlib import Path
from datetime import datetime, timezone
import numpy as np
from osgeo import gdal, ogr, osr
from scipy.spatial import cKDTree
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize, TwoSlopeNorm
from matplotlib.path import Path as MplPath
gdal.UseExceptions()
P=Path(sys.argv[1]); O=Path(sys.argv[2]); O.mkdir(parents=True,exist_ok=True)
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def jwrite(p,x): p.write_text(json.dumps(x,indent=2,allow_nan=False)+"\n")
def csvwrite(p,rows):
    if not rows: return
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,keys);w.writeheader();w.writerows(rows)
def srs(i):
    a=osr.SpatialReference();a.ImportFromEPSG(i);a.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);return a
W=srs(4326); A=srs(5070); wa=osr.CoordinateTransformation(W,A); aw=osr.CoordinateTransformation(A,W)
def geom(g): return ogr.CreateGeometryFromJson(json.dumps(g))
def point(x,y):
    g=ogr.Geometry(ogr.wkbPoint);g.AddPoint_2D(float(x),float(y));return g
def box(b):
    x,y,X,Y=b
    return geom({'type':'Polygon','coordinates':[[[x,y],[X,y],[X,Y],[x,Y],[x,y]]]})
def safe(g): return g if g.IsValid() else g.MakeValid()
def union(gs):
    it=iter(gs);g=next(it).Clone()
    for x in it:g=g.Union(x)
    return g
M=json.loads((P/'prospective/case_manifest.json').read_text())
boxes={i+2:box(b) for i,b in enumerate(M['scope']['fixed_wsen_boxes'].values())}
eros=collections.defaultdict(list)
with zipfile.ZipFile(P/'prospective/evidence/ERO_20261221T1353Z_sources.zip') as z:
    for e in M['outlook_editions']:
        if e['day'] not in boxes: continue
        raw=z.read(e['geometry_member']);assert hashlib.sha256(raw).hexdigest()==e['geometry_sha256']
        for f in json.loads(raw)['features']:
            if f['properties']['dn']>0: eros[e['day']].append((f['properties']['dn'],safe(geom(f['geometry']))))
support={d:union([b]+[g for _,g in eros[d]]) for d,b in boxes.items()}
def cat(d,g): return max([k for k,e in eros[d] if e.Intersects(g)] or [0])
def phases(g):return [d for d in boxes if support[d].Intersects(g)]
# Full-resolution numerical maps, with paired hourly maximum taken from native product.
models={}; hashes={}
for m in ('hrrr','rrfs'):
    f=np.load(P/f'{m}_fields.npz'); d=np.load(P/f'{m}_delta.npz')
    for k in ('lat','lon','mask'): assert np.array_equal(f[k],d[k],equal_nan=True)
    if models: 
        assert np.array_equal(lat,f['lat'],equal_nan=True) and np.array_equal(lon,f['lon'],equal_nan=True)
    lat,lon=f['lat'],f['lon']
    h,e,delta=f['hri_forced_maximum'],f['erp_forced_maximum'],d['erp_minus_hri_maximum']
    valid=f['mask'] & np.isfinite(h)&np.isfinite(e)&np.isfinite(delta)&(f['hri_forced_sample_count']==25)&(f['erp_forced_sample_count']==25)&(d['erp_minus_hri_sample_count']==25)
    tt=d['erp_minus_hri_peak_epoch_s']
    for a in ('fields.npz','delta.npz','sample.csv.gz'):hashes[f'{m}_{a}']=sha(P/f'{m}_{a}')
    anchor=next(a for a in M['anchor_forecasts'] if a['model'].lower()==m)
    for a,k in [('fields.npz','absolute_fields_metadata'),('delta.npz','delta_npz'),('sample.csv.gz','native_feature_sample')]:
        assert hashes[f'{m}_{a}']==anchor[k]['sha256']
    models[m]=dict(h=h,e=e,d=delta,valid=valid,t=tt)
common=models['hrrr']['valid']&models['rrfs']['valid']
# EPSG:5070 quadrature of archived basin polygons; nearest native center, not interpolated.
# Limit native search to bounding Gulf +/- two degrees; use actual native grid coordinates.
near=(lon>=-103)&(lon<=-81)&(lat>=21)&(lat<=38)
idx=np.flatnonzero(near.ravel())
xy=np.array(wa.TransformPoints(np.column_stack([lon.ravel()[idx],lat.ravel()[idx]]).tolist()))[:,:2]
tree=cKDTree(xy)
# Source selection from original 13:16 UTC artifact, content-addressed, verified.
SPORT={'rsm0_10':'26da25cc00b1dc5229abc8a49bdc96ead0037ca20839bd07a07c71ee30ba2eaa',
       'previous_rsm0_10':'f18fc08c7f6006639678fce0949a91aaf58ed1bd5f21b823024239cd58d772d2',
       'rsm0_200_change7d':'8881bd0c3c396fdaa45c11fcc1e2f2dc61b72da998d74693d32b317d0e7671bd'}
rasters={}; sreceipts={}
with zipfile.ZipFile(P/'sport_13Z.zip') as z:
    index=json.loads(z.read('index.json'))
    for key,h in SPORT.items():
        b=z.read(h+'.tif');assert hashlib.sha256(b).hexdigest()==h
        rec=index[h];assert rec['retrieved_at']<'2026-12-21T14:27:46'
        sreceipts[key]=rec
        path='/vsimem/'+h+'.tif';gdal.FileFromMemBuffer(path,b);ds=gdal.Open(path)
        ar=ds.ReadAsArray().astype('float32');band=ds.GetRasterBand(1);nodata=band.GetNoDataValue()
        if nodata is not None:ar[ar==nodata]=np.nan
        ar[(ar<-100)|(ar>100)]=np.nan
        g=ds.GetGeoTransform(); proj=osr.SpatialReference();proj.ImportFromWkt(ds.GetProjection());proj.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
        assert proj.IsSame(W),proj.ExportToWkt()
        assert g[2]==g[4]==0
        rasters[key]=(ar,g)
jwrite(O/'sport_receipts.json',sreceipts)
def ras_sample(key,ll):
    ar,g=rasters[key];x=np.floor((ll[:,0]-g[0])/g[1]).astype(int);y=np.floor((ll[:,1]-g[3])/g[5]).astype(int)
    ok=(x>=0)&(x<ar.shape[1])&(y>=0)&(y<ar.shape[0]); a=np.full(len(ll),np.nan)
    a[ok]=ar[y[ok],x[ok]];return a
def stats(a): 
    ok=np.isfinite(a);return (float(ok.mean()),float(np.mean(a[ok])) if ok.mean()>=.9 else None)
H=json.loads((P/'h9_desk_data.json').read_text())
# Land-only scope using the frozen archived CONUS state polygons, not the soil-validity mask.
states=[safe(geom(s['geometry'])) for s in H['states']]
def on_land(p): return any(g.Intersects(p) for g in states)
groups=collections.defaultdict(list)
for r in H['rows']:
    if r['scope']=='gauge basin': groups[r['region']+'|'+r['site']].append(r)
basins=[]; geoms={}
for k,rows in sorted(groups.items()):
    if k not in H['geometry']:continue
    g=safe(geom(H['geometry'][k])); ps=phases(g)
    if not ps:continue
    r=rows[0]
    vals={}
    for field in ('area','imperv','slope'):
        vs={float(x[field]) for x in rows if x.get(field) is not None}
        vals[field]=next(iter(vs)) if len(vs)==1 else None
    if vals['area'] is None or not .5<=vals['area']<=200:continue
    q=g.Clone();q.Transform(wa);am=q.GetArea()/2589988.110336
    if am<=0:continue
    cent=g.Centroid()
    out=dict(key=k,station= r['site'].removeprefix('USGS-'),name=r['name'],area_mi2=vals['area'],geometry_mi2=round(am,4),geometry_area_ratio=am/vals['area'],impervious_pct=vals['imperv'],slope_pct=vals['slope'],phases=';'.join(map(str,ps)),centroid_lon=cent.GetX(),centroid_lat=cent.GetY(),static_source='H9 v6 archived research basin',soil_historical_reused=False,burn_current_status='not assessed')
    for d in boxes:out[f'day{d}_ero_intersection']=cat(d,g)
    if not .9<=am/vals['area']<=1.1:
        out['status']='geometry area outside 10% tolerance';basins.append(out);continue
    geoms[k]=g
    # 250m equal-area centers; flag geometry/area raster support
    step=250;x,X,y,Y=q.GetEnvelope();x=math.floor(x/step)*step;Y=math.ceil(Y/step)*step
    nx=math.ceil((X-x)/step);ny=math.ceil((Y-y)/step)
    mem=gdal.GetDriverByName('MEM').Create('',nx,ny,1,gdal.GDT_Byte);mem.SetGeoTransform((x,step,0,Y,0,-step));mem.SetProjection(A.ExportToWkt())
    src=ogr.GetDriverByName('Memory').CreateDataSource('');ly=src.CreateLayer('p',A,geom_type=ogr.wkbUnknown);ft=ogr.Feature(ly.GetLayerDefn());ft.SetGeometry(q);ly.CreateFeature(ft);gdal.RasterizeLayer(mem,[1],ly,burn_values=[1])
    yy,xx=np.where(mem.ReadAsArray()==1)
    if not len(xx):out['status']='no quadrature centers';basins.append(out);continue
    out['quadrature_count']=len(xx);out['quadrature_area_ratio']=float(len(xx)*step**2/q.GetArea())
    if not .9<=out['quadrature_area_ratio']<=1.1:out['status']='quadrature area outside 10% tolerance';basins.append(out);continue
    coords=np.column_stack([x+(xx+.5)*step,Y-(yy+.5)*step]);ll=np.array(aw.TransformPoints(coords.tolist()))[:,:2]
    cur=ras_sample('rsm0_10',ll);prev=ras_sample('previous_rsm0_10',ll);deep=ras_sample('rsm0_200_change7d',ll)
    for key,data in [('sport_rsm0_10_pct',cur),('sport_rsm0_10_24h_change_pp',cur-prev),('sport_rsm0_200_7d_change_pp',deep)]:
        out[key+'_coverage'],out[key]=stats(data)
    out['status']='landscape context only'
    if 2 in ps:
        dist,i=tree.query(coords);ids=idx[i];valid=(dist<=3000)&common.ravel()[ids]
        out['native_cells_total']=int(len(np.unique(ids)));out['native_cells_common']=int(len(np.unique(ids[valid])));out['native_common_coverage']=float(valid.mean())
        out['subnative_basin_area']=am*2589988.110336<9e6
        if valid.mean()>=.9:
            out['status']='paired D2 common coverage'
            for m,ds in models.items():
                for v in ('h','e','d'):
                    z=ds[v].ravel()[ids[valid]]
                    out[f'{m}_{v}_mean_cell_time_max']=float(z.mean());out[f'{m}_{v}_max_cell_time_max']=float(z.max())
                vd=ds['d'].ravel()[ids[valid]]
                for thresh in (.5,1,2):out[f'{m}_delta_ge_{thresh}_area_fraction']=float(np.mean(vd>=thresh))
        else:out['status']='D2 incomplete common native coverage; context retained'
    basins.append(out)
csvwrite(O/'basin_bridge.csv',basins)
jwrite(O/'basins.geojson',{'type':'FeatureCollection','features':[{'type':'Feature','properties':{'key':k},'geometry':json.loads(g.ExportToJson())} for k,g in geoms.items()]})
# Candidate camera roster: full predeclared support, not filtered on forecast score.
cams=[]; counts={}; cc=collections.Counter()
for c in csv.DictReader(open(P/'cameras/public_camera_inventory.csv')):
    try: p=point(float(c['longitude']),float(c['latitude']))
    except ValueError:continue
    ps=phases(p)
    if not ps:continue
    out=dict(c);out['phases']=';'.join(map(str,ps));out['same_station_basin_keys']=';'.join(b['key'] for b in basins if b['station']==c['nwis_id_unverified'])
    out['camera_point_contained_in_same_id_basin']=';'.join(b['key'] for b in basins if b['station']==c['nwis_id_unverified'] and b['key'] in geoms and geoms[b['key']].Intersects(p))
    out['contained_in_other_prior_basins']=';'.join(k for k,g in geoms.items() if g.Intersects(p) and k not in out['same_station_basin_keys'].split(';'))
    out['outcome']='PENDING'; out['stage_join_status']='NWIS ID unverified; confirm site and stage timestamps separately'
    for d in boxes:out[f'day{d}_ero_category']=cat(d,p)
    for d in ps:
        cc[(d,'candidates')]+=1
        if out[f'day{d}_ero_category']>0:cc[(d,'inside_ero')]+=1
        try:
            if float(c['age_hours'])<=1:cc[(d,'recent_1h')]+=1
        except ValueError:pass
    cams.append(out)
csvwrite(O/'camera_candidates.csv',cams)
# Sparse hourly data QA: resolve native coordinate by nearest grid point with sub-30m tolerance.
# This is a point-only sample, not an hourly basin field.
samples={};sample_qc={}
for m in models:
    records={}
    with gzip.open(P/f'{m}_sample.csv.gz','rt') as f:
        for r in csv.DictReader(f):
            if not (r['is_native']=='True' and 24<=int(r['lead_hour'])<=48 and r['score_hri'] and r['score_erp']):continue
            key=(r['idx'],int(r['lead_hour']))
            if key in records: raise ValueError('duplicate native sample '+str(key))
            records[key]=r
    samples[m]=records
shared=set(samples['hrrr'])&set(samples['rrfs']); hourly=[]
for key in sorted(shared,key=lambda t:(int(t[0]),t[1])):
    a,b=samples['hrrr'][key],samples['rrfs'][key]
    assert abs(float(a['lat'])-float(b['lat']))<1e-5 and abs(float(a['lon'])-float(b['lon']))<1e-5
    x,y=float(a['lon']),float(a['lat'])
    if not -103<=x<=-81 or not 21<=y<=38:continue
    p=point(x,y)
    if not support[2].Intersects(p) or not on_land(p):continue
    px,py,_=wa.TransformPoint(x,y);dist,i=tree.query([px,py])
    if dist>30:continue
    ii=idx[i];rec=dict(idx=key[0],lead=key[1],lon=x,lat=y,day2_ero=cat(2,p),grid_distance_m=float(dist),basins=';'.join(k for k,g in geoms.items() if g.Intersects(p)))
    for m,r in [('hrrr',a),('rrfs',b)]:
        h,e=float(r['score_hri']),float(r['score_erp']);d=e-h
        rec.update({m+'_hri':h,m+'_erp':e,m+'_delta':d,m+'_delta_native_window_max':float(models[m]['d'].ravel()[ii])})
    hourly.append(rec)
csvwrite(O/'sparse_hourly_paired.csv',hourly)
threshold=[]
for m in models:
    for scope in ('full_D2_support','inside_frozen_ERO','outside_frozen_ERO'):
        for lo,hi in [(-math.inf,1),(1,2),(2,3),(3,math.inf)]:
            sel=[r for r in hourly if lo<=r[m+'_hri']<hi and (scope=='full_D2_support' or (r['day2_ero']>0)==(scope=='inside_frozen_ERO'))]
            threshold.append(dict(model=m,scope=scope,hri_bin=f'{lo} to <{hi}',point_hours=len(sel),points=len({r['idx'] for r in sel}),delta_ge_0_5=sum(r[m+'_delta']>=.5 for r in sel),delta_ge_1=sum(r[m+'_delta']>=1 for r in sel),delta_ge_2=sum(r[m+'_delta']>=2 for r in sel)))
csvwrite(O/'sparse_hri_conditioned.csv',threshold)
# Metadata only; confirm pre-cutoff, no numeric FFG in workflow artifacts.
ffg={}
for m,cut in [('hrrr','2026-12-21T14:27:46'),('rrfs','2026-12-21T17:43:55')]:
    with zipfile.ZipFile(P/f'ffg_{m}.zip') as z:
        meta=json.loads(z.read('rfc_ffg_ingest/public/metadata.json'));req=meta['last_attempt']['source_request'];assert req['retrieved_at']<cut
        ffg[m]={'metadata':meta,'numeric_members':sum(n.endswith(('.tif','.g2','.grib2','.npz')) for n in z.namelist()),'status':'provenance only; not compared to QPF'}
jwrite(O/'ffg_receipts.json',ffg)
# Figures in WGS84, original state geometry, with no invented coast/sea value masking.
def draw(ax,g,**kw):
    if g.GetGeometryName() in ('POLYGON','MULTIPOLYGON','GEOMETRYCOLLECTION'):
        if g.GetGeometryName()=='POLYGON':
            for i in range(g.GetGeometryCount()):
                a=np.array(g.GetGeometryRef(i).GetPoints());ax.plot(a[:,0],a[:,1],**kw)
        else:
            for i in range(g.GetGeometryCount()):draw(ax,g.GetGeometryRef(i),**kw)
def background(ax,extent):
    for s in H['states']:draw(ax,geom(s['geometry']),color='#334155',lw=.7,zorder=4)
    ax.set(xlim=extent[:2],ylim=extent[2:],xlabel='Longitude',ylabel='Latitude');ax.set_aspect(1/math.cos(math.radians(sum(extent[2:])/2)))
    ax.grid(alpha=.12)
def overlay(ax,d):
    for k,g in eros[d]:draw(ax,g,color={1:'#167442',2:'#d5a007',3:'#c0392b'}[k],lw=1.8,zorder=6)
def basin_overlay(ax,d):
    for b in basins:
        if str(d) in b['phases'].split(';') and b['key'] in geoms:draw(ax,geoms[b['key']],color='#171717',lw=.8,zorder=7)
extent=(-100,-84,24,35.5)
irow,icol=np.where(near); sl=(slice(irow.min(),irow.max()+1),slice(icol.min(),icol.max()+1))
# Mask off-CONUS native model cells for the hydrologic view (not for raw product QA).
llflat=np.column_stack([lon[sl].ravel(),lat[sl].ravel()])
def polygon_mask(g):
    if g.GetGeometryName()=='POLYGON':
        yes=MplPath(np.array(g.GetGeometryRef(0).GetPoints())[:,:2]).contains_points(llflat)
        for k in range(1,g.GetGeometryCount()):yes &= ~MplPath(np.array(g.GetGeometryRef(k).GetPoints())[:,:2]).contains_points(llflat)
        return yes
    yes=np.zeros(len(llflat),bool)
    for k in range(g.GetGeometryCount()):yes |= polygon_mask(g.GetGeometryRef(k))
    return yes
land=np.zeros(len(llflat),bool)
for g in states:
    x,X,y,Y=g.GetEnvelope()
    if X>=-103 and x<=-81 and Y>=21 and y<=38:land |= polygon_mask(g)
land=land.reshape(lon[sl].shape)
fig,axes=plt.subplots(2,2,figsize=(15,10),layout='constrained')
for ax,m in zip(axes[0],models):
    v=np.where(common[sl]&land,models[m]['d'][sl],np.nan); im=ax.pcolormesh(lon[sl],lat[sl],v,shading='nearest',cmap='RdBu_r',norm=TwoSlopeNorm(vmin=-1,vcenter=0,vmax=2.7),rasterized=True)
    background(ax,extent);overlay(ax,2);basin_overlay(ax,2);ax.set_title(m.upper()+': maximum simultaneous ERP − HRI',fontweight='bold')
    fig.colorbar(im,ax=ax,shrink=.8,label='Index units (not probability)')
ar,g=rasters['rsm0_10']; xx=g[0]+g[1]*np.arange(ar.shape[1]+1);yy=g[3]+g[5]*np.arange(ar.shape[0]+1)
for ax,v,title,cmap,lim,label in [(axes[1,0],ar,'Antecedent shallow RSM • 21 Dec 00Z','YlGnBu',(0,100),'RSM (%)'),(axes[1,1],rasters['rsm0_200_change7d'][0],'Antecedent deep RSM • 7-day change','BrBG',(-15,15),'Percentage points')]:
    im=ax.pcolormesh(xx,yy,v,shading='flat',cmap=cmap,vmin=lim[0],vmax=lim[1],rasterized=True);background(ax,extent);overlay(ax,2);basin_overlay(ax,2);ax.set_title(title,fontweight='bold');fig.colorbar(im,ax=ax,shrink=.8,label=label)
fig.suptitle('H9 research bridge • Gulf Coast / Lower Mississippi Valley\n12Z 21 Dec HRRR & RRFS | Day 2 valid 12Z 22–12Z 23 Dec 2026 | frozen ERO outlines',fontsize=17,fontweight='bold')
fig.savefig(O/'day2_bridge.png',dpi=180);plt.close(fig)
fig,axes=plt.subplots(2,3,figsize=(18,10),layout='constrained')
for row,(m,ds) in enumerate(models.items()):
    for col,(var,title) in enumerate([('h','HRI'),('e','ERP'),('d','Simultaneous ERP − HRI')]):
        ax=axes[row,col]; v=np.where(common[sl]&land,ds[var][sl],np.nan)
        cmap='YlOrRd' if var!='d' else 'RdBu_r'
        norm=Normalize(0,5) if var!='d' else TwoSlopeNorm(vmin=-1,vcenter=0,vmax=2.7)
        im=ax.pcolormesh(lon[sl],lat[sl],v,shading='nearest',cmap=cmap,norm=norm,rasterized=True)
        background(ax,extent);overlay(ax,2);basin_overlay(ax,2);ax.set_title(f'{m.upper()} • {title}',fontweight='bold');fig.colorbar(im,ax=ax,shrink=.8,label='Index units',extend='max')
fig.suptitle('HRI / ERP / paired difference • native pointwise 24-hour maxima\n12Z 21 Dec 2026 | Day 2 valid 12Z 22–12Z 23 Dec | shared full hourly support | land only',fontsize=17,fontweight='bold')
fig.savefig(O/'day2_meteorology.png',dpi=150);plt.close(fig)
fig,axes=plt.subplots(1,3,figsize=(18,7),layout='constrained')
for ax,d in zip(axes,boxes):
    b=list(M['scope']['fixed_wsen_boxes'].values())[d-2]; x,X,y,Y=support[d].GetEnvelope(); ext=(x-.2,X+.2,y-.2,Y+.2)
    background(ax,ext);overlay(ax,d);basin_overlay(ax,d)
    sel=[c for c in cams if str(d) in c['phases'].split(';')]
    for flag,col,label in [(False,'#94a3b8','Outside frozen ERO'),(True,'#e56b24','Inside frozen ERO')]:
        s=[c for c in sel if (c[f'day{d}_ero_category']>0)==flag]
        ax.scatter([float(c['longitude']) for c in s],[float(c['latitude']) for c in s],s=13,c=col,edgecolors='white',linewidths=.3,zorder=5,label=label)
    ax.set_title(f'Day {d} • {len(sel)} camera candidates\n{cc[d,"inside_ero"]} within frozen ERO',fontweight='bold')
axes[0].legend(loc='lower left',fontsize=8)
fig.suptitle('Prospective USGS public-camera roster • not a flood outcome map\nInventory snapshot 21 Dec 2026 16:32 UTC | green: Marginal; gold: Slight | black: prior H9 basin outlines',fontsize=15,fontweight='bold')
fig.savefig(O/'camera_phases.png',dpi=180);plt.close(fig)
# Summary
qa=[]
for m in models:
    violations=[r[m+'_delta']-r[m+'_delta_native_window_max'] for r in hourly if math.isfinite(r[m+'_delta_native_window_max'])]
    qa.append({'model':m,'all_shared_sparse_D2_point_hours':len(shared),'regional_land_matched_point_hours':len(hourly),'regional_unique_points':len({r['idx'] for r in hourly}),'max_sample_minus_windowmax':max(violations) if violations else None,'violations_above_0_0001':sum(v>1e-4 for v in violations)})
summary={'case_id':M['case_id'],'source_hashes':hashes,'h9_desk_html_sha256':sha(P/'h9_landscape.html'),'sport_archive_sha256':sha(P/'sport_13Z.zip'),'basins':len(basins),'basin_status':dict(collections.Counter(b['status'] for b in basins)),'basins_by_phase':{str(d):sum(str(d) in b['phases'].split(';') for b in basins) for d in boxes},'numeric_d2_basins':sum(b['status']=='paired D2 common coverage' for b in basins),'camera_unique':len(cams),'camera_by_phase':{str(d):{k:cc[d,k] for k in ('candidates','inside_ero','recent_1h')} for d in boxes},'camera_same_id_candidate':sum(bool(c['same_station_basin_keys']) for c in cams),'camera_same_id_contains':sum(bool(c['camera_point_contained_in_same_id_basin']) for c in cams),'sample_point_hours_in_prior_basins':sum(bool(r['basins']) for r in hourly),'sparse_QA':qa,'FFG_numeric_available':False,'QPF_numeric_available':False,'outcomes':'pending; no validation or skill claim'}
jwrite(O/'summary.json',summary)
print(json.dumps(summary,indent=2))
