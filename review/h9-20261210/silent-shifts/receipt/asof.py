"""Strict local first-receipt lookup; no query-time backdating. Reads an export."""
import argparse,datetime as dt,gzip,json
from pathlib import Path
def stamp(t):
    value=dt.datetime.fromisoformat(t.replace('Z','+00:00'))
    if value.tzinfo is None: raise ValueError('clock requires a UTC offset')
    return value.astimezone(dt.timezone.utc).isoformat(timespec='microseconds').replace('+00:00','Z')
def select(rows,clock):
    clock=stamp(clock)
    eligible=[r for r in rows if r['first_seen_by_sampler']<=clock]
    ffg=[r for r in eligible if r['source']=='FFG'];q={}
    for row in eligible:
        if row['source']!='USGS':continue
        p=row['payload'];s=p['site']
        if p['valid_utc']>clock:continue
        if s not in q or (p['valid_utc'],row['first_seen_by_sampler'])>(q[s]['payload']['valid_utc'],q[s]['first_seen_by_sampler']):q[s]=row
    f=max(ffg,key=lambda r:(r['payload']['snapshot_utc'],r['first_seen_by_sampler']),default=None)
    return dict(clock=clock,ffg=f,latest_known_gauges=dict(sorted(q.items())))
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--export',required=True,type=Path);ap.add_argument('--at',required=True);c=ap.parse_args();rows=[json.loads(l) for l in gzip.open(c.export/'versions.ndjson.gz','rt')]
    print(json.dumps(select(rows,c.at),indent=2))
