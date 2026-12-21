"""Read only an H9 journal; write a bounded-session report. Python 3.10+, standard library."""
from __future__ import annotations
import argparse,json,sqlite3,statistics
from collections import Counter,defaultdict
from datetime import datetime,timedelta,timezone
from pathlib import Path
UTC=timezone.utc
METROS={'charlotte':'Charlotte–Mecklenburg','st_louis':'St. Louis'}
def dt(t):
    if not t:return None
    if isinstance(t,str):t=datetime.fromisoformat(t.replace('Z','+00:00'))
    if t.tzinfo is None:raise ValueError('UTC offset required')
    return t.astimezone(UTC)
def iso(t):return t.isoformat(timespec='microseconds').replace('+00:00','Z')
def obj(p):return json.loads(p.read_text())
def lines(p):return [json.loads(s) for s in p.read_text().splitlines() if s.strip()] if p.exists() else []
def stat(samples):
    if not samples:return dict(n=0,min=None,median=None,max=None)
    return dict(n=len(samples),min=round(min(samples),2),median=round(statistics.median(samples),2),max=round(max(samples),2))
def read_db(p,sql):
    if not p.exists():return []
    with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:return db.execute(sql).fetchall()
def latency(root,cut):
    polls=[r for r in lines(root/'radar/polls.jsonl') if dt(r['end_utc'])<=cut]
    polls.sort(key=lambda r:dt(r['start_utc']))
    # Include a first-time radar value in the latency sample only if the listing from a
    # previous successful poll explicitly showed its expected time absent.
    neg=defaultdict(list)
    for p in polls:
        if p.get('errors') or not p.get('indexes'):continue
        for val in p.get('missing_at_listing',[]):
            for source in p['indexes']:
                day=dt(val).strftime('%Y%m%d')
                if day in source.get('url',''):neg[dt(val)].append(dt(source['utc']))
    ev=[x for x in lines(root/'radar/events.jsonl') if dt(x['ready_utc'])<=cut]
    br=[]
    for r in ev:
        if r.get('previous_sha256') or r.get('receipt_kind')!='new_valid_time':continue
        val,seen,ready,recv=map(dt,[r['valid_utc'],r['index_seen_utc'],r['ready_utc'],r['payload_received_utc']])
        pre=max((s for s in neg[val] if s<seen),default=None)
        if pre is None:continue
        br.append(dict(valid_utc=iso(val),last_listed_absent_utc=iso(pre),first_seen_utc=iso(seen),payload_received_utc=iso(recv),ready_utc=iso(ready),valid_to_ready_seconds=(ready-val).total_seconds(),listing_bracket_seconds=(seen-pre).total_seconds(),receipt_to_ready_seconds=(ready-recv).total_seconds()))
    fp=[json.loads(v) for v, in read_db(root/'ffg/ffg.sqlite3','select receipt from polls')]
    fp=[r for r in fp if dt(r['finished_utc'])<=cut];fp.sort(key=lambda r:dt(r['finished_utc']))
    fv=[(n,h,dt(rec),dt(ready),json.loads(s)) for n,h,rec,ready,s in read_db(root/'ffg/ffg.sqlite3','select name,sha,received,ready,payload from versions') if dt(ready)<=cut]
    # This collector checks newest candidate rather than all potential versions. Do not
    # invent a negative listing for a revision, nor call a filename timestamp an issuance.
    seen=Counter(n for n,_,_,_,_ in fv)
    return dict(radar=dict(completed_polls=len(polls),polls_with_errors=sum(bool(r.get('errors')) for r in polls),version_records=len(ev),revisions=sum(r.get('receipt_kind')=='revised' for r in ev),same_content_reobservations=sum(r.get('receipt_kind')=='reobserved_same_content' for r in ev),bracketed_first_versions=len(br),valid_to_ready_seconds=stat([x['valid_to_ready_seconds'] for x in br]),listing_bracket_seconds=stat([x['listing_bracket_seconds'] for x in br]),receipt_to_ready_seconds=stat([x['receipt_to_ready_seconds'] for x in br]),records=br),ffg=dict(completed_polls=len(fp),poll_status_counts=dict(Counter(r.get('status','unknown') for r in fp)),named_snapshots=len(seen),payload_versions=len(fv),same_name_additional_versions=sum(n-1 for n in seen.values()),payload_to_ready_seconds=stat([(ready-rec).total_seconds() for _,_,rec,ready,_ in fv])))
