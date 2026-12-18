"""Bounded, UTC-slot research observer. Late starts stay in the journal; absent slots are never recreated."""
import argparse, concurrent.futures, datetime as dt, fcntl, json, os, pathlib, subprocess, sys, time
from datetime import timedelta
D=pathlib.Path; UTC=dt.timezone.utc; HERE=D(__file__).resolve().parent; B=HERE.parent
def now(): return dt.datetime.now(UTC)
def utc(s):
    d=dt.datetime.fromisoformat(s.replace('Z','+00:00'))
    if not d.tzinfo: raise ValueError('timezone required')
    return d.astimezone(UTC)
def fmt(t):return t.isoformat(timespec='microseconds').replace('+00:00','Z')
def append(f,row):
    with f.open('a') as out:
        out.write(json.dumps(row,separators=(',',':'),allow_nan=False)+'\n');out.flush();os.fsync(out.fileno())
def fixed(p,data):
    if p.exists():
        if json.loads(p.read_text())!=data:raise ValueError('existing, different '+str(p))
    else:
        with p.open('x') as f:json.dump(data,f,sort_keys=True,indent=2)
def plan(launch):
    mode=launch['mode']
    if mode=='window':
        frozen=json.loads((B/'window/selected.json').read_text())
        a,b,c=[utc(frozen[k]) for k in ('warmup_start_utc','shift_start_utc','shift_end_utc')]
        if (b-a,c-b)!=(timedelta(hours=3),timedelta(hours=6)):raise ValueError('unexpected frozen window')
        return dict(first_slot_utc=fmt(a),last_slot_utc=fmt(c-timedelta(minutes=5)),evaluation_start_utc=fmt(b),evaluation_end_utc=fmt(c),split_utc=fmt(b+timedelta(hours=1,minutes=30)),interval_minutes=5,mode=mode)
    if mode!='smoke':raise ValueError('invalid launch mode')
    a=now().replace(second=0,microsecond=0)
    a=a-timedelta(minutes=a.minute%5)
    return dict(first_slot_utc=fmt(a),last_slot_utc=fmt(a+timedelta(minutes=10)),evaluation_start_utc=fmt(a),evaluation_end_utc=fmt(a+timedelta(minutes=15)),split_utc=fmt(a+timedelta(minutes=10)),interval_minutes=5,mode=mode)
def call(script,state,args=()):
    try:
        started=fmt(now());p=subprocess.run([sys.executable,str(B/script),'--state',str(state),*args],capture_output=True,text=True,timeout=125)
        return dict(started_utc=started,ended_utc=fmt(now()),exit_code=p.returncode,detail=(p.stderr[-360:] if p.returncode else None))
    except Exception as exc:return dict(started_utc=started,ended_utc=fmt(now()),exit_code=-1,detail=str(exc)[:360])
def poll(state,slot,evidence):
    r=state/'runner';started=now();sources=['radar','ffg']+(['evidence'] if evidence else [])
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        res=dict(zip(sources,ex.map(lambda name:call(name+'/observe.py',state),sources)))
    decision=fmt(now()); check=call('decision/score.py',state,['--at',decision]);res['decision']=check
    h=dict(slot_utc=fmt(slot),started_utc=fmt(started),decision_utc=decision if check['exit_code']==0 else None,ended_utc=fmt(now()),source_adapters=res,runner_id=os.environ.get('GITHUB_RUN_ID','local')+'/'+os.environ.get('GITHUB_JOB','local'),run_attempt=os.environ.get('GITHUB_RUN_ATTEMPT','1'))
    append(r/'heartbeats.jsonl',h);print(json.dumps(h),flush=True)
def run(state,launch,leg,spot):
    state.mkdir(parents=True,exist_ok=True);r=state/'runner';r.mkdir(exist_ok=True)
    with (r/'single.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if spot:poll(state,now(),True);return
        if leg==1 and not (r/'plan.json').exists():
            cfg=plan(launch)
            if utc(cfg['first_slot_utc'])-now()>timedelta(minutes=60):raise ValueError('too early for bounded job; start within one hour before warm-up')
            fixed(r/'plan.json',cfg);fixed(r/'launch.json',launch)
        cfg=json.loads((r/'plan.json').read_text())
        if json.loads((r/'launch.json').read_text())!=launch:raise ValueError('wrong checkpoint')
        beg,end,split=[utc(cfg[k]) for k in ('first_slot_utc','last_slot_utc','split_utc')]
        if leg==1:end=split-timedelta(minutes=5)
        else:beg=split
        already={json.loads(s)['slot_utc'] for s in (r/'heartbeats.jsonl').read_text().splitlines() if s.strip()} if (r/'heartbeats.jsonl').exists() else set()
        slot=beg;first=True
        while slot<=end:
            if fmt(slot) not in already and now()<slot+timedelta(minutes=5):
                while (wait:=(slot-now()).total_seconds())>0:time.sleep(min(30,wait))
                poll(state,slot,first or slot.minute%30==0 or slot==end);first=False
            slot+=timedelta(minutes=5)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--state',required=True,type=D);p.add_argument('--launch',type=D);p.add_argument('--leg',type=int,choices=(1,2));p.add_argument('--spot',action='store_true');a=p.parse_args()
    if not a.spot and not(a.launch and a.leg):p.error('use --spot or both --leg and --launch')
    run(a.state,json.loads(a.launch.read_text()) if a.launch else {},a.leg,a.spot)
if __name__=='__main__':main()
