"""Bounded USGS-only timing check; refuses late starts, never writes a desk receipt."""
import argparse
import concurrent.futures
from datetime import timedelta
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evidence import observe as source


def read(query, anchor):
    meta, rows = source.collect(query, anchor)
    latest = {}
    for r in rows:
        site = r['payload']['site']
        if site not in latest or r['payload']['valid_utc'] > latest[site]['payload']['valid_utc']:
            latest[site] = r
    return dict(meta=meta, latest=latest)


def poll(target):
    now = source.now()
    if now < target:
        time.sleep((target - now).total_seconds())
    anchor = source.now()
    record = dict(target=source.ts(target), started=source.ts(anchor))
    if (anchor - target).total_seconds() > 3:
        return dict(record, status='missed')
    queries = [q for q in source.queries(anchor) if q['kind'] == 'gauge']
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        data = list(pool.map(lambda q: read(q, anchor), queries))
    return dict(record, status='sampled', ready=source.ts(source.now()), results=data)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--cycles', type=int, choices=(3, 13), default=3,
                    help='3 paired checks (pilot) or 13 over one hour; no repeat schedule')
    args = ap.parse_args()
    now = source.now()
    start = now.replace(second=0, microsecond=0) - timedelta(minutes=now.minute % 5)
    while (start - now).total_seconds() < 48:
        start += timedelta(minutes=5)
    print('First boundary', source.ts(start), flush=True)
    with args.out.open('x') as f:
        for i in range(args.cycles):
            for offset in (-45, 0):
                target = start + timedelta(minutes=5*i, seconds=offset)
                record = poll(target)
                print(json.dumps(record, sort_keys=True, separators=(',', ':')), file=f, flush=True)
                print(record['target'], record['status'], record.get('ready'), flush=True)


if __name__ == '__main__':
    main()
