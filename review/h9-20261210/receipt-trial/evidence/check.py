"""Validate a bounded evidence sample, and separately exercise parsing against the known 2025 June Charlotte flood."""
import argparse,statistics
from observe import *
def scan(root):
    p=sorted((root/'evidence'/'snapshots').glob('*/*.json'))
    if not p:raise ValueError('no snapshots')
    first={};out=[]
    for path in p:
        d=json.loads(path.read_text()); assert len(d['sources'])==11
        statuses={}; seen={}
        for r in d['records']:
            key=tuple(r[k] for k in ('kind','domain','key','version'));s=first.setdefault(key,r['first_seen_utc'])
            assert s==r['first_seen_utc']<=r['received_utc']<=d['ended_utc']
            assert digest(canonical(r['payload']).encode())==r['version']
            if r['kind']=='gauge':
                q=r['payload'];assert parse(q['valid_utc'])<=parse(r['received_utc']); group=(r['domain'],q['site'])
                if group not in seen or q['valid_utc']>seen[group]['valid_utc']:seen[group]=dict(**q,received_utc=r['received_utc'])
        for dom,c in DOMAINS.items():
            gauges=[v for (m,site),v in seen.items() if m==dom];ages=[(parse(v['received_utc'])-parse(v['valid_utc'])).total_seconds()/60 for v in gauges]
            rows=[r for r in d['records'] if r['domain']==dom]
            m=[s for s in d['sources'] if s['domain'] in (dom,'both')]
            statuses[dom]=dict(sources_complete=all(s['status']=='ok' for s in m),latest_gauges=len(gauges),new_gauge_versions=sum(s['new_versions'] for s in m if s['kind']=='gauge'),observed_sample_versions=sum(r['kind']=='gauge' for r in rows),latest_gauge_ages_min={'min':round(min(ages),1),'median':round(statistics.median(ages),1),'max':round(max(ages),1)} if ages else None,latest_provisional=sum(str(v['approval']).lower()=='provisional' for v in gauges),cap_current=sum(r['kind']=='cap' for r in rows),ffw_versions_24h=sum(r['kind']=='ffw' for r in rows),tracked_lsr_rows_48h=sum(r['kind']=='lsr' for r in rows))
        out.append(dict(started_utc=d['started_utc'],ended_utc=d['ended_utc'],sources=d['sources'],summary=statuses,snapshot_relpath=path.relative_to(root).as_posix(),snapshot_sha256=digest(path.read_bytes())))
    return out
def historical():
    # Data retrieval is contemporary. No pretense that the current receipt clock dates from the event.
    clock=parse('2025-06-13T23:30:00Z');qq=[q for q in queries(clock) if q['domain']=='charlotte' and q['wfo']=='GSP']
    out={}
    with ThreadPoolExecutor(2) as pool:
        for q,(m,rows) in zip(qq,pool.map(lambda q:collect(q,clock),qq)):
            assert m['status']=='ok',m
            r=[i for i in rows if i['kind']=='ffw' and i['payload']['event']==4 or i['kind']=='lsr' and i['payload']['event_type']=='FLASH FLOOD' and '2025-06-13T00:00:00'<=i['payload']['observed_utc']<'2025-06-13T06:00:00']
            out[q['kind']]=dict(url=q['url'],sha256=m['sha256'],received_utc=m['received_utc'],records=r)
    ff=out['ffw']['records'];ls=out['lsr']['records']
    assert len(ff)==3 and len({(a['payload']['lat'],a['payload']['lon']) for a in ls})==7,(len(ff),len(ls))
    n=0
    for a in ls:
        p=a['payload']
        if any(v['payload']['begin_utc']<=p['observed_utc']<v['payload']['end_utc'] and ogr.CreateGeometryFromJson(canonical(v['payload']['geometry'])).Intersects(ogr.CreateGeometryFromWkt(f"POINT ({p['lon']} {p['lat']})")) for v in ff):n+=1
    assert n==6
    return dict(case='2025-06-13 00–06Z Charlotte, separate impact-positive illustration',purpose='archive parser and geometric verification only; not a live receipt or trial event',archived_warning_versions=len(ff),archived_reports=len(ls),under_warned_polygon_at_occurrence=n,sources={k:{f:x[f] for f in ['url','sha256','received_utc']} for k,x in out.items()})
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--state',required=True,type=Path);a.add_argument('--archive-test',action='store_true');a.add_argument('--out',required=True,type=Path);args=a.parse_args()
    data=dict(historical_parser_check=historical() if args.archive_test else None,live_polls=scan(args.state));args.out.write_text(json.dumps(data,indent=2)+'\n')
    print(canonical([{k:v for k,v in d.items() if k in ['started_utc','ended_utc','summary']} for d in data['live_polls']]))
