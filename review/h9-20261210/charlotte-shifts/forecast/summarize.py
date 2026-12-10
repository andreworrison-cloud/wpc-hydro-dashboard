"""Prepare a short, numerical, UTC-only review summary using saved receipts and independent decoding."""
from pathlib import Path
import csv,json,numpy as np
from datetime import datetime
P=Path(__file__).resolve().parent

def main():
 with (P/'summary.csv').open() as f:r=list(csv.DictReader(f)); assert len(r)==6
 ss=json.loads((P/'sources.json').read_text());look=json.loads((P/'ffg-lookback.json').read_text());pts=json.loads((P/'cross-check.json').read_text())['checks'];assert len(pts)==4*len(r)
 fields=['domain_cells','eligible_cells','masked','positive_forecast','verify_common_cells','common_positive_observed','common_overlap_positive','positive_raw_apcp_before_phase_mask'];agg={k:sum(int(a[k]) for a in r) for k in fields};agg['ffg_archive_prior_start']=[a['shift_id'] for a in r if a['ffg_archive_last_modified']<=a['start_utc']];agg['any_ffg_24h_lookback_archive_prior']=sorted({a['sid'] for a in look if a['available']});agg['source_status']={}
 for a in r:
  sid=a['shift_id'];z=np.load(P/'fields'/f'{sid}.npz');m=np.isfinite(z['signed_surplus_in']);assert np.allclose(z['signed_surplus_in'][m],(z['qpf_in']-z['ffg_in'])[m],rtol=0,atol=1e-5);n=int(np.count_nonzero(np.isfinite(z['signed_surplus_in'])));assert n==int(a['eligible_cells']);c=z['signed_surplus_in'];actual=np.load(P.parent/'rain/fields'/f'{sid}.npz')['pass2_mm'].astype(float)/25.4
  agg['source_status'][sid]=dict(initial=a['model_init'],latest_required_hrrr=a['hrrr_latest_object_utc'],snapshot=a['ffg_snapshot'],snapshot_age_hours=(datetime.fromisoformat(a['start_utc'])-datetime.fromisoformat(a['ffg_snapshot'])).total_seconds()/3600,ffg_reference=a['ffg_internal_reference'],ffg_archive=a['ffg_archive_last_modified'],unknown_phase=int(z['unclear_phase'].sum()),mixed_or_missing_phase=int(z['mixed_or_missing_phase'].sum()),missing_ffg=int((~np.isfinite(z['ffg_in'])).sum()),not_land=int((~z['land']).sum()),forecast_range_eligible_in=[round(float(np.nanmin(c)),4),round(float(np.nanmax(c)),4)] if n else [None,None],qpf_max=float(np.round(z['qpf_in'].max(),4)),observed_above_nominal_without_forecast_masks=int((np.isfinite(actual)&(actual>z['ffg_in'])).sum()))
 (P/'totals.json').write_text(json.dumps(agg,indent=1)+'\n');print({k:v for k,v in agg.items() if k!='source_status'})
if __name__=='__main__':main()
