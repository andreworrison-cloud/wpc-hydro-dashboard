from pathlib import Path
import sys,json
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'phase4'))
import acquire as a
a.R=P/'raw'
from concurrent.futures import ThreadPoolExecutor,as_completed
cases=json.loads((P/'frozen.json').read_text());jobs=[]
with ThreadPoolExecutor(8)as e:
 for c in cases:
  t=a.utc(c['start'])
  for j in range(1,25):jobs.append((c['id'],f'q{j:02}',e.submit(a.mrms,c,f'q{j:02}','RadarOnly_QPE_15M',t+j*a.H/4)))
  jobs.append((c['id'],'pass2',e.submit(a.mrms,c,'pass2','MultiSensor_QPE_06H_Pass2',t+6*a.H)))
 rows=[]
 for k,n,f in jobs:
  try:f.result();r=dict(case=k,source=n,status='complete')
  except Exception as ex:r=dict(case=k,source=n,status='gap',error=repr(ex))
  rows.append(r);print(r,flush=True);(P/'publish/rain-acquisition.json').write_text(json.dumps(rows,indent=2)+'\n')
