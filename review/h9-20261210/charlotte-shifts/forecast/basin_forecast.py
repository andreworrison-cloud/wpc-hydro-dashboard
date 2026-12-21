"""Fractionally area-weighted forecast rainfall/FFG means on each Charlotte upstream polygon (full shift retrospective context)."""
from pathlib import Path
import csv,json,sys
import numpy as np
P=Path(__file__).resolve().parent;R=P.parent;sys.path.insert(0,str(R/'rain'))
from summarize import polygon_weights

def main():
 bas=json.loads((R/'basins/basins.geojson').read_text())['features'];out=[]
 for sh in csv.DictReader((P/'summary.csv').open()):
  sid=sh['shift_id'];f=np.load(P/'fields'/f'{sid}.npz');rad=np.load(R/'rain/fields'/f'{sid}.npz');lat,lon=f['lat'],f['lon'];assert np.allclose(lat,rad['lat']) and np.allclose(lon,rad['lon']);q=f['qpf_in'];g=f['ffg_in'];s=f['signed_surplus_in'];o=rad['pass2_mm']/25.4
  for b in bas:
   site=b['properties']['site'];w=polygon_weights(b['geometry'],40,lat);assert w.sum()>0;w/=w.sum();m=np.isfinite(s);v=m&np.isfinite(o);finite=lambda field:np.isfinite(field)&(w>0)
   def avg(field):
    good=finite(field);return round(float(np.average(field[good],weights=w[good])),5) if good.any() else None
   def pct(mask):return round(float(100*w[mask].sum()),4)
   out.append(dict(shift_id=sid,site=site,domain_basis='upstream area',raw_hrrr_6h_in=avg(q),raw_ffg_6h_in=avg(g),signed_in_eligible_area=avg(s),eligibility_pct=pct(m),verification_mrms_6h_in=avg(o),verified_pct_of_basin=pct(v),positive_forecast_pct_of_whole_basin=pct(m&(s>0)),observed_above_guidance_pct_of_whole_basin=pct(v&(o>g))))
 with (P/'basin_forecast.csv').open('w',newline='') as h:
  w=csv.DictWriter(h,list(out[0]));w.writeheader();w.writerows(out)
if __name__=='__main__':main()
