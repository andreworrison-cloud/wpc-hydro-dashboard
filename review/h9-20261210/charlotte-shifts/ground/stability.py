"""Descriptive input-only variability of the pre-event modeled soil fields; no response/outcome data."""
import csv,itertools,json
from pathlib import Path
import numpy as np
from scipy.stats import spearmanr
P=Path(__file__).resolve().parent
def main():
 with (P/'context.csv').open() as f:rr=list(csv.DictReader(f));
 by={(r['shift_id'],r['site']):float(r['nwm_sat_pct']) for r in rr if r['nwm_sat_pct'] and float(r['nwm_valid_pct'])>=90 and r['available_at_shift_start']=='1'};shifts=sorted({r['shift_id'] for r in rr});sites=sorted({r['site'] for r in rr});qs={};range_dict={}
 for a,b in itertools.combinations(shifts,2):
  common=[s for s in sites if (a,s) in by and (b,s) in by]
  if len(common)>=3:
   x=[by[a,s] for s in common];y=[by[b,s] for s in common];qs[a+'/'+b]={'common':len(common),'rho':round(float(spearmanr(x,y).statistic),5) if np.ptp(x)>0 and np.ptp(y)>0 else None}
 for s in sites:
  x=[by[shift,s] for shift in shifts if (shift,s) in by];range_dict[s]={'n':len(x),'range_pp':round(float(np.ptp(x)),3) if len(x)>=2 else None}
 obj={'pairwise_shift_basin_ranks':qs,'temporal_range_by_site':range_dict};(P/'input-stability.json').write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n');return obj
if __name__=='__main__':main()
