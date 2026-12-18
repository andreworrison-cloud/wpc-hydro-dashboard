"""Summarize the one-hour USGS test without changing future decisions or the old journal."""
import csv
import hashlib
import json
import os
from pathlib import Path
import sys


def report(root, pairs=13):
    batches = [json.loads(x) for x in (root/'probe.jsonl').read_text().splitlines()]
    with (root/'scored/polls.csv').open() as f:
        polls = list(csv.DictReader(f))
    if len(batches) != 2*pairs or len(polls) != 4*pairs:
        raise ValueError('Incomplete journal; retain actual evidence')
    n = pairs*10
    lines = ['## USGS discharge • independent timing test', '',
             f"{batches[0]['target']} through {batches[-1]['target']} (request targets).",
             f"Run {os.getenv('GITHUB_RUN_ID','local')} • {os.getenv('GITHUB_SHA','local')}", '',
             '| Metro | Early fresh | Fresh by T−30 s | Fresh at T | Early still fresh after second read | Second fresh |',
             '|---|---:|---:|---:|---:|---:|']
    gaps = 0
    for city in ('charlotte', 'st-louis'):
        a, b = ([r for r in polls if r['metro']==city and r['poll']==p] for p in ('early','boundary'))
        if len(a) != pairs or len(b) != pairs:
            raise ValueError('Missing expected poll')
        values = [sum(int(r[k] or 0) for r in group) for group,k in
                  [(a,'fresh_at_ready'), (a,'fresh_at_minus30'), (a,'fresh_at_exact_boundary'),
                   (a,'early_still_fresh_at_second_completion'), (b,'fresh_at_ready')]]
        gaps += sum(10-int(r['sites_observed']) for r in a+b)
        lines.append('| '+city+' | '+' | '.join(f'{v}/{n}' for v in values)+' |')
    lost = sum(1 for r in polls if not r['validated'])
    lines.extend(['', f'{gaps} missing site checks; {lost} missing metro polls. Missing does not imply dry.',
                  'All denominators include gaps. A missing second read has unknown carry-over and earns no fresh credit.',
                  'Ten-minute limit at each stated clock. Counts include repeated readings. Research host, not WPC timing or a flood test.'])
    msg='\n'.join(lines)+'\n'
    (root/'README.md').write_text(msg)
    (root/'SHA256SUMS').write_text(''.join(
        hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(root))+'\n'
        for p in sorted(root.rglob('*')) if p.is_file() and p.name!='SHA256SUMS'))
    print(msg)
    return gaps


if __name__=='__main__':
    sys.exit(int(report(Path(sys.argv[1])) > 0))
