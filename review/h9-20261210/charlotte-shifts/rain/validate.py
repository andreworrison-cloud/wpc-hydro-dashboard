"""Cross-decoder and as-of replay checks, with an original GRIB for both products per shift.
Requires NumPy + eccodes Python and network. API caveat: archive modification time is a public-archive proxy only."""
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
from urllib.request import urlopen,Request
import csv,gzip,hashlib,json,collections,os
from pathlib import Path
import numpy as np
import eccodes as ec
from replay import Radar,ROOT,sec,iso,NC,NR
def main():
    doc=json.loads((ROOT/'sources.json').read_text());rows=list(csv.DictReader((ROOT.parent/'cohort/shifts.csv').open()));shifts={s['shift_id']:s for s in rows};src=doc['objects']
    # One middle-of-shift frame and the post-shift verification total in each shift.
    chosen=[j for j in src if not j.get('missing') and (j['product'].endswith('Pass2') or sec(j['valid_utc'])==sec(shifts[j['shift_id']]['start_utc'])+3*3600)]
    def check(j):
        with np.load(ROOT/'fields'/(j['shift_id']+'.npz')) as z:
            yy=z['lat'];xx=z['lon'];a=(z['pass2_mm'] if z['pass2_valid_utc'].item()==j['valid_utc'] else z['pass2_next6h_mm']) if j['product'].endswith('Pass2') else z['mm'][z['valid_utc']==j['valid_utc']][0]
        with urlopen(Request(doc['origin']+j['key'],headers={'User-Agent':'WPC-Hydro-DeskQC'}),timeout=40) as request:raw=request.read()
        assert hashlib.sha256(raw).hexdigest()==j['source_sha256_gz'];g=ec.codes_new_from_message(gzip.decompress(raw))
        try:
            nx,ny,scan=[ec.codes_get(g,k) for k in ('Ni','Nj','scanningMode')]
            assert (nx,ny,scan)==(7000,3500,0)
            startlon=(ec.codes_get(g,'longitudeOfFirstGridPointInDegrees')+180)%360-180;startlat=ec.codes_get(g,'latitudeOfFirstGridPointInDegrees');dlon=ec.codes_get(g,'iDirectionIncrementInDegrees');dlat=ec.codes_get(g,'jDirectionIncrementInDegrees')
            points=[(1,1),(1,NC-2),(NR-2,1),(NR-2,NC-2),np.unravel_index(np.nanargmax(a),a.shape),(14,21),(28,35)]
            grid=[round((startlat-yy[r])/dlat)*nx+round((xx[c]-startlon)/dlon) for r,c in points]
            values=np.asarray(ec.codes_get_double_elements(g,'values',grid));vals=np.array([a[r,c] for r,c in points]);values[values<0]=np.nan
            assert np.allclose(values,vals,rtol=0,atol=.001,equal_nan=True),(j['key'],grid,values,vals)
        finally:ec.codes_release(g)
        return dict(shift=j['shift_id'],product=j['product'],valid=j['valid_utc'],points=len(points),maximum_abs_mm=round(float(np.nanmax(np.abs(values-vals))),6))
    with ThreadPoolExecutor(2) as ex:spatial=list(ex.map(check,chosen))
    rr={};counts={}
    for sh in rows:
        start=sec(sh['start_utc']);rad=Radar(sh['shift_id']);q=np.zeros((5,NR,NC),dtype=int);common=0;max_age=-1
        for minute in range(360):
            t=start+minute*60;cu,ok,newest=rad.at(t);q+=[cu[k]&ok for k in ('latest','age30','age60','h1','h3')];common+=ok.sum()
            cand=(rad.archive<=t)&(rad.valid<=t)
            if newest:assert sec(newest)==max(rad.valid[cand]);max_age=max(max_age,(t-sec(newest))/60)
            assert np.all((cu['latest']&ok)<=(cu['age30']&ok)) and np.all((cu['age30']&ok)<=(cu['age60']&ok))
        counts[sh['shift_id']]=dict(zip(('latest_cell_minutes','age30_cell_minutes','age60_cell_minutes','h1_cell_minutes','h3_cell_minutes'),map(int,q.sum(axis=(1,2)))));counts[sh['shift_id']]['available_cell_minutes']=int(common)
        qlag=[sec(a)-sec(v) for a,v in zip(rad.archive_utc,rad.valid_utc) if a]
        rr[sh['shift_id']]=dict(native_q15_frame_count=len(qlag),q15_archive_lag_seconds_min_median_max=np.percentile(qlag,[0,50,100]).tolist(),num_missing_frames=len(rad.archive_utc)-len(qlag),q15_crop_missing_pixel_frames=int((~np.isfinite(rad.mm)).sum()),maximum_age_in_valid_desk_record_minutes=max_age,**counts[sh['shift_id']])
    # Independent scalar accumulation reconstruction: select records by absolute valid timestamps,
    # not by the contiguous vector slices in replay.py. Check each clock at three fixed locations.
    scalar_checks=0
    for sh in rows:
        start=sec(sh['start_utc']);rad=Radar(sh['shift_id']);validkeys={int(t):i for i,t in enumerate(rad.valid)}
        for minute in range(360):
            t=start+minute*60;cu,ok,newest=rad.at(t)
            if not newest:continue
            for r,c in [(8,19),(32,32),(51,46)]:
                if not ok[r,c]:continue
                for n,thr,key in [(4,12.7,'h1'),(12,25.4,'h3')]:
                    ix=[validkeys[int(sec(newest)-900*k)] for k in range(n)];assert all(rad.archive[k]<=t for k in ix)
                    truth=round(sum(float(rad.mm[k,r,c]) for k in ix),5)>=thr
                    assert bool(cu[key][r,c])==truth;scalar_checks+=1
    report=list(csv.DictReader((ROOT/'workload.csv').open()));assert all(all(int(w[k])==v for k,v in counts[w['shift_id']].items()) for w in report)
    (ROOT/'validation.json').write_text(json.dumps(dict(scalar_rolling_clock_comparisons=scalar_checks,cross_decoder='ecCodes direct GRIB unpack vs GDAL crop, seven sites including grid maximum',spatial=spatial,shift_replay=rr),indent=1)+'\n')
    print(len(spatial),'fields:',sum(j['points'] for j in spatial),'independently decoded points;',len(rows)*360,'archive-gated minutes')
if __name__=='__main__':main()
