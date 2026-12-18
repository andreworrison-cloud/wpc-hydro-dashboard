"""Freeze source cycles strictly before each existing 2026 shift; retain exact bytes and failures."""
from pathlib import Path
import sys,json
from concurrent.futures import ThreadPoolExecutor
P=Path(__file__).resolve().parent;ROOT=P.parent
sys.path.insert(0,str(ROOT/'surplus-windows'));from source import fetch_shift,tm,z,dt
cases=json.loads((ROOT/'h9-forward/cases.json').read_text())
rows=[dict(shift_id=c['id'],start_utc=c['start'],end_utc=z(tm(c['start'])+dt.timedelta(hours=6)))for c in cases]
(P/'forecast-forward-frozen.json').write_text(json.dumps(rows,indent=2)+'\n')
def one(c):
 p=P/(c['shift_id']+'-sources.json')
 try:
  a=fetch_shift(P/'cache',c)
  p.write_text(json.dumps(a,indent=2)+'\n');print(c['shift_id'],'complete',flush=True);return dict(shift=c['shift_id'],status='complete')
 except Exception as e:
  print(c['shift_id'],'gap',repr(e),flush=True);return dict(shift=c['shift_id'],status='gap',error=repr(e))
# 2 outer × 3 source fetch workers; exact same preceding cycle as 2025.
with ThreadPoolExecutor(2) as e:res=list(e.map(one,rows))
(P/'forecast-fetch-status.json').write_text(json.dumps(res,indent=2)+'\n')
