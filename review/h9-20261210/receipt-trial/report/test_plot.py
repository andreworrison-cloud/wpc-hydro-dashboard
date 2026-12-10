import json,tempfile,unittest
from pathlib import Path
from PIL import Image
from plot import MODES,dt,draw,points
def t(v):return '2026-12-14T'+v+':00Z'
def wr(p,j):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(j))
class DeskPlot(unittest.TestCase):
 def test_gaps_are_not_points(self):
  with tempfile.TemporaryDirectory() as td:
   state=Path(td);runner=state/'runner';wr(runner/'plan.json',dict(first_slot_utc=t('06:00'),last_slot_utc=t('06:25'),evaluation_start_utc=t('06:05'),evaluation_end_utc=t('06:30')))
   beats=[]
   def record(slot,actual,category,n):
    b=dict(slot_utc=t(slot),started_utc=t(slot),ended_utc=t(actual),decision_utc=t(actual));beats.append(b)
    z=dict(wet_clock=category,footprint_cells=100,common_valid=n,modes={k:dict(cells_at_mark_on_common=(5 if k=='h1' else 0) if n else None,max_in=None) for k,*_ in MODES})
    wr(state/f'decision/clocks/{actual}.json',dict(at_utc=t(actual),metros={'charlotte':z,'st_louis':z}))
   record('06:00','06:01','meets',95);record('06:05','06:06','unknown',0);record('06:15','06:16','meets',100)
   (runner/'heartbeats.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in beats))
   at=dt(t('06:22'));s,data,first,last,boundary=points(state,at);p=data['charlotte']
   self.assertEqual([r['status'] for r in p],['normal','unknown','missed','normal','pending','future'])
   self.assertEqual(p[0]['values']['h1'],100*5/95);self.assertTrue(not p[1]['values'] and not p[2]['values']);self.assertEqual(boundary,dt(t('06:05')))
   out=state/'test.png';draw(state,at,out)
   with Image.open(out) as im:self.assertEqual(im.size,(1640,1000));self.assertEqual(im.format,'PNG')
 def test_no_synthetic_empty_plot(self):
  with tempfile.TemporaryDirectory() as td:
   d=Path(td)
   with self.assertRaises(ValueError):draw(d,dt(t('06:10')),d/'test.png')
   self.assertFalse((d/'test.png').exists())
if __name__=='__main__':unittest.main()
