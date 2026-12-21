"""Run the post-shift audit on the bounded receipt journal and keep later evidence separate."""
import argparse,json,subprocess,sys,hashlib
from pathlib import Path
from datetime import datetime,timezone,timedelta
B=Path(__file__).resolve().parents[1]
def date(x):return datetime.fromisoformat(x.replace('Z','+00:00'))
def iso(x):return x.isoformat().replace('+00:00','Z')
def call(script,args):
 p=subprocess.run([sys.executable,str(B/script),*map(str,args)],capture_output=True,text=True)
 return {'script':script,'status':p.returncode,'diagnostic':(p.stderr or p.stdout)[-1200:]}
def save(p,data):p.write_text(json.dumps(data,indent=2,sort_keys=True,allow_nan=False)+'\n')
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--state',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args()
 frozen=json.loads((B/'window/selected.json').read_text());start,end=frozen['shift_start_utc'],frozen['shift_end_utc'];now=datetime.now(timezone.utc)
 if now<date(end)+timedelta(hours=1):p.error('verification interval is not over')
 conf=json.loads((a.state/'runner/launch.json').read_text());plan=json.loads((a.state/'runner/plan.json').read_text())
 if conf!={'mode':'window','id':'20261214-charlotte-wet-v1'} or date(plan['evaluation_start_utc'])!=date(start) or date(plan['evaluation_end_utc'])!=date(end):p.error('wrong marker or capture window')
 if a.out.exists():p.error('--out must be a new output directory; preserve previous evidence')
 a.out.mkdir(parents=True);steps=[]
 def execute(script,args):r=call(script,args);steps.append(r);save(a.out/'steps.json',steps);return r['status']==0
 execute('report/summarize.py',['--state',a.state,'--out',a.out])
 if list((a.state/'decision/clocks').glob('*.json')):execute('report/plot.py',['--state',a.state,'--out',a.out/'footprint.png'])
 execute('radar/verify_shift.py',['--start',start,'--end',end,'--out',a.out/'observed-rain'])
 execute('evidence/reconcile.py',['--state',a.state,'--start',start,'--end',end,'--out',a.out/'reconciled'])
 inp=a.out/'reconciled/reconciled.json'; args=['--state',a.state,'--as-of',iso(datetime.now(timezone.utc)),'--out',a.out/'verified.json']
 if inp.exists():args+=['--retrospective',inp]
 execute('decision/verify.py',args)
 files={str(f.relative_to(a.out)):hashlib.sha256(f.read_bytes()).hexdigest() for f in a.out.rglob('*') if f.is_file()};save(a.out/'sha256.json',files)
 print('Steps:',[(r['script'],r['status']) for r in steps]);return 0 if all(r['status']==0 for r in steps) else 2
if __name__=='__main__':sys.exit(main())
