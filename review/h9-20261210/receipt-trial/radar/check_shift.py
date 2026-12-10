"""Compare the newly retrieved May 2–3 Pass 2 against all ten rain-screen means on the original archived shift."""
import argparse,csv,json
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import timedelta
from unittest.mock import patch
import numpy as np
from verify_shift import verify,tm,calc,save
p=argparse.ArgumentParser();p.add_argument('--receipt',type=Path,required=True);p.add_argument('--original',type=Path,required=True,help='Charlotte replay root');p.add_argument('--out',type=Path);a=p.parse_args()
r=json.loads(a.receipt.read_text());assert r['status']=='verified' and r['start_utc'].startswith('2025-05-02T18:')
src=json.loads((a.original/'rain/sources.json').read_text())['objects'];orig=next(o for o in src if o['key']==r['source'].split('amazonaws.com/')[1] and o['product']==r['product']);assert orig['source_sha256_gz']==r['payload_sha256']
truth={x['site']:float(x['mean_in']) for x in csv.DictReader((a.original/'cohort/screen-basins.csv').open()) if x['shift_id']=='20250502T18Z'}
x=r['metros']['charlotte'];assert len(truth)==len(x['basins'])==10 and x['eligible_basins']==10 and x['wet_basin_count']==1
errs={k:abs(v-x['basins'][k]['mean_in']) for k,v in truth.items()};assert max(errs.values())<.00001; assert {'02142900'}=={k for k,v in x['basins'].items() if v['at_least_0_40_in']}
cover,mean=calc(np.array([[1.,np.nan]]),np.array([[.5,.5]]));assert cover==.5 and mean is None
start,end=tm(r['start_utc']),tm(r['end_utc'])
with patch('verify_shift.request',side_effect=OSError('unavailable fixture')):
    bad=verify(start,end);assert bad['status']=='unknown' and all(m['wet_basin_count'] is None for m in bad['metros'].values())
with TemporaryDirectory() as d:
    target=save(r,Path(d));save(bad,Path(d));assert json.loads(target.read_text())['status']=='verified'
with patch('verify_shift.request',side_effect=AssertionError('future must not be fetched')):
    future=verify(start+timedelta(days=3650),end+timedelta(days=3650));assert future['status']=='unknown'
report=dict(product=r['product'],start_utc=r['start_utc'],end_utc=r['end_utc'],sha256=r['payload_sha256'],original_source_identical=True,checked_reference_basin_means=len(errs),maximum_abs_difference_in=round(max(errs.values()),9),wettest_site='02142900',long_creek_mean_in=x['basins']['02142900']['mean_in'],charlotte_0_40_count=x['wet_basin_count'],st_louis_eligible_basins=r['metros']['st_louis']['eligible_basins'],coverage_unavailable_future_and_retention_checks=True)
if a.out:a.out.write_text(json.dumps(report,indent=1)+'\n')
print(json.dumps(report))
