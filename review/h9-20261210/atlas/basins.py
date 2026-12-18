"""Generate the 12 frozen basin reviews from the research checkout, never from display PNGs."""
from pathlib import Path
import argparse, csv, json, math, sys
from datetime import datetime, timezone
import numpy as np
from osgeo import gdal, ogr, osr
from national import dump

P = Path(__file__).resolve().parent
BASE = P.parent
NAMES = {
 '02146285':'Stewart Creek', '02146211':'Irwin Creek', '0214645022':'Briar Creek',
 '02146348':'Coffey Creek', '0214295600':'Paw Creek', '02146600':'McAlpine Creek',
 '02142914':'Gum Branch', '02142900':'Long Creek', '02146670':'Four Mile Creek',
 '0212430293':'Reedy Creek', '06935850':'Creve Coeur Creek', '06936475':'Coldwater Creek',
 '07005000':'Maline Creek', '07010055':'Deer Creek', '07010061':'Two Mile Creek',
 '07010180':'Gravois Creek', '07019090':'Williams Creek', '07019150':'Grand Glaize · Manchester',
 '07019175':'Sugar Creek', '07019185':'Grand Glaize · Valley Park'
}


def rows(p):
    with p.open() as f:
        return list(csv.DictReader(f))


def table(p):
    records=rows(p)
    d={(r['shift_id'],r['site']):r for r in records}
    if len(d)!=len(records) or len(d)!=60:
        raise ValueError(f'Unexpected basin records in {p}')
    return d


def utc(s):
    t=datetime.fromisoformat(str(s).replace('Z','+00:00'))
    assert t.tzinfo==timezone.utc
    return int(t.timestamp())


def weights(geom, transform, shape, factor=40):
    # Supersample only the drainage's bounding rectangle, then apply latitude correction.
    x,dx,_,y,_,dy=transform
    assert dx>0 and dy<0
    g=ogr.CreateGeometryFromJson(json.dumps(geom))
    w,e,s,n=g.GetEnvelope()
    cols,rows=shape[1],shape[0]
    x0,x1=math.floor((w-x)/dx),math.ceil((e-x)/dx)
    y0,y1=math.floor((n-y)/dy),math.ceil((s-y)/dy)
    assert 0<=x0<x1<=cols and 0<=y0<y1<=rows
    ref=osr.SpatialReference()
    ref.ImportFromEPSG(4326)
    ref.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    data=ogr.GetDriverByName('Memory').CreateDataSource('')
    layer=data.CreateLayer('g',srs=ref,geom_type=g.GetGeometryType())
    feat=ogr.Feature(layer.GetLayerDefn())
    feat.SetGeometry(g)
    layer.CreateFeature(feat)
    mem=gdal.GetDriverByName('MEM').Create('',(x1-x0)*factor,(y1-y0)*factor,1,gdal.GDT_Byte)
    mem.SetProjection(ref.ExportToWkt())
    mem.SetGeoTransform((x+dx*x0,dx/factor,0,y+dy*y0,0,dy/factor))
    gdal.RasterizeLayer(mem,[1],layer,burn_values=[1])
    w=np.zeros(shape)
    w[y0:y1,x0:x1]=mem.ReadAsArray().reshape(y1-y0,factor,x1-x0,factor).mean(axis=(1,3))
    w*=np.cos(np.deg2rad(y+(np.arange(rows)[:,None]+.5)*dy))
    assert w.sum()>0
    return w/w.sum()


def average(field,w,mask=None):
    ok=np.isfinite(field)
    if mask is not None:
        ok &= mask
    coverage=w[ok].sum()
    return (round(float(np.average(field[ok],weights=w[ok])),5) if coverage>=.90 else None,
            round(float(coverage*100),4))


def terrain(geo,city):
    d=np.load(P/(city+'-slope.npz'))
    a=d['data'].astype(float)
    a[a<0]=np.nan
    w=weights(geo,d['transform'],a.shape)
    return average(100*a,w)


def grids(city, key, path, start):
    radar=np.load(path/'rain/fields'/(key+'.npz'))
    f=np.load(path/'forecast/fields'/(key+'.npz'))
    assert np.allclose(f['lat'],radar['lat']) and np.allclose(f['lon'],radar['lon'])
    lat,lon=f['lat'],f['lon']
    transform=[lon[0]-.005,.01,0,lat[0]+.005,0,-.01]
    times=list(map(utc,radar['valid_utc']))
    arrival=list(map(utc,radar['archive_utc']))
    rain=radar['mm'].astype(float)
    if city=='stl':
        prior=BASE/'charlotte-shifts/comparison'
        pre=json.loads((prior/'stl-source-receipts.json').read_text())[key]
        times=[utc(r['valid']) for r in pre]+times
        arrival=[utc(r['archive']) for r in pre]+arrival
        rain=np.concatenate([np.load(prior/'stl-prehistory.npz')[key],rain])
    assert len(times)==38 and all(t<=a for t,a in zip(times,arrival))
    assert times[-1]==start+21600 and np.all(np.diff(times)==900) and np.isfinite(rain).all()
    assert (rain>=0).all() and utc(radar['pass2_valid_utc'].item())==start+21600
    q,g,s=[f[k].astype(float) for k in ['qpf_in','ffg_in','signed_surplus_in']]
    mask=np.isfinite(s)
    assert np.allclose((q-g)[mask],s[mask],atol=1e-5)
    return transform, times, arrival, rain/25.4, radar['pass2_mm']/25.4, q,g,s,mask