def evid(root,cut,es=None,ee=None):
    snapshots=[s for f in sorted((root/'evidence/snapshots').glob('*/*.json')) if dt((s:=obj(f))['ended_utc'])<=cut]
    if not snapshots:return dict(snapshots=0,latest_snapshot=None,metros={})
    s=max(snapshots,key=lambda x:dt(x['ended_utc']));out={}
    for m in METROS:
        city=m.replace('_','-');records=[r for r in s['records'] if r['domain']==city]
        sources=[r for r in s['sources'] if r['domain'] in (city,'both')];status=defaultdict(list)
        for r in sources:status[r['kind']].append(r.get('status','unknown'))
        gauges={}
        for r in records:
            if r['kind']=='gauge':
                q=r['payload'];site=q['site']
                if site not in gauges or dt(q['valid_utc'])>dt(gauges[site]['valid_utc']):gauges[site]=q
        out[m]=dict(latest_snapshot_source_status={k:dict(Counter(v)) for k,v in status.items()},gauge_sites=len(gauges),latest_approval_counts=dict(Counter(q.get('approval') for q in gauges.values())),latest_gauge_age_at_snapshot_minutes=stat([(dt(s['ended_utc'])-dt(q['valid_utc'])).total_seconds()/60 for q in gauges.values()]),version_counts_last_snapshot=dict(Counter(r['kind'] for r in records if r['kind']!='gauge')),flash_flood_lsr_versions=sum(r['kind']=='lsr' and r['payload'].get('event_type')=='FLASH FLOOD' for r in records))
    encounters={}
    if es is not None and ee is not None:
        for m in METROS:
            city=m.replace('_','-'); ff={};rp={}
            for x in snapshots:
                for rec in x['records']:
                    if rec['domain']!=city:continue
                    v=rec['payload'];ident=rec['key']
                    if rec['kind']=='ffw' and dt(v['begin_utc'])<ee and dt(v['end_utc'])>es and dt(v['issued_utc'])<=cut and dt(v['begin_utc'])<=cut:
                        ff[(ident,rec['version'])]=[v['product_id'],v['begin_utc'],v['end_utc'],rec['first_seen_utc']]
                    elif rec['kind']=='lsr' and v['event_type']=='FLASH FLOOD' and es<=dt(v['observed_utc'])<ee and dt(v['observed_utc'])<=cut:
                        rp.setdefault(ident,set()).add(v['product_id'])
            encounters[m]=dict(window_started=es<=cut,distinct_report_keys_observed_in_window=len(rp) if es<=cut else None,distinct_received_warning_versions_overlapping_window=len(ff) if es<=cut else None,warning_version_keys=list(ff.values()),report_bulletins={k:sorted(v) for k,v in rp.items()})
    return dict(snapshots=len(snapshots),latest_snapshot=s['ended_utc'],snapshot_status=s['status'],metros=out,received_evaluation_window_evidence=encounters)
