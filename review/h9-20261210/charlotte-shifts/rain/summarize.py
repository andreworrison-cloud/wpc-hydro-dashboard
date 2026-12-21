"""Local area-weighted basin exposures and metro attention workload for the frozen shifts. /usr/bin/python3."""
from pathlib import Path
import argparse,csv,json
import numpy as np
from osgeo import gdal,ogr,osr
from replay import Radar,ROOT,W,E,S,N,NC,NR,sec,iso,qualifies_mm
gdal.UseExceptions()
def write(name,rows):
    with (ROOT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
def rnum(x,n=5):return round(float(x),n) if np.isfinite(x) else ''
def polygon_weights(geometry,scale,lat):
 geom=ogr.CreateGeometryFromJson(json.dumps(geometry));x0,x1,y0,y1=geom.GetEnvelope()
 # Pad a single native cell; do not allocate a huge full-grid oversampled mask.
 if x0<W-1e-7 or x1>E+1e-7 or y0<S-1e-7 or y1>N+1e-7:raise ValueError(f'Partial basin: {geom.GetEnvelope()} outside {(W,E,S,N)}')
 c0,c1=max(0,int(np.floor((x0-W)*100))-1),min(NC,int(np.ceil((x1-W)*100))+1)
 r0,r1=max(0,int(np.floor((N-y1)*100))-1),min(NR,int(np.ceil((N-y0)*100))+1)
 s=osr.SpatialReference();s.ImportFromEPSG(4326);s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
 ds=ogr.GetDriverByName('Memory').CreateDataSource('');l=ds.CreateLayer('basin',srs=s,geom_type=geom.GetGeometryType());feature=ogr.Feature(l.GetLayerDefn());feature.SetGeometry(geom);l.CreateFeature(feature)
 dst=gdal.GetDriverByName('MEM').Create('',(c1-c0)*scale,(r1-r0)*scale,1,gdal.GDT_Byte)
 dst.SetGeoTransform((W+c0*.01,.01/scale,0,N-r0*.01,0,-.01/scale));dst.SetProjection(s.ExportToWkt());assert gdal.RasterizeLayer(dst,[1],l,burn_values=[1])==0
 weights=np.zeros((NR,NC),'f8');weights[r0:r1,c0:c1]=dst.ReadAsArray().reshape(r1-r0,scale,c1-c0,scale).mean((1,3))*np.cos(np.deg2rad(lat[r0:r1]))[:,None]; assert weights.sum()>0
 return weights
def sampling(grid,w):
 valid=np.isfinite(grid)&(w>0);frac=w[valid].sum()/w.sum()
 if frac<.9 or not valid.any():return float('nan'),float(frac),float('nan')
 return float(np.average(grid[valid],weights=w[valid])),float(frac),float(w[valid & qualifies_mm(grid,6.35)].sum()/w[valid].sum())
def main():
    basins=json.loads((ROOT.parent/'basins/basins.geojson').read_text());ss=list(csv.DictReader((ROOT.parent/'cohort/shifts.csv').open()))
    lat=np.round(N-(.5+np.arange(NR))*.01,3)
    weights={f['properties']['site']:polygon_weights(f['geometry'],40,lat) for f in basins['features']}
    assert 2<=len(weights)<=10
    exposed=[];series=[];work=[];mins=[]
    for row in ss:
        sid=row['shift_id'];rad=Radar(sid);start=sec(row['start_utc']);end=sec(row['end_utc'])
        with np.load(ROOT/'fields'/f'{sid}.npz') as z:p=z['pass2_mm'];pt=z['pass2_archive_utc'].item();f=z['pass2_next6h_mm'];ft=z['pass2_next6h_archive_utc'].item()
        idxs=np.where((rad.valid>start)&(rad.valid<=end))[0];assert len(idxs)==24
        for site,w in weights.items():
            vals=[sampling(rad.mm[i],w) for i in range(len(rad.valid))];shiftmeans=np.array([vals[i][0] for i in idxs]);cover=np.array([vals[i][1] for i in idxs])
            rolling={n:np.full(len(rad.valid),np.nan) for n in (4,12)}
            for n in rolling:
                for i in range(n-1,len(rad.valid)):
                    native=np.sum(rad.mm[i-n+1:i+1],axis=0);rolling[n][i]=sampling(native,w)[0]/25.4
            for i,(v,c,area) in enumerate(vals):
                series.append(dict(shift_id=sid,site=site,valid_utc=rad.valid_utc[i],archive_utc=rad.archive_utc[i],basin_mean_15min_in=rnum(v/25.4),valid_area_fraction=rnum(c,6),qualifying_area_fraction_of_valid=rnum(area,6),**{f'rolling_{n//4}h_basin_mean_in':rnum(rolling[n][i]) for n in (4,12)},**{f'rolling_{n//4}h_first_archive_utc':iso(np.max(rad.archive[i+1-n:i+1])) if i>=n-1 and np.isfinite(rad.archive[i+1-n:i+1]).all() else '' for n in (4,12)}))
            extra={}
            for n in rolling:
                # Require every candidate available for maxima of windows with complete temporal support within shift.
                in_shift=idxs[n-1:];rwin=rolling[n][in_shift];rk=in_shift[int(np.argmax(rwin))] if np.isfinite(rwin).all() else None
                extra.update({f'peak_basin_mean_{n//4}h_in':rnum(rolling[n][rk]) if rk is not None else '',f'peak_{n//4}h_valid_utc':rad.valid_utc[rk] if rk is not None else '',f'peak_{n//4}h_archive_utc':iso(np.max(rad.archive[rk+1-n:rk+1])) if rk is not None else ''})
            pmean,pcover,_=sampling(p,w);fmean,fcover,_=sampling(f,w);rsum,rcov,_=sampling(np.sum(rad.mm[idxs],axis=0),w)
            ok=np.isfinite(shiftmeans).all();i_peak=idxs[int(np.argmax(shiftmeans))] if ok else None
            exposed.append(dict(shift_id=sid,site=site,pass2_6h_in=rnum(pmean/25.4),pass2_valid_area_fraction=rnum(pcover,6),pass2_archive_utc=pt,pass2_next6h_in=rnum(fmean/25.4),pass2_next6h_valid_area_fraction=rnum(fcover,6),pass2_next6h_archive_utc=ft,radar_sum_6h_in=rnum(rsum/25.4),radar_sum_common_area_fraction=rnum(rcov,6),peak_basin_mean_15min_in=rnum(shiftmeans.max()/25.4) if ok else '',peak_15min_valid_utc=rad.valid_utc[i_peak] if ok else '',peak_15min_archive_utc=rad.archive_utc[i_peak] if ok else '',quarter_hours_valid=int(np.isfinite(shiftmeans).sum()),min_quarter_hour_valid_area_fraction=rnum(cover.min(),6),**extra))
        counts=dict(latest=0,age30=0,age60=0,h1=0,h3=0);validct=0;unknownmins=0;cellcount=NC*NR;ever={k:np.zeros((NR,NC),bool) for k in counts};latest_lag=[]
        for m in range(360):
            t=start+m*60;cue,good,v=rad.at(t);vcount=int(good.sum());validct+=vcount;unknownmins+=vcount<cellcount;exact={k:int((c&good).sum()) for k,c in cue.items()}
            for k,n in exact.items():counts[k]+=n;ever[k]|=cue[k]&good
            mins.append(dict(shift_id=sid,utc=iso(t),radar_valid_utc=v,valid_cells=vcount,**exact))
            if v:latest_lag.append((t-sec(v))/60)
        work.append(dict(shift_id=sid,possible_cell_minutes=360*cellcount,available_cell_minutes=validct,minutes_with_any_unknown=int(unknownmins),**{k+'_cell_minutes':n for k,n in counts.items()},**{k+'_pct_of_available':rnum(100*n/validct,3) if validct else '' for k,n in counts.items()},**{k+'_ever_cells':int(a.sum()) for k,a in ever.items()},latest_valid_max_age_minutes=max(latest_lag,default='')))
    write('basins.csv',exposed);write('basin-rain-series.csv',series);write('workload.csv',work);write('minute-counts.csv',mins)
    screen={(r['shift_id'],r['site']):r for r in csv.DictReader((ROOT.parent/'cohort/screen-basins.csv').open())}
    diffs=[abs(float(r['pass2_6h_in'])-float(screen[r['shift_id'],r['site']]['mean_in'])) for r in exposed if r['pass2_6h_in']!='' and screen[r['shift_id'],r['site']]['mean_in']!='']
    assert len(diffs)==len(exposed) and max(diffs)<0.003,(len(diffs),max(diffs))
    (ROOT/'cohort-crosscheck.json').write_text(json.dumps(dict(compared_basin_shift_totals=len(diffs),maximum_absolute_difference_inches=max(diffs),method='Independent crop footprint extraction, parent screening crop vs retained desk crop, same source and 40x40 fractional polygon weighting'),indent=1)+'\n')
    print('Wrote',len(exposed),'basin and',len(mins),'clock rows')
if __name__=='__main__':main()
