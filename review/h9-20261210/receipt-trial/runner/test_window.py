"""Ensure the two runners divide the 108 frozen slots and cannot recreate missed observations."""
import datetime, json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import run as r
class WindowTest(unittest.TestCase):
 def test_plan_and_late_start(self):
  marker={'mode':'window','id':'20261214-charlotte-wet-v1'}
  cfg=r.plan(marker);first,split,end=[r.utc(cfg[k]) for k in ('first_slot_utc','split_utc','last_slot_utc')]
  d=datetime.timedelta(minutes=5);slots=[first+i*d for i in range(int((end-first)/d)+1)];self.assertEqual(len(slots),108);self.assertEqual(len([t for t in slots if t<split]),54);self.assertEqual(len([t for t in slots if t>=r.utc(cfg['evaluation_start_utc'])]),72)
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)
   with patch.object(r,'now',return_value=end+d), patch.object(r,'poll',side_effect=AssertionError('past slot was backfilled')):
    r.run(p,marker,1,False);r.run(p,marker,2,False)
   self.assertFalse((p/'runner/heartbeats.jsonl').exists())
   with self.assertRaises(ValueError):r.run(p,{**marker,'id':'wrong-marker'},2,False)
 def test_late_handoff(self):
  marker={'mode':'window','id':'20261214-charlotte-wet-v1'};cfg=r.plan(marker);end=r.utc(cfg['last_slot_utc']);seen=[]
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);(p/'runner').mkdir();r.fixed(p/'runner/plan.json',cfg);r.fixed(p/'runner/launch.json',marker)
   with patch.object(r,'now',return_value=end+datetime.timedelta(seconds=45)),patch.object(r,'poll',side_effect=lambda state,slot,evidence:seen.append((slot,evidence))):r.run(p,marker,2,False)
   self.assertEqual(seen,[(end,True)])
if __name__=='__main__':unittest.main()
