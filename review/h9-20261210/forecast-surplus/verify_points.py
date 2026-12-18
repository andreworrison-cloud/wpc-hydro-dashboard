#!/usr/bin/env python3
"""Independent grid/decoder cross-check of review coordinates. Requires eccodes/numpy.
Run after the case audits: python verify_points.py --work audit-cache --out review
"""
import argparse,json
from pathlib import Path
import eccodes as ec,numpy as np
import datetime as dt
def nearest(handle,lat,lon):
    v=ec.codes_grib_find_nearest(handle,lat,lon)[0]
    return float(v['value'])
def run(case_dir,cache):
    j=json.loads((case_dir/'case.json').read_text());cycle=dt.datetime.fromisoformat(j['cycle']);rows={}
    with next(cache.glob('*.g2')).open('rb') as f:
        ff={}
        while (m:=ec.codes_grib_new_from_file(f)) is not None:
            h=int(ec.codes_get(m,'lengthOfTimeRange'));assert h not in ff;ff[h]=m
        assert set(ff)=={1,3,6}
    for key,rec in j['durations'].items():
        d=int(key);p=rec['peak'] if rec['positive_cells'] else rec['highest_screened_qpf_point'];lat,lon=p['latitude'],p['longitude'];a=0.0
        start=int((dt.datetime.fromisoformat(rec['window'][0])-cycle).total_seconds()/3600)
        for n in range(start+1,start+1+d):
            with (cache/f'{n:02d}-APCP.grib2').open('rb') as f:
                g=ec.codes_grib_new_from_file(f);a+=nearest(g,lat,lon);ec.codes_release(g)
        b=nearest(ff[d],lat,lon);out=np.array([a,b,a-b])/25.4;expect=[p['qpf_in'],p['ffg_in'],p['surplus_in']]
        if not np.allclose(out,expect,atol=.00015,rtol=0):raise ValueError((case_dir.name,d,out,expect))
        rows[key]={'lat':lat,'lon':lon,'qpf_in':float(out[0]),'ffg_in':float(out[1]),'surplus_in':float(out[2])}
    for m in ff.values():ec.codes_release(m)
    return rows
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--work',type=Path,default=Path('audit-cache'));a.add_argument('--out',type=Path,default=Path('review'));a.add_argument('cases',nargs='*',default=['dec10','dec05','nov21']);o=a.parse_args()
    for c in o.cases:
        data=run(o.out/c,o.work/c);(o.out/c/'point-check.json').write_text(json.dumps({'method':'Independent ecCodes nearest-point sum and same-duration original WPC FFG (tolerance 0.00015 in)','points':data},indent=2)+'\n');print(c,'passed',flush=True)
