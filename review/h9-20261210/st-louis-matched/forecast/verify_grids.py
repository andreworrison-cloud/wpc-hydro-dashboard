"""Independently decode raw GRIB at a fixed airport and six fixed display cells using ecCodes."""
from pathlib import Path
import argparse,json,datetime as dt
import numpy as np
import eccodes as ec
O=Path(__file__).resolve().parent
def near(p,lat,lon,duration=None,var=None):
    with p.open('rb') as f:
        while (g:=ec.codes_grib_new_from_file(f)):
            try:
                if duration and ec.codes_get(g,'lengthOfTimeRange')!=duration:continue
                if var is not None:assert ec.codes_get(g,'shortName')==var,(var,ec.codes_get(g,'shortName'))
                return float(ec.codes_grib_find_nearest(g,lat,lon)[0]['value'])
            finally:ec.codes_release(g)
    raise ValueError(p)
def main(cache):
    z=np.load(O/'grid.npz');doc=json.loads((O/'sources.json').read_text());out=[]
    pts=[('KSTL',38.7525,-90.3734,None)]+[(f'grid_{r}_{c}',float(z['lat'][r]),float(z['lon'][c]),(r,c)) for r,c in [(12,15),(28,48),(44,71),(57,77),(76,104),(92,124)]]
    for site,lat,lon,ij in pts:
        for start,end in ((3,9),(9,12)):
            d=end-start;k=f'{start:02d}_{end:02d}'
            q=sum(near(cache/f'f{h:02d}_APCP.grib2',lat,lon) for h in range(start+1,end+1))/25.4
            ff=near(cache/'ffg.g2',lat,lon,d)/25.4
            obs=near(cache/f'MultiSensor_QPE_{d:02d}H_Pass2_{end:02d}.grib2',lat,lon)/25.4
            actual=dict(qpf=q,ffg=ff,qpe_verify=obs);s=q-ff
            ref=doc['points'][k] if ij is None else {name:z[name+'_'+k][ij] for name in ('qpf','ffg','qpe_verify','surplus')}
            if np.isfinite(ref['surplus']):actual['surplus']=s
            for name,v in actual.items():assert abs(ref[name]-v)<1e-5,(site,k,name,ref[name],v)
            out.append(dict(site=site,lat=lat,lon=lon,window=k,**{name:round(v,6) for name,v in actual.items()}))
    (O/'independent_points.json').write_text(json.dumps(dict(method='ecCodes native nearest values at fixed KSTL coordinate and 6 preselected displayed grid centers; separate sum of HRRR hourly APCP; FFG selected by stored length. Values in inches. Expected masked surplus left out; raw component checks retained.',results=out),indent=2)+'\n')
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--cache',type=Path,default=O.parent.parent/'cache'/'forecast');main(ap.parse_args().cache)
