"""Reproduce the frozen H9 gauge coverage; report alternative gates only as sensitivity tests."""
import csv
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
import statistics
import tarfile
import zipfile

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / 'results/20261214'
DOMAINS = HERE.parent / 'evidence/domains.json'
RUN = '49198885975'
JOURNAL = '92c60f0f62ca345cbf8d51d04f20129ec5f143b4e2c2471d5d8877157ae68acc'
START = datetime(2026, 12, 14, 6, tzinfo=timezone.utc)
END = START + timedelta(hours=6)
STEP = timedelta(minutes=5)
LIMIT = 600
GATES = [600, 605, 660, 900]
UTC = timezone.utc


def require(ok, message):
    if not ok:
        raise ValueError(message)


def time(s):
    t = datetime.fromisoformat(s.replace('Z', '+00:00'))
    require(t.utcoffset() == timedelta(0), 'UTC clock required')
    return t


def stamp(t):
    return t.isoformat(timespec='microseconds').replace('+00:00', 'Z')


def digest(b):
    return hashlib.sha256(b).hexdigest()


def write(path, rows):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def read_shift():
    hashes = {name: h for h, name in (line.split() for line in (SRC/'SHA256SUMS').read_text().splitlines())}
    require(hashes['h9-receipts.tar.gz'] == JOURNAL, 'wrong original state')
    for name in ['run.json','h9-receipts.tar.gz','baseline-ages.csv','verification.zip','evaluation.csv']:
        require(digest((SRC/name).read_bytes()) == hashes[name], 'bad digest: ' + name)
    run = json.loads((SRC/'run.json').read_text())
    require(str(run['id']) == RUN and run['event'] == 'push' and run['run_attempt'] == 1
            and run['head_sha'] == '347866135e36933f0c003e9bc35c34a2d58edfee'
            and run['head_branch'] == 'research/h9-forecast-surplus-20261210'
            and run['path'] == '.github/workflows/h9-silent-receipt-test.yml'
            and [(j['name'], j['conclusion']) for j in run['jobs']] ==
            [('observe','success'),('finish','success')], 'wrong run or incomplete jobs')
    with tarfile.open(SRC/'h9-receipts.tar.gz') as tar:
        def get(path):
            return tar.extractfile('h9-state/'+path).read()

        def members(folder):
            return [json.loads(tar.extractfile(n).read()) for n in sorted(tar.getnames())
                    if n.startswith('h9-state/'+folder+'/') and n.endswith('.json')]

        require(json.loads(get('runner/launch.json')) ==
                {'mode':'window','id':'20261214-charlotte-wet-v1'}, 'not the frozen shift')
        plan = json.loads(get('runner/plan.json'))
        require(time(plan['evaluation_start_utc']) == START and time(plan['evaluation_end_utc']) == END
                and plan['interval_minutes'] == 5, 'wrong evaluation')
        ticks = [json.loads(s) for s in get('runner/heartbeats.jsonl').splitlines()]
        clocks = members('decision/clocks')
        polls = members('evidence/snapshots')
    return ticks, clocks, polls


def matched(ticks, clocks):
    # This is a reproduction of a complete case. Fail closed on an absent, orphan or late record.
    desk = {}
    expected = {START + i*STEP for i in range(72)}
    by_time = {time(c['at_utc']): c for c in clocks if START <= time(c['at_utc']) < END}
    require(len(by_time) == sum(START <= time(c['at_utc']) < END for c in clocks) == 72,
            'duplicate or missing saved clocks')
    for t in ticks:
        slot = time(t['slot_utc'])
        if not START <= slot < END:
            continue
        at = time(t['decision_utc'])
        job = 'observe' if slot < START+timedelta(minutes=90) else 'finish'
        require(t['runner_id'] == RUN+'/'+job and t['run_attempt'] == '1' and slot in expected
                and slot not in desk and slot <= at < slot+STEP and at in by_time
                and t['source_adapters']['decision']['exit_code'] == 0, 'unmatched, late or duplicate slot')
        desk[slot] = by_time.pop(at)
    require(set(desk) == expected and not by_time, 'missing or orphan decision')
    return dict(sorted(desk.items()))

def first_receipts(polls, domains):
    indexed = defaultdict(dict)
    for snap in polls:
        require(snap['domains_sha256'] == digest(DOMAINS.read_bytes()), 'site manifest changed')
        feeds = {m['domain']:m for m in snap['sources'] if m['kind']=='gauge'}
        for r in snap['records']:
            if r['kind'] != 'gauge':
                continue
            m, p = r['domain'], r['payload']
            meta = feeds[m]
            key = m, p['site']
            valid, seen = time(p['valid_utc']), time(r['received_utc'])
            require('record_provenance' not in r and 'retrospective_retrieved_utc' not in r
                    and meta['status']=='ok' and time(meta['received_utc'])==seen
                    and valid <= time(meta['started_utc']) <= seen <= time(snap['ended_utc'])
                    and p['series_id']==domains[m]['sites'][p['site']]['q_series_id']
                    and p['unit']=='ft^3/s' and math.isfinite(p['value']), 'unusable record')
            require(digest(json.dumps(p, sort_keys=True, separators=(',',':')).encode()) == r['version'],
                    'damaged version')
            # No revisions in this journal. Refuse ambiguous versions rather than picking a late one.
            prior = indexed[key].setdefault(valid, (seen, p))
            require(prior == (time(r['first_seen_utc']),p) and prior[0]<=seen, 'revision/first receipt mismatch')
    return indexed


