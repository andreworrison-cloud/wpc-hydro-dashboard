"""Independent native ecCodes sums and guidance bands at KCLT and 3 predetermined metro cell centers."""
from pathlib import Path
import csv,argparse,json
import numpy as np,eccodes as ec
P=Path(__file__).resolve().parent

INDEX={}
def near(path,pts,dur=None):
 with path.open('rb') as f:
  while (g:=ec.codes_grib_new_from_file(f)):
   try:
    if dur is not None and ec.codes_get(g,'lengthOfTimeRange')!=dur:continue
    key=(ec.codes_get(g,'md5GridSection'),tuple(pts))
    if key not in INDEX:
     located=ec.codes_grib_find_nearest_multiple(g,False,[float(lat) for lat,lon in pts],[float(lon) for lat,lon in pts]);INDEX[key]=[int(v['index']) for v in located]
    return np.array(ec.codes_get_elements(g,'values',INDEX[key]))
   finally:ec.codes_release(g)
 raise ValueError(path)

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--cache',type=Path,required=True);a=ap.parse_args();res=[]
 for r in csv.DictReader((P/'summary.csv').open()):
  sid=r['shift_id'];cache=a.cache/sid;z=np.load(P/'fields'/(sid+'.npz'));ij=[(3,7),(17,26),(41,37)];pts=[(35.22255,-80.95431)]+[(z['lat'][i],z['lon'][j]) for i,j in ij];q=sum(near(cache/f'f{h:02}_APCP.grib2',pts) for h in range(4,10))/25.4;fg=near(cache/'ffg.grib2',pts,6)/25.4
  for idx,(lat,lon) in enumerate(pts):
   a0=float(r['KCLT_raw_qpf_in']) if idx==0 else z['qpf_in'][ij[idx-1]];b0=float(r['KCLT_nominal_ffg_in']) if idx==0 else z['ffg_in'][ij[idx-1]];assert abs(a0-q[idx])<1e-5 and abs(b0-fg[idx])<1e-5,(sid,idx,a0,q[idx],b0,fg[idx]);res.append(dict(shift_id=sid,site='KCLT' if idx==0 else str(ij[idx-1]),lat=float(lat),lon=float(lon),qpf_in=round(q[idx],6),nominal_ffg_in=round(fg[idx],6)))
 (P/'cross-check.json').write_text(json.dumps(dict(method='Raw GRIB native nearest point via ecCodes, sum of hourly APCP independently recomputed; guidance chosen by embedded six-hour duration. Agrees with GDAL within 0.00001 in at 4 fixed points per shift.',checks=res),indent=1)+'\n');print(len(res),'dual decoder checks passed')
if __name__=='__main__':main()
