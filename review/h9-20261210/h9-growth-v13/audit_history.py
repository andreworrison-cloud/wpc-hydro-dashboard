"""Verify prior archive clocks, and rederive the Tucson tendency from pinned raw evidence."""
import argparse,csv,json
from pathlib import Path
from email.utils import parsedate_to_datetime
from datetime import timedelta
import numpy as np
from growth_replay import sha,iso,advect,readcsv,savecsv
def main(root,out):
    p=root/'persistence12';hist=readcsv(p/'out/persistence-radar-clocks.csv');clocks=readcsv(p/'out/persistence-clocks.csv')
    rows=[]
    for c in clocks:
        t=iso(c['decision']);q=[r for r in hist if r['case']==c['case'] and r['qualified']=='True']
        if c['hist_quarters']=='8':
            times=sorted(iso(r['valid']) for r in q)
            assert len(times)==8 and all(b-a==timedelta(minutes=15) for a,b in zip(times,times[1:]))
            assert t-times[-1]<=timedelta(minutes=30) and all(iso(r['valid'])<=iso(r['modified'])<=t and not r['receipt'] for r in q)
        rows.append(dict(case=c['case'],qualified_rows=len(q),full_history=c['hist_quarters']=='8',latest_valid=c['last_radar'],motion_gap=c['motion_gap'],actual_receipt=None))
    assert sha(root/'tus-event.zip')=='b480ea505b2f38f5b1147e9e735171074faa4f991d5fc4c20b6284ec8e8e3897'
    raw=p/'raw/tus-20240726-00';arr=[];t=iso('2024-07-26T00:00:00Z')
    for i in range(8,17):
        f=raw/f'q{i:02}.gz';side=json.load(open(str(f)+'.json'));assert sha(f)==side['sha256']
        with np.load(f.with_suffix('.npz')) as z:
            meta=json.loads(z['meta'].item());assert meta['sha256']==side['sha256'] and meta['product']=='RadarOnly_QPE_15M'
            valid=iso(meta['valid']);creation=parsedate_to_datetime(side['modified']);assert valid<=creation
            assert valid==t+timedelta(minutes=(i-16)*15)
            if creation<=t:arr.append(z['mm']/25.4)
            else:assert i==16
    assert len(arr)==8
    latest=np.mean(arr[-2:],axis=0);prior=np.mean(arr[-4:-2],axis=0);res=latest-advect(prior,-1,-1.5,2)
    with np.load(p/'out/tus-20240726-00-persistence.npz') as d:
        expected=d['motion_residual'];res=np.where(np.isfinite(arr).all(0),res,np.nan)
        np.testing.assert_allclose(res,expected,atol=1e-6,equal_nan=True)
    savecsv(out/'history-audit.csv',rows)
    (out/'tucson-raw-check.json').write_text(json.dumps({'verified_gz_files':9,'decision_qualified_quarters':8,'excluded_late_valid_at_decision':'q16','late_archive_utc':'2024-07-26T00:04:21Z','residual_reconstructed':True,'actual_receipt':None},indent=2)+'\n')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--root',type=Path,required=True);a.add_argument('--out',type=Path,required=True);x=a.parse_args();main(x.root,x.out)