def after_event(domains):
    # This dictionary is exclusively used to check later outcome coverage.
    after = defaultdict(dict)
    with zipfile.ZipFile(SRC/'verification.zip') as z:
        post = json.loads(z.read('closed/reconciled/reconciled.json'))
    for row in post['records']:
        if row['kind']!='gauge':
            continue
        m, p = row['domain'], row['payload']
        site = p['site']
        t = time(p['valid_utc'])
        require('first_seen_utc' not in row and 'received_utc' not in row
                and time(row['retrospective_retrieved_utc'])>END
                and p['series_id']==domains[m]['sites'][site]['q_series_id']
                and t not in after[m,site] and math.isfinite(p['value']), 'unexpected later record')
        after[m,site][t] = p
    return after


def latest(series, at):
    eligible = [(t, seen, p) for t,(seen,p) in series.items() if t <= seen <= at]
    return max(eligible) if eligible else None


def usable_following(valid, at, future):
    stop = at+timedelta(hours=1)
    times = [valid]+sorted(t for t in future if at<t<=stop)
    return (len(times)>1 and (stop-times[-1]).total_seconds()<=600
            and all((b-a).total_seconds()<=900 for a,b in zip(times,times[1:])))


def fresh(valid, ready, at, limit=LIMIT):
    return valid <= ready <= at and (at-valid).total_seconds() <= limit

def main():
    domains = json.loads(DOMAINS.read_text())
    ticks, clocks, polls = read_shift()
    desk = matched(ticks, clocks)
    original = first_receipts(polls, domains)
    later = after_event(domains)
    with (SRC/'baseline-ages.csv').open() as f:
        reference = {(r['domain'],r['site'],r['decision']):r for r in csv.DictReader(f)}
    rows = []
    for slot, c in desk.items():
        at = time(c['at_utc'])
        for m, domain in domains.items():
            for site in sorted(domain['sites']):
                valid, received, p = latest(original[m,site], at)
                age = (at-valid).total_seconds()
                if slot.minute == 0:
                    old = reference.pop((m,site,c['at_utc']))
                    require((time(old['last_valid']),time(old['first_seen']),float(old['age_sec'])) ==
                            (valid,received,age) and (old['eligible']=='True') == fresh(valid,received,at),
                            'does not reproduce original hourly baseline')
                b = c['metros'][m.replace('-','_')]['basins'][site]
                rain_ok = all(b[k]['in'] is not None and math.isfinite(b[k]['in'])
                              for k in ('h1','h3','latest'))
                follow = usable_following(valid, at, later[m,site])
                rows.append(dict(domain=m,site=site,slot=stamp(slot),decision=stamp(at),hourly=slot.minute==0,
                                 valid=stamp(valid),first_seen=stamp(received),approval=p['approval'],
                                 modified=p['last_modified_utc'],age_at_first_s=(received-valid).total_seconds(),
                                 age_at_desk_s=age,rain_complete=rain_ok,
                                 follow_complete_later=follow,
                                 eligible=fresh(valid,received,at)))
    require(not reference, 'unmatched original baseline')
    detail, summary = [], []
    for metro in domains:
        samples = [r for r in rows if r['domain']==metro]
        hour = [r for r in samples if r['hourly']]
        for limit in GATES:
            subset = [r for r in hour if r['age_at_desk_s']<=limit]
            summary.append(dict(domain=metro,limit_s=limit,analysis='original' if limit==LIMIT else 'sensitivity',
                                hourly_possible=len(hour),fresh_hourly=len(subset),
                                complete_with_later_outcome=sum(r['rain_complete'] and r['follow_complete_later']
                                                                for r in subset),
                                all_slot_possible=len(samples),
                                fresh_all_slots=sum(r['age_at_desk_s']<=limit for r in samples)))
        for site in sorted(domains[metro]['sites']):
            hr = [r for r in hour if r['site']==site]
            raw = [(valid,seen,p) for valid,(seen,p) in original[metro,site].items() if START<=valid<END]
            modified_ages = [(time(p['last_modified_utc'])-t).total_seconds() for t,_,p in raw]
            detail.append(dict(domain=metro,site=site,station=domains[metro]['sites'][site]['name'],
                               hourly_fresh=sum(r['eligible'] for r in hr),
                               hourly_min_age_s=min(r['age_at_desk_s'] for r in hr),
                               hourly_max_age_s=max(r['age_at_desk_s'] for r in hr),
                               captured_valid_times=len(raw),
                               later_valid_times=sum(START<=t<END for t in later[metro,site]),
                               fresh_on_receipt=sum(fresh(t,s,s) for t,s,_ in raw),
                               median_modified_delay_s=round(statistics.median(modified_ages),3),
                               median_first_receipt_delay_s=round(statistics.median((s-t).total_seconds()
                                                                                   for t,s,_ in raw),3)))
        print(metro, 'hourly age ranges: at receipt, at desk, post-read hold',
              [(min(a),max(a)) for a in ([r['age_at_first_s'] for r in hour],
                                         [r['age_at_desk_s'] for r in hour],
                                         [(time(r['decision'])-time(r['first_seen'])).total_seconds() for r in hour])])
    write(HERE/'coverage.csv',summary)
    write(HERE/'stations.csv',detail)
    print('Matched 72 decisions per metro and 120 hourly baselines')


if __name__ == '__main__':
    main()
