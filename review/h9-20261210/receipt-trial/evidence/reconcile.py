"""Post-shift ONLY. Verify original FF.W / FLASH FLOOD bulletins, and fetch discharge from pre-hour to post-hour. Never write a prospective record."""
import argparse, re, sqlite3
from functools import partial
from urllib.parse import quote
from zoneinfo import ZoneInfo
from observe import DOMAINS,T,UA,Path,ThreadPoolExecutor,Request,urlopen,urlencode,atomic,bbox_hit,canonical,digest,historic_issue,intersects,iso,json,math,now,parse,ts,dt,ogr
API='https://mesonet.agron.iastate.edu/api/1/'
def raw(url):
    start=ts(now())
    try:
        with urlopen(Request(url,headers={'User-Agent':UA,'Cache-Control':'no-cache'}),timeout=30) as rep:
            b=rep.read(12_000_001);received=ts(now())
            if len(b)>12_000_000:raise ValueError('size cap')
            return b,dict(status='ok',url=url,started_utc=start,received_utc=received,bytes=len(b),sha256=digest(b))
    except Exception as exc:return None,dict(status='error',url=url,started_utc=start,failed_utc=ts(now()),error=f'{type(exc).__name__}: {exc}')
def utc(g):return g.strftime('%Y-%m-%dT%H:%MZ')
def norm(s):return ' '.join(str(s).upper().split())
def key(p):
    return (p['wfo'],p['observed_utc'],round(float(p['lon']),2),round(float(p['lat']),2),norm(p['city']))
def pkey(p):return '|'.join(map(str,[p['wfo'],p['observed_utc'],p['lon'],p['lat'],p['event_type'],p['city']]))
def orig_entries(txt,wfo):
    zone=ZoneInfo('America/Chicago' if wfo=='LSX' else 'America/New_York')
    tzhead=re.search(r'^\d{1,4}\s+[AP]M\s+(EDT|EST|CDT|CST)\b',txt,re.M|re.I)
    if not tzhead:raise ValueError('missing bulletin local timezone')
    for hh,ap,city,y,x,date in re.findall(r'^(\d{3,4})\s+([AP]M)\s+FLASH FLOOD\s+(.+?)\s+(\d+\.\d+)N\s+(\d+\.\d+)W\s*\n\s*(\d+/\d+/\d+)',txt,re.M|re.I):
        local=dt.datetime.strptime(date+' '+hh.zfill(4)+' '+ap.upper(),'%m/%d/%Y %I%M %p')
        # The two copies of the fall-back hour use the bulletin's stated timezone when available.
        opts={x.utcoffset():x for x in (local.replace(tzinfo=zone,fold=0),local.replace(tzinfo=zone,fold=1))}
        cand=list(opts.values());chosen=cand[0] if len(cand)==1 else next((x for x in cand if x.tzname()==tzhead[1].upper()),None)
        if chosen is None:raise ValueError('ambiguous LSR local time')
        yield dict(wfo=wfo,observed_utc=ts(chosen),lon=-float(x),lat=float(y),city=city.strip(),event_type='FLASH FLOOD')
def valid_issue(pid,txt):
    when=parse(historic_issue(pid))
    match=re.search(r'^[A-Z0-9]{4,6}\s+K[A-Z]{3}\s+(\d{6})(?:\s|$)',txt,re.M)
    if not match or when.strftime('%d%H%M')!=match[1]:raise ValueError('bulletin time does not match indexed WMO product '+pid)
    return ts(when)
def fc(rawbytes):
    j=json.loads(rawbytes)
    if j.get('type')!='FeatureCollection' or not isinstance(j.get('features'),list):raise ValueError('malformed feature collection')
    if any(x.get('rel')=='next' for x in j.get('links',[])) or j.get('pagination',{}).get('next'):raise ValueError('response is paginated, coverage unknown')
    if j.get('numberReturned',len(j['features']))!=len(j['features']):raise ValueError('partial response')
    return j['features']
