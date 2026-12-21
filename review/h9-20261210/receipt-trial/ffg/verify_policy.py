"""Exercise receipt-boundary, retention, revision, reversion, corruption and exact expiry offline."""
import argparse, datetime as dt, json, tempfile
from pathlib import Path
import observe as o

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw',type=Path,required=True,help='a complete 1/3/6h WPC source GRIB')
    parser.add_argument('--name',required=True,help='5kmffg_YYYYMMDDHH.g2 original hourly snapshot')
    ns=parser.parse_args();raw=ns.raw.read_bytes();m=o.complete(raw);req=o.req
    req(m>=3,'incomplete input');n=int.from_bytes(raw[8:16],'big');rev=raw[n:]+raw[:n];req(o.sha(raw)!=o.sha(rev),'bad test fixture')
    snap=dt.datetime.strptime(ns.name[7:17],'%Y%m%d%H').replace(tzinfo=dt.timezone.utc);ls=('href="'+ns.name+'"').encode()
    t=snap+dt.timedelta(minutes=30);body=raw
    def clock():
        nonlocal t
        t+=dt.timedelta(milliseconds=100);return t
    def fetch(url,cap):
        b=ls if url==o.SOURCE else body
        return b,dict(sha256=o.sha(b),bytes=len(b),url=url,requested_utc=o.stamp(clock()),received_utc=o.stamp(clock()),source_last_modified=None,source_etag=None)
    with tempfile.TemporaryDirectory() as fn:
        state=Path(fn)
        a=o.observe(state,fetch,clock);req(a['status']=='ok',str(a));t1=t
        req(not o.asof(state,o.parse(a['first_validated_utc'])-dt.timedelta(microseconds=1))['usable'],'prevalidation lookahead');req(o.asof(state,a['first_validated_utc'])['usable'],'validation boundary')
        b=o.observe(state,fetch,clock);req(not b['new_version'] and a['first_received_utc']==b['first_received_utc'],'duplicate changed first receipt')
        body=rev;c=o.observe(state,fetch,clock);req(c['new_version'] and c['versions_for_snapshot']==2 and o.asof(state,t)['version_sha256']==o.sha(rev),'revision lost')
        req(o.asof(state,t1)['version_sha256']==o.sha(raw),'revision leaked backward')
        body=raw;d=o.observe(state,fetch,clock);req(not d['new_version'] and o.asof(state,t)['version_sha256']==o.sha(raw),'reversion lost')
        body=b'incomplete GRIB';e=o.observe(state,fetch,clock);w=o.asof(state,t);req(e['status']=='error' and w['usable'] and w['last_poll_status']=='error','failure overwrote last valid')
        req(o.asof(state,c['expires_utc'])['reason']=='expired','expiry boundary')
        bad=state/w['crops']['st_louis']['path'];bad.write_bytes(b'bad');w=o.asof(state,t);req(not w['usable'] and 'corrupt' in w['reason'],'crop corruption overlooked')
    print('PASS: validation boundary, dedup, revision, reversion, as-of isolation, failure, expiry and integrity.')
if __name__=='__main__':main()
