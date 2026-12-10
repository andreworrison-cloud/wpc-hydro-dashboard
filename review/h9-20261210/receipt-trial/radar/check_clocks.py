"""Offline numerical-visibility boundaries, chronology and correction isolation checks. Requires GDAL/NumPy."""
from datetime import datetime, timezone, timedelta
from pathlib import Path
import argparse,json
from observe import evaluate,inventory_before,records,tm,stamp,now
p=argparse.ArgumentParser();p.add_argument('--state',required=True,type=Path);a=p.parse_args();d=a.state/'radar';rr=records(d/'events.jsonl');pp=records(d/'polls.jsonl')
assert rr and pp
for r in rr:
    assert tm(r['index_seen_utc'])<=tm(r['get_started_utc'])<=tm(r['payload_received_utc'])<=tm(r['ready_utc'])
    assert tm(r['valid_utc'])<=tm(r['index_seen_utc'])
early=min(tm(r['ready_utc']) for r in rr)-timedelta(milliseconds=1)
assert evaluate(d,early)['latest_valid_utc'] is None
select=sorted(rr,key=lambda j:j['valid_utc']);v=tm(select[-1]['valid_utc']);ready=tm(select[-1]['ready_utc']);good=evaluate(d,max(ready,tm(pp[-1]['end_utc'])),rr)
prev=inventory_before(rr,ready-timedelta(milliseconds=1))
assert not(v in prev and prev[v]['payload_sha256']==select[-1]['payload_sha256'])
# Synthetic revision can only change a view after its own ready time; it must not alter the earlier trace.
rev_at=ready+timedelta(minutes=1)
fake=dict(select[-1],ready_utc=stamp(rev_at),payload_sha256='correction-test-marker')
assert inventory_before(rr+[fake],ready)[v]['payload_sha256']==select[-1]['payload_sha256']
assert inventory_before(rr+[fake],rev_at)[v]['payload_sha256']=='correction-test-marker'
# Use exactly the chosen version and predecessors even if collection progresses while checking.
cut=v+timedelta(minutes=22);sub=[r for r in rr if tm(r['valid_utc'])<=v]
if ready<=cut:
    assert evaluate(d,cut,sub)['reason']=='fresh'
    assert evaluate(d,cut+timedelta(milliseconds=1),sub)['metros']['charlotte']['latest_15m']['status']=='unknown'
    hole=[r for r in sub if tm(r['valid_utc'])!=v-timedelta(minutes=30)]
    missing=evaluate(d,cut,hole)['metros']['st_louis']
    assert missing['latest_15m']['status']=='available'
    assert missing['rolling_1h']['status']=='unknown' and missing['rolling_3h']['status']=='unknown'
# An unchanged index response on re-poll cannot make the source available at index time.
for r in rr:
    if tm(r['index_seen_utc'])<tm(r['ready_utc']) and r['receipt_kind']=='new_valid_time':
        assert tm(r['valid_utc']) not in inventory_before(rr,tm(r['index_seen_utc']))
for r in pp: assert tm(r['start_utc'])<=tm(r['end_utc']) and all(tm(i['utc'])<=tm(r['end_utc']) for i in r['indexes'])
print(json.dumps({'event_count':len(rr),'poll_count':len(pp),'strict_pre_receipt_exclusion':True,'correction_timing':True,'stale_and_missing_history_checked':ready<=cut}))