def compute(root,cut):
    clocks={dt(c['at_utc']):c for f in sorted((root/'decision/clocks').glob('*.json')) if dt((c:=obj(f))['at_utc'])<=cut}
    pp=root/'runner/plan.json';plan=obj(pp) if pp.exists() else None
    hearts=defaultdict(list)
    for h in lines(root/'runner/heartbeats.jsonl'):
        if dt(h.get('ended_utc')) and dt(h['ended_utc'])<=cut:hearts[dt(h['slot_utc'])].append(h)
    rows=[];matched=set()
    es=dt(plan.get('evaluation_start_utc')) if plan else None
    ee=dt(plan.get('evaluation_end_utc')) if plan else None
    if plan:
        start,end=map(dt,[plan['first_slot_utc'],plan['last_slot_utc']])
        if start>end or (end-start).total_seconds()>86400*31:raise ValueError('invalid session bounds')
        slot=start
        while slot<=end:
            row=dict(slot_utc=iso(slot),status='future' if slot>cut else ('awaiting_completion' if cut<slot+timedelta(minutes=5) else 'missing_heartbeat'),decision_utc=None)
            if es and ee:row['phase']='warm_up' if slot<es else ('evaluation' if slot<ee else 'follow_up')
            if slot<=cut and slot in hearts:
                hh=hearts[slot];row['heartbeat_count']=len(hh);row['status']='multiple_heartbeats' if len(hh)>1 else 'unscored'
                if len(hh)==1:
                    h=hh[0];at=dt(h.get('decision_utc'));beg=dt(h.get('started_utc'));fin=dt(h.get('ended_utc'));row['started_utc']=iso(beg) if beg else None;row['ended_utc']=iso(fin) if fin else None
                    if at and at in matched:row['status']='reused_decision'
                    elif at and at in clocks and beg and fin and slot<=beg<=at<=fin and at<slot+timedelta(minutes=5):
                        row.update(status='scored',decision_utc=iso(at));matched.add(at)
                    elif at and at in clocks:row['status']='off_slot_decision'
            rows.append(row);slot+=timedelta(minutes=5)
    # No runner plan: show spot decisions with their actual UTC and never invent coverage.
    if not plan:
        for at in sorted(clocks):rows.append(dict(slot_utc=None,decision_utc=iso(at),status='unplanned_spot'));matched.add(at)
    stats={}
    for m in METROS:
        counts=Counter();maxes={'h1':[],'h3':[]};coverage=[];ffg=Counter();q6=Counter()
        for r in rows:
            c=clocks.get(dt(r['decision_utc']));v=(c or {}).get('metros',{}).get(m,{})
            if r['status']=='future':category='future'
            elif r['status']=='awaiting_completion':category='pending_current_slot'
            elif c is None:category='unknown_no_on_time_decision'
            else:
                category={'meets':'wet_benchmark','below':'below_benchmark','unknown':'unknown_coverage'}.get(v.get('wet_clock'),'unknown_coverage')
                if v.get('footprint_cells'):coverage.append(v['common_valid']/v['footprint_cells']*100)
                for key in maxes:
                    val=v.get('modes',{}).get(key,{}).get('max_in')
                    if val is not None:maxes[key].append((val,c['at_utc']))
                q6[v.get('basin_6h_radar',{}).get('status','unknown')]+=1;ffg['usable' if c.get('ffg',{}).get('usable') else 'unusable_or_unknown']+=1
            counts[category]+=1;r.setdefault('metros',{})[m]=category
        stats[m]=dict(slot_counts={k:counts[k] for k in ('wet_benchmark','below_benchmark','unknown_coverage','unknown_no_on_time_decision','pending_current_slot','future')},max_rain_at_any_available_cell={k:({'inches':max(v)[0],'decision_utc':next(t for x,t in v if x==max(v)[0])} if v else None) for k,v in maxes.items()},common_coverage_pct=stat(coverage),six_hour_basin_status_on_scored_clocks=dict(q6),ffg_on_scored_clocks=dict(ffg))
    phases={}
    if es and ee:
        for key in ('warm_up','evaluation','follow_up'):
            rr=[r for r in rows if r.get('phase')==key]
            phases[key]=dict(slots=len(rr),metros={m:dict(Counter(r['metros'][m] for r in rr)) for m in METROS})
    return dict(as_of_utc=iso(cut),plan=plan,phases=phases,planned_slots=len(rows) if plan else None,slot_status_counts=dict(Counter(r['status'] for r in rows)),unmatched_decisions=[iso(at) for at in sorted(set(clocks)-matched)],metros=stats,slots=rows,receipt=latency(root,cut),evidence=evid(root,cut,es,ee))
