"""USGS-only timing experiment; independent of the rainfall desk and the frozen journal."""
from datetime import timedelta
import json
import math
from pathlib import Path
import sys

from audit import DOMAINS, STEP, digest, fresh, require, time, stamp, write


def select_site(batch, metro, sid, series):
    if batch.get('status')!='sampled':
        return None
    calls = [c for c in batch['results'] if c['meta']['domain']==metro]
    if len(calls)!=1 or calls[0]['meta']['status'] not in ('ok','partial'):
        return None
    call = calls[0]
    record = call['latest'].get(sid)
    if record is None:
        return None
    meta = call['meta']
    p = record['payload']
    require(meta['kind']=='gauge' and record['domain']==metro and record['kind']=='gauge'
            and p['site']==sid and p['unit']=='ft^3/s' and p['series_id']==series
            and math.isfinite(p['value']) and record['received_utc']==meta['received_utc']
            and time(p['valid_utc'])<=time(batch['started'])<=time(meta['started_utc'])
            <=time(meta['received_utc'])<=time(batch['ready'])
            and record['version']==digest(json.dumps(p,sort_keys=True,separators=(',',':')).encode()),
            'invalid live probe record')
    return record


def summarize(batches, stations):
    require(len(batches) in (6,26),'expected three or thirteen pairs of polls')
    start = time(batches[1]['target'])
    require(start.minute%5==start.second==start.microsecond==0,'unaligned start')
    results, station_rows = [], []
    first = {}
    for k in range(len(batches)//2):
        boundary = start+k*STEP
        for j, label in enumerate(('early','boundary')):
            batch = batches[2*k+j]
            target = time(batch['target'])
            require(target==boundary+timedelta(seconds=(-45,0)[j]),'mismatched pair')
            ready = time(batch['ready']) if batch.get('status')=='sampled' else None
            for metro in stations:
                count = 0
                at_ready = at_boundary = at_fixed = still_fresh = 0
                paired_ready = batches[2*k+1].get('ready') if j==0 else None
                age = []
                for sid, s in sorted(stations[metro]['sites'].items()):
                    r = select_site(batch, metro, sid, s['q_series_id'])
                    if not r:
                        continue
                    p = r['payload']
                    valid = time(p['valid_utc'])
                    received = time(r['received_utc'])
                    seen = first.setdefault((metro,sid,valid,r['version']),received)
                    count += 1
                    age.append((ready-valid).total_seconds())
                    at_ready += fresh(valid,ready,ready)
                    at_boundary += fresh(valid,ready,boundary)
                    if paired_ready:
                        still_fresh += fresh(valid,ready,time(paired_ready))
                    at_fixed += fresh(valid,ready,boundary-timedelta(seconds=30))
                    station_rows.append(dict(boundary=stamp(boundary),poll=label,metro=metro,
                        site=sid,sample=stamp(valid),approval=p['approval'],first_in_probe=stamp(seen),
                        observed_response=stamp(received),ready=stamp(ready),
                        age_at_ready_s=age[-1],fresh_at_ready=fresh(valid,ready,ready)))
                results.append(dict(boundary=stamp(boundary),poll=label,metro=metro,
                    request_target=stamp(target),validated=stamp(ready) if ready else None,
                    sites_expected=len(stations[metro]['sites']),sites_observed=count,
                    fresh_at_ready=at_ready,fresh_at_minus30=at_fixed if j==0 else None,
                    fresh_at_exact_boundary=at_boundary if j==0 else None,
                    early_still_fresh_at_second_completion=still_fresh if paired_ready else None,
                    youngest_s=min(age,default=None),oldest_s=max(age,default=None)))
    return results,station_rows


if __name__=='__main__':
    if len(sys.argv)!=3:
        raise SystemExit('score_probe.py PROBE.jsonl EMPTY_DIRECTORY')
    src, out = map(Path,sys.argv[1:])
    summary, site_rows = summarize([json.loads(l) for l in src.read_text().splitlines()],
                                  json.loads(DOMAINS.read_text()))
    out.mkdir(exist_ok=False)
    write(out/'polls.csv',summary)
    if site_rows:
        write(out/'samples.csv',site_rows)
