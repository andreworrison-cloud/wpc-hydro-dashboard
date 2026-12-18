"""Exercise conditional revalidation without recording synthetic events in the research archive."""
import argparse,datetime as dt,tempfile
from pathlib import Path
from email.utils import format_datetime
import observe as o

def exercise(raw,name,mode):
    snap=dt.datetime.strptime(name[7:17],'%Y%m%d%H').replace(tzinfo=dt.timezone.utc)
    t=snap+dt.timedelta(minutes=30);body=raw;etag=None if mode=='date' else '"version_1"';modified=format_datetime(snap,usegmt=True);sent=[]
    def clock():
        nonlocal t
        t+=dt.timedelta(milliseconds=2);return t
    def fetch(url,cap,cond=None):
        is_listing=url==o.SOURCE
        if not is_listing:sent.append(cond or {})
        is304=bool(cond and (cond.get('If-Modified-Since')==modified or cond.get('If-None-Match')==etag));data=(('href="'+name+'"').encode() if is_listing else b'' if is304 else body)
        return data,dict(sha256=None if is304 else o.sha(data),bytes=len(data),url=url,requested_utc=o.stamp(clock()),received_utc=o.stamp(clock()),source_last_modified=None if is304 else modified,source_etag=etag,http_status=304 if is304 else 200)
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);first=o.observe(root,fetch,clock);assert first['usable'] and sent[-1]=={}
        b=o.observe(root,fetch,clock);field='If-Modified-Since' if mode=='date' else 'If-None-Match';assert list(sent[-1])==[field] and b['http']['http_status']==304 and b['http']['bytes']==0 and b['first_received_utc']==first['first_received_utc'] and b['last_full_body_received_utc']==first['http']['received_utc']
        n=int.from_bytes(raw[8:16],'big');body=raw[n:]+raw[:n]
        # If both versions have identical upstream validator, only a full body proves change.
        c=o.observe(root,fetch,clock);assert c['version_sha256']==first['version_sha256']
        t+=dt.timedelta(minutes=o.FULL_CHECK_MINUTES);d=o.observe(root,fetch,clock);assert sent[-1]=={} and d['new_version'] and d['version_sha256']==o.sha(body)
        if mode=='strong':
            body=raw;etag='"version_2"';e=o.observe(root,fetch,clock);assert e['http']['http_status']==200 and e['version_sha256']==o.sha(raw) and e['first_received_utc']==first['first_received_utc']
        corrupt=root/'ffg'/d['crops']['charlotte']['path'];corrupt.write_bytes(b'bad crop')
        f=o.observe(root,fetch,clock);assert f['usable'] and sent[-1]=={} and o.asof(root,t)['usable']
        t=snap+dt.timedelta(hours=3,minutes=1);exp=o.observe(root,fetch,clock);assert not exp['usable']
    print(mode,'conditional: reuse, no fake body, 15-minute hard recheck, corruption repair, expiry passed')
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--name',required=True);ns=p.parse_args()
    for m in ('strong','date'):exercise(ns.raw.read_bytes(),ns.name,m)
if __name__=='__main__':main()