def markdown(s):
    p=s['plan'];t=s['as_of_utc'];a=['# H9 silent receipt trial',f'As of **{t}**.','']
    if p:a.append(f"Planned five-minute UTC slots: {p['first_slot_utc']} through {p['last_slot_utc']} inclusive ({s['planned_slots']}).")
    else:a.append('**Unscheduled spot observations only.** No runner plan in this state; cadence, missed slots and shift completeness cannot be established.')
    a +=['','| Metro | Wet benchmark | Below benchmark | Unknown data | Missing / unscored slot | Pending | Future | Max 1h | Max 3h |','|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for m,n in METROS.items():
        x=s['metros'][m];v=x['slot_counts'];h=x['max_rain_at_any_available_cell'];mx=lambda k:'—' if not h[k] else f"{h[k]['inches']:.2f} in"
        a.append(f"| {n} | {v['wet_benchmark']} | {v['below_benchmark']} | {v['unknown_coverage']} | {v['unknown_no_on_time_decision']} | {v['pending_current_slot']} | {v['future']} | {mx('h1')} | {mx('h3')} |")
    a+=['','Counts are mutually exclusive within each metro. Below the wet benchmark may still mean measurable rain. The benchmark asks whether ≥1% of the fixed native grid crossed 0.50 in/1h or 1.00 in/3h, subject to coverage. Maxima are single available radar cells over the scored clocks, not basin means. Successive clocks overlap.', '']
    if s.get('phases'):
        a+=['| Evaluation window only | Wet | Below | Unknown data | Missing / unscored | Pending | Future |','|---|---:|---:|---:|---:|---:|---:|']
        for m,n in METROS.items():
            v=s['phases']['evaluation']['metros'][m]
            a.append('| '+n+' | '+' | '.join(str(v.get(k,0)) for k in ('wet_benchmark','below_benchmark','unknown_coverage','unknown_no_on_time_decision','pending_current_slot','future'))+' |')
        a.append('')
    r=s['receipt']['radar'];f=s['receipt']['ffg'];l=r['valid_to_ready_seconds']
    a += [f"**MRMS:** {r['completed_polls']} completed polls; {r['version_records']} numerical versions, {r['revisions']} revisions. {r['bracketed_first_versions']} first versions were explicitly absent on an earlier successful listing and seen later."+(f" Median valid-end to local numerical availability for those versions: {l['median']/60:.2f} min." if l['n'] else " No first-arrival latency estimate yet."),f"**RFC FFG:** {f['completed_polls']} completed polls, {f['named_snapshots']} named snapshots, {f['same_name_additional_versions']} additional versions under an existing name. Source reference time and receipt at this collector are separate.",'']
    e=s['evidence']
    if e['latest_snapshot']:
        a+= [f"**Latest evidence snapshot:** {e['latest_snapshot']} ({e['snapshot_status']}). Gauge readings are by sample time and approval status. Counts below describe this snapshot’s lookbacks, not impacts caused during the session.",'']
        for m,v in e['metros'].items():
            statsrc=v['latest_snapshot_source_status'];w=v['version_counts_last_snapshot'];warn=str(w.get('ffw',0)) if statsrc.get('ffw') and set(statsrc['ffw'])=={'ok'} else 'unknown / incomplete';reports=str(v['flash_flood_lsr_versions']) if statsrc.get('lsr') and set(statsrc['lsr'])=={'ok'} else 'unknown / incomplete'
            a.append(f"- {METROS[m]}: {v['gauge_sites']} discharge sites ({', '.join(f'{k}: {n}' for k,n in v['latest_approval_counts'].items()) or 'approval unknown'}); archived FF.W polygon versions: {warn}; flash-flood LSR versions: {reports}.")
        actual=e.get('received_evaluation_window_evidence',{})
        if actual and any(x['window_started'] for x in actual.values()):
            a+=['','**Received evidence specific to the evaluation window** (as of cutoff; source coverage and late bulletins affect these counts):']
            for m,v in actual.items():
                a.append(f"- {METROS[m]}: {v['distinct_report_keys_observed_in_window']} distinct archived flash-flood report keys with occurrence in the interval; {v['distinct_received_warning_versions_overlapping_window']} distinct archived FF.W polygon versions whose effective intervals overlapped it.")
    else:a.append('No completed evidence snapshot by the report cutoff. Warnings, reports and stream response are unknown.')
    a+=['','Numerical availability means this collector validated the product. A missing/stale field, missed slot or absence of a public report cannot establish a dry basin, a flood miss, or lead time. See summary.json for exact slots, coverage and separate source clocks.']
    return '\n'.join(a)+'\n'
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--state',required=True,type=Path);p.add_argument('--out',required=True,type=Path);p.add_argument('--as-of');a=p.parse_args();cut=dt(a.as_of) if a.as_of else datetime.now(UTC);s=compute(a.state,cut);a.out.mkdir(parents=True,exist_ok=True)
    for filename,content in [('summary.json',json.dumps(s,indent=2,allow_nan=False)+'\n'),('summary.md',markdown(s))]:
        out=a.out/filename;tmp=out.with_suffix('.tmp');tmp.write_text(content);tmp.replace(out)
    print(s['slot_status_counts'])
if __name__=='__main__':main()
