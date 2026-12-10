import json,tempfile,unittest
from pathlib import Path
from summarize import compute,dt
def ts(v):return '2026-12-14T'+v+':00Z'
def wr(p,j):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(j))
class Journal(unittest.TestCase):
 def test_missing_future_orphan_and_stale(self):
  with tempfile.TemporaryDirectory() as loc:
   root=Path(loc);runner=root/'runner'
   wr(runner/'plan.json',dict(first_slot_utc=ts('06:00'),last_slot_utc=ts('06:25'),evaluation_start_utc=ts('06:05'),evaluation_end_utc=ts('06:25')))
   beats=[]
   def beat(slot,at):
    beats.append(dict(slot_utc=ts(slot),started_utc=ts(slot),ended_utc=ts(at),decision_utc=ts(at)))
   def clock(at,category):
    m=dict(wet_clock=category,modes={},basin_6h_radar={'status':'unknown'});wr(root/f'decision/clocks/{at}.json',dict(at_utc=ts(at),metros={'st_louis':m,'charlotte':m}))
   beat('06:00','06:01');clock('06:01','below');beat('06:05','06:05');clock('06:05','unknown')
   clock('06:11','meets') # a score without a heartbeat cannot turn the missed slot wet
   beat('06:15','06:20');clock('06:20','meets') # score crossed into the next cadence slot
   (runner/'heartbeats.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in beats))
   s=compute(root,dt(ts('06:21')));c=s['metros']['st_louis']['slot_counts']
   self.assertEqual(c,dict(wet_benchmark=0,below_benchmark=1,unknown_coverage=1,unknown_no_on_time_decision=2,pending_current_slot=1,future=1))
   self.assertEqual(s['slot_status_counts']['off_slot_decision'],1);self.assertEqual(len(s['unmatched_decisions']),2)
   self.assertEqual(s['phases']['evaluation']['slots'],4)
 def test_bracket_not_bootstrap(self):
  with tempfile.TemporaryDirectory() as loc:
   root=Path(loc);d=root/'radar';d.mkdir()
   def line(p,j):
    with p.open('a') as f:f.write(json.dumps(j)+'\n')
   def poll(start,valid,err=False):
    line(d/'polls.jsonl',dict(start_utc=ts(start),end_utc=ts(start),errors=['bad'] if err else [],indexes=[{'utc':ts(start),'url':'https://example.invalid/20261214/'}],missing_at_listing=[ts(valid)]))
   def ev(valid,ready,kind):
    line(d/'events.jsonl',dict(valid_utc=ts(valid),index_seen_utc=ts(ready),payload_received_utc=ts(ready),ready_utc=ts(ready),previous_sha256=None if kind=='new_valid_time' else 'test',receipt_kind=kind))
   poll('06:01','06:00');ev('05:45','06:01','new_valid_time');ev('06:00','06:05','new_valid_time');ev('06:00','06:06','reobserved_same_content');ev('06:00','06:07','revised')
   poll('06:16','06:15',True);ev('06:15','06:20','new_valid_time')
   r=compute(root,dt(ts('06:21')))['receipt']['radar'];self.assertEqual((r['valid_to_ready_seconds']['median'],r['bracketed_first_versions'],r['revisions'],r['same_content_reobservations']),(300,1,1,1))
if __name__=='__main__':unittest.main()
