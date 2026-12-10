"""Optional independent ecCodes point and duration verification against a retained raw GRIB."""
import argparse,hashlib,json,sqlite3
from pathlib import Path
import eccodes as ec
import numpy as np
from pyproj import Transformer
PTS={'charlotte':[(35.22255,-80.95431),(35.134,-80.856)],'st_louis':[(38.7487,-90.37),(38.629,-90.316)]}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--state',type=Path,required=True);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path);args=p.parse_args();digest=hashlib.sha256(args.raw.read_bytes()).hexdigest()
    with sqlite3.connect(args.state/'ffg'/'ffg.sqlite3') as db: rec=json.loads(db.execute('select payload from versions where sha=?',(digest,)).fetchone()[0])
    rows=[]
    with args.raw.open('rb') as raw:
        while (g:=ec.codes_grib_new_from_file(raw)):
            try:
                h=ec.codes_get(g,'lengthOfTimeRange')
                if h not in (1,3,6):continue
                assert (ec.codes_get(g,'discipline'),ec.codes_get(g,'parameterCategory'),ec.codes_get(g,'parameterNumber'))==(1,0,0) and ec.codes_get(g,'indicatorOfUnitForTimeRange')==1
                for lab,pts in PTS.items():
                    with np.load(args.state/'ffg'/rec['crops'][lab]['path']) as c:
                        z=c['mm'];grid=json.loads(str(c['grid_json']));t=Transformer.from_crs(4326,grid['wkt'],always_xy=True);gt=grid['geotransform']
                        for lat,lon in pts:
                            nr=ec.codes_grib_find_nearest(g,lat,lon)[0];x,y=t.transform(lon,lat);i=int(np.floor((y-gt[3])/gt[5]));j=int(np.floor((x-gt[0])/gt[1]));v=float(z[(1,3,6).index(h),i,j]);err=abs(v-nr['value']);assert err<1e-4,(lat,lon,h,err)
                            rows.append(dict(metro=lab,lat=lat,lon=lon,hours=h,ecCodes_mm=nr['value'],native_crop_mm=v,absolute_error_mm=err))
            finally:ec.codes_release(g)
    assert len(rows)==12
    o=dict(source_sha256=digest,checks=rows,maximum_absolute_error_mm=max(r['absolute_error_mm'] for r in rows))
    if args.out: args.out.write_text(json.dumps(o,indent=2)+'\n')
    print(len(rows),'independent numeric checks;',o['maximum_absolute_error_mm'],'mm maximum discrepancy')
if __name__=='__main__':main()