def row(kind,dom,key,when,p):return dict(kind=kind,domain=dom,key=key,version=digest(canonical(p).encode()),retrospective_retrieved_utc=when,payload=p)
def collect(state,start,end,out,asof):
    a,b=ts(start),ts(end);g0=start-T(hours=1);g1=end+T(hours=1)
    req=[];sources=[];records=[];bulletins={};idx={};active={};texts={};errors={}
    def err(k,d,e):errors.setdefault((k,d),[]).append(str(e))
    def add(k,d,u,**v):req.append(dict(kind=k,domain=d,url=u,**v))
    dates=[]; day=start.date()
    while day<=min(asof,end+T(hours=48)).date():dates.append(day);day+=T(days=1)
    for dom,c in DOMAINS.items():
        for w in c['wfos']:
            add('lsr',dom,'https://mesonet.agron.iastate.edu/geojson/lsr.php?'+urlencode(dict(sts=start.strftime('%Y%m%d%H%M'),ets=end.strftime('%Y%m%d%H%M'),wfos=w)),wfo=w)
            # The previous 24h also finds warnings issued before the lead-time check at T-15.
            add('ffw',dom,API+'vtec/sbw_interval.geojson?'+urlencode(dict(begints=utc(start-T(hours=24)),endts=utc(end),ph='FF',wfo=w,only_new='false',include_can='true')),wfo=w)
            for d in dates:add('lsr_list',dom,API+'nws/afos/list.json?'+urlencode(dict(cccc='K'+w,pil='LSR'+w,date=d.isoformat())),wfo=w)
        t=g0
        while t<g1:
            z=min(t+T(hours=1),g1)
            add('gauge',dom,'https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/items?'+urlencode(dict(f='json',bbox=','.join(map(str,c['bbox_wsen'])),parameter_code='00060',datetime=ts(t)+'/'+ts(z),limit=10000)),first=ts(t),last=ts(z));t=z
    def result(q,hit):
        dat,m=hit;m={**q,**m};sources.append(m);kd=q['kind'];dom=q['domain'];w=q.get('wfo');group='lsr' if kd=='lsr_list' else kd;bounds=DOMAINS[dom]['bbox_wsen']
        try:
            if dat is None:raise ValueError(m['error'])
            if kd=='lsr_list':
                vv=json.loads(dat)['data']
                if not isinstance(vv,list):raise ValueError('bad bulletin listing')
                for p in vv:
                    k=p['product_id']
                    if historic_issue(k)<=ts(asof):bulletins[k]=('lsr',dom,w)
                return
            for ft in fc(dat):
                p=ft['properties']
                if kd=='gauge':
                    site=p['monitoring_location_id'].removeprefix('USGS-')
                    if DOMAINS[dom]['sites'].get(site,{}).get('q_series_id')!=p['time_series_id']:continue
                    if p['parameter_code']!='00060' or p['unit_of_measure']!='ft^3/s':raise ValueError('wrong discharge units/series')
                    when=iso(p['time'])
                    if not q['first']<=when<=q['last']:raise ValueError('time outside query')
                    value=float(p['value']) if p['value'] is not None else None
                    if value is not None and not math.isfinite(value):raise ValueError('nonfinite gauge')
                    pp=dict(site=site,series_id=p['time_series_id'],valid_utc=when,value=value,unit='ft^3/s',approval=p['approval_status'],qualifier=p['qualifier'],last_modified_utc=iso(p['last_modified']) if p.get('last_modified') else None)
                    records.append(row(kd,dom,site+'/'+when,m['received_utc'],pp));continue
                if kd=='lsr':
                    if p['typetext']!='FLASH FLOOD' or not bbox_hit(bounds,p['lon'],p['lat']) or not a<=iso(p['valid'])<b:continue
                    k=p['product_id'];pp=dict(wfo=w,city=p['city'],observed_utc=iso(p['valid']),lat=p['lat'],lon=p['lon'],event_type=p['typetext'],remark=p.get('remark'),source=p.get('source'),product_id=k)
                    idx.setdefault((dom,key(pp)),[]).append((pp,m['received_utc']));bulletins[k]=('lsr',dom,w)
                else:
                    if p['ph_sig']!='FF.W' or p['wfo']!=w or not intersects(bounds,ft['geometry']):continue
                    begin,stop=iso(p['utc_polygon_begin']),iso(p['utc_polygon_end'])
                    if not (begin<b and stop>ts(start-T(minutes=15)) and stop>begin):continue
                    k=p['product_id'];eventid=str(p['eventid']); ident='|'.join([w,'FF.W',eventid,k]);active[(dom,k)]=(dict(id=ident,wfo=w,event=p['eventid'],action=p['status'],product_id=k,begin_utc=begin,end_utc=stop,geometry=ft['geometry'],bulletin=API+'nwstext/'+k),m['received_utc'])
                    bulletins[k]=('ffw',dom,w)
        except Exception as e:m.update(status='error',error=str(e));err(group,dom,str(e))
    with ThreadPoolExecutor(5) as pool:
        for q,res in zip(req,pool.map(raw,[p['url'] for p in req])):result(q,res)
    if len(bulletins)>1500:raise ValueError('too many original products: split the shift')
    occurrence={}
    with ThreadPoolExecutor(5) as pool:
        keys=sorted(bulletins)
        for k,(dat,m) in zip(keys,pool.map(raw,[API+'nwstext/'+k for k in keys])):
            kind,dom,w=bulletins[k];m.update(kind=kind+'_bulletin',domain=dom,wfo=w,product_id=k);sources.append(m)
            try:
                if dat is None:raise ValueError(m['error'])
                s=dat.decode('utf-8');issue=valid_issue(k,s);texts[k]=s
                if kind=='ffw':
                    pp,rx=active[(dom,k)]
                    if not re.search(r'K'+w+r'\.FF\.W\.'+f"{pp['event']:04}",s):raise ValueError('VTEC event mismatch')
                    pp['issued_utc']=issue;records.append(row('ffw',dom,pp['id'],max(rx,m['received_utc']),pp))
                else:
                    for pp in orig_entries(s,w):
                        if a<=pp['observed_utc']<b and bbox_hit(DOMAINS[dom]['bbox_wsen'],pp['lon'],pp['lat']):occurrence.setdefault((dom,key(pp)),[]).append((issue,k,pp,m['received_utc']))
            except Exception as e:m.update(status='error',error=str(e));err(kind,dom,str(e))
    for dom,keyval in set(idx)|set(occurrence):
        indexed=idx.get((dom,keyval),[]);originals=sorted(occurrence.get((dom,keyval),[]),key=lambda x:(x[0],x[1]))
        if not originals:
            err('lsr',dom,'unverified indexed row: '+str(keyval));continue
        first,pid,base,rx=originals[0]
        if not indexed:err('lsr',dom,'original bulletin lacks geocoded index row: '+str(keyval))
        indexed=sorted(indexed,key=lambda ent:ent[0]['product_id']);latest,when=indexed[-1] if indexed else (base,rx)
        pp={**latest,'issued_utc':first,'product_id':pid,'indexed_product_id':latest.get('product_id'),'bulletin':API+'nwstext/'+pid,'original_versions':[{'product_id':k,'issued_utc':t} for t,k,*_ in originals]}
        pp['id']=pkey(pp);records.append(row('lsr',dom,pp['id'],max(when,rx),pp))
    if texts:
        for k,text in texts.items():atomic(out/'bulletins'/(k+'.txt'),text)
    # Repeated USGS query boundary samples are identical by version or explicitly coexist as revisions.
    uniq={}
    for r in records:
        id4=tuple(r[k] for k in ('kind','domain','key','version'));uniq.setdefault(id4,r)
    records=sorted(uniq.values(),key=lambda r:(r['domain'],r['kind'],r['key'],r['retrospective_retrieved_utc']))
    dbpath=state/'evidence/evidence.sqlite3'
    if dbpath.exists():
        db=sqlite3.connect('file:'+quote(str(dbpath.resolve()),safe='/')+'?mode=ro',uri=True)
        for r in records:
            # Exact key AND content match only. For reports the retrospective payload verifies original texts
            # and has different fields; avoid confusing occurrence or the indexed bulletin with local receipt.
            hit=db.execute('SELECT first_seen_utc FROM versions WHERE kind=? AND domain=? AND key=? AND version=?',tuple(r[k] for k in ('kind','domain','key','version'))).fetchone()
            if hit:r['matched_prospective_first_seen_utc']=hit[0]
        db.close()
    cov={}
    for dom,city in DOMAINS.items():
        rr=[r for r in records if r['domain']==dom];gg=[r['payload'] for r in rr if r['kind']=='gauge' and r['payload']['value'] is not None];sites=set(p['site'] for p in gg);density={}
        for site in city['sites']:
            samples=sorted({p['valid_utc'] for p in gg if p['site']==site});times=[g0]+[parse(t) for t in samples]+[g1]
            density[site]=dict(samples=len(samples),first_utc=samples[0] if samples else None,last_utc=samples[-1] if samples else None,max_gap_minutes=max((y-x).total_seconds()/60 for x,y in zip(times,times[1:])),approved_samples=len({p['valid_utc'] for p in gg if p['site']==site and str(p['approval']).lower()=='approved'}))
        cov[dom]=dict(lsr_complete=not errors.get(('lsr',dom)),ffw_complete=not errors.get(('ffw',dom)),gauge_query_complete=not errors.get(('gauge',dom)),gauge_site_count=len(sites),expected_gauge_sites=len(city['sites']),missing_gauge_sites=sorted(set(city['sites'])-sites),sample_coverage=density,report_count=sum(r['kind']=='lsr' for r in rr),warning_versions=sum(r['kind']=='ffw' for r in rr))
    complete=all(x['lsr_complete'] and x['ffw_complete'] and x['gauge_query_complete'] and not x['missing_gauge_sites'] for x in cov.values())
    result=dict(status='ok' if complete else 'partial',start_utc=a,end_utc=b,retrieved_utc=ts(now()),gauge_window_utc=[ts(g0),ts(g1)],bulletin_day_scan=[str(d) for d in dates],purpose='Retrospective verification, not a prospective observation; retain unknowns and later reports',errors={k+':'+d:v for (k,d),v in errors.items()},sources=sources,coverage=cov,records=records)
    atomic(out/'reconciled.json',canonical(result)+'\n')
    return result
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--state',required=True,type=Path);ap.add_argument('--start',required=True);ap.add_argument('--end',required=True);ap.add_argument('--out',required=True,type=Path);args=ap.parse_args();s=parse(args.start);e=parse(args.end);at=now()
    if not (T(0)<e-s<=T(hours=12)) or e+T(hours=1)>at:ap.error('need a completed ≤12h shift, including full following hour')
    if s.second or e.second or s.microsecond or e.microsecond:ap.error('minute-aligned UTC endpoints required')
    if (args.out/'reconciled.json').exists():ap.error('use a new output directory to preserve earlier retrievals')
    blocked=[(args.state/k).resolve() for k in ['evidence','radar','ffg','decision','decisions','runner']]
    if any(x==args.out.resolve() or x in args.out.resolve().parents for x in blocked):ap.error('keep reconciled outputs outside the prospective journals')
    j=collect(args.state,s,e,args.out,at);print(canonical(dict(status=j['status'],coverage={d:{k:v for k,v in c.items() if k!='sample_coverage'} for d,c in j['coverage'].items()},errors=j['errors'],out=str(args.out/'reconciled.json'))));return int(j['status']!='ok')