def build(city,path):
    clt=city=='clt'
    flows=table(path/'flow/response.csv')
    basin=table(path/'evaluation/basins.csv')
    ground=table(path/'ground/context.csv')
    rainrefs=table(path/'rain/basins.csv')
    geometry=json.loads((path/('basins' if clt else 'rain')/'basins.geojson').read_text())['features']
    sites={r['site']:r for r in rows(path/('basins/stations.csv' if clt else 'flow/stations.csv'))}
    shapemap={f['properties']['site']:f['geometry'] for f in geometry}
    context={}
    for site,shape in sorted(shapemap.items()):
        slope,pct=terrain(shape,city)
        q=sites[site]
        context[site]=dict(name=NAMES[site],full=q['name'],geo=shape,point=[float(q['lon']),float(q['lat'])],
                           area=float(q['area_mi2']),slope=slope,slopeArea=pct)
    assert len(context)==10
    reports=rows(path/'impact/reports.csv')
    verified=table(path/'forecast/basin_forecast.csv') if clt else {}
    shifts=[]
    checks=[]
    for forecast in rows(path/'forecast/summary.csv'):
        key=forecast['shift_id']
        start=utc(forecast['start_utc'])
        assert utc(forecast['model_init'])==start-10800 and utc(forecast['ffg_internal_reference'])==start-21600
        assert utc(forecast['hrrr_latest_object_utc'])<start
        geo,times,recv,rain,obs,q,g,s,mask=grids(city,key,path,start)
        assert mask.sum()==int(forecast['eligible_cells'])
        assert int((mask & (obs>g)).sum())==int(forecast['common_positive_observed'])
        data={}
        for site,meta in context.items():
            ix=key,site
            r=basin[ix]
            groundrow=ground[ix]
            flow=flows[ix]
            assert groundrow['available_at_shift_start']=='1' and utc(groundrow['archive_created_utc'])<start
            assert utc(groundrow['analysis_valid_utc'])==start-7200
            assert min(float(groundrow[x]) for x in ['nwm_valid_pct','imperv_valid_pct'])>=90
            w=weights(meta['geo'],geo,g.shape)
            pass2=average(obs,w)[0]
            quarters=np.sum(rain*w[None,...],axis=(1,2))
            qpf,ffg,signed=[average(x,w,mask)[0] for x in (q,g,s)]
            area=average(s,w)[1]
            assert abs(float(r['event_depth'])-pass2)<.001
            assert abs(quarters[-24:].sum()-float(r['radar_sum']))<.001
            assert abs(quarters[-24:].max()-float(r['burst']))<.001
            if clt:
                assert abs(float(verified[ix]['eligibility_pct'])-area)<.02
                if signed is not None:
                    assert abs(float(verified[ix]['signed_in_eligible_area'])-signed)<.001
            peak=float(r['peak']) if r['eligible']=='1' else None
            if peak is not None:
                assert int(flow['count_nonapproved_response'])==0
                assert abs(peak-(float(flow['peak_q_cfs'])-float(flow['baseline_q_cfs']))/meta['area'])<.01
            data[site]=dict(sat=float(r['saturation']),imp=float(r['impervious']),qpf=qpf,ffg=ffg,
                signed=signed,coverage=area,soilCoverage=float(groundrow['nwm_valid_pct']),
                pass2=pass2,after=float(rainrefs[ix]['pass2_next6h_in']),
                radar=np.round(quarters,6).tolist(),peak=peak,peakTime=flow['peak_time_utc'],
                estimated='estimat' in flow['peak_qualifier'].lower(),edge=flow['last_30min_peak']=='1',
                reason=flow['exclusion'])
            checks.append(dict(city=city,shift=key,site=site,area_mi2=meta['area'],sat_pct=float(r['saturation']),
                         imperv_pct=float(r['impervious']),slope_pct=meta['slope'],terrain_valid_pct=meta['slopeArea'],
                         common_pct=area,qpf_in=qpf,ffg_in=ffg,surplus_in=signed,
                         pass2_in=pass2,radar_in=float(r['radar_sum']),burst_in=float(r['burst']),peak=peak,
                         estimated=int(data[site]['estimated']),edge=int(data[site]['edge'])))
        shifts.append(dict(key=key,start=start,valid=times,receipt=recv,sites=data,ffgModified=forecast['ffg_archive_last_modified'],
            reports=[dict(place=x['location'],date=x['impact_valid_utc'],issued=x['bulletin_issue_utc'],
                          link=x['first_bulletin'],point=[float(x['lon']),float(x['lat'])])
                     for x in reports if x['shift_id']==key]))
    assert len(shifts)==6 and len(checks)==60
    return dict(sites=context,shifts=shifts),checks

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('out',type=Path)
    out=cli.parse_args().out
    out.mkdir(exist_ok=True,parents=True)
    metros,checks={},[]
    for code,folder in [('stl','silent-shifts'),('clt','charlotte-shifts')]:
        obj,rows_=build(code,BASE/folder)
        metros[code]=obj
        checks.extend(rows_)
    dump(out/'cases.json',metros)
    with (P/'cases.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=checks[0],lineterminator='\n')
        w.writeheader()
        w.writerows(checks)
    print('basin shifts, valid terrain, forecast, and response:',len(checks),
          *(sum(r[k] is not None for r in checks) for k in ['slope_pct','surplus_in','peak']))


if __name__=='__main__':
    main()