def check_june_fixture(path):
    """Run after fetching the separate June 13 2025 illustration. No prospective writes."""
    d=json.loads(Path(path).read_text());rr=d['records']
    assert d['start_utc'].startswith('2025-06-13T00:00:00') and d['end_utc'].startswith('2025-06-13T06:00:00')
    assert not any('first_seen_utc' in r or 'received_utc' in r or 'matched_prospective_first_seen_utc' in r for r in rr)
    ls=[r['payload'] for r in rr if r['domain']=='charlotte' and r['kind']=='lsr'];ff=[r['payload'] for r in rr if r['domain']=='charlotte' and r['kind']=='ffw']
    def warned(p,t):
        pt=ogr.CreateGeometryFromWkt(f"POINT ({p['lon']} {p['lat']})")
        return any(w['begin_utc']<=t<w['end_utc'] and ogr.CreateGeometryFromJson(canonical(w['geometry'])).Intersects(pt) for w in ff)
    assert d['status']=='ok' and len(ls)==7 and len(ff)==3 and sum(warned(p,p['observed_utc']) for p in ls)==6 and sum(warned(p,ts(parse(p['observed_utc'])-T(minutes=15))) for p in ls)==2
    assert sum(p['issued_utc'].startswith('2025-06-13T01:55:') for p in ls)==6 and sum(p['issued_utc'].startswith('2025-06-13T23:10:') for p in ls)==1
    assert all(d['coverage'][m]['gauge_site_count']==10 for m in DOMAINS)
    print('PASS: seven reports; six warned at occurrence and two at T-15; three original warning versions; twenty sites; no invented receipt.')
if __name__=='__main__':raise SystemExit(main())
