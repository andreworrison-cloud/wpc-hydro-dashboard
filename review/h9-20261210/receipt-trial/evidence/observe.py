"""Log actual first receipts of USGS discharge, NWS alerts, and IEM's index of NWS reports/warning versions."""
import argparse, datetime as dt, hashlib, json, math, os, re, sqlite3, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request,urlopen
from osgeo import ogr
HERE=Path(__file__).resolve().parent
DOMAINS=json.loads((HERE/'domains.json').read_text())
UA='WPC-H9-Silent-Research/1 (https://github.com/andreworrison-cloud/wpc-hydro-dashboard)'
T=dt.timedelta
def now():return dt.datetime.now(dt.timezone.utc)
def ts(t):return t.astimezone(dt.timezone.utc).isoformat(timespec='microseconds').replace('+00:00','Z')
def parse(t):
    x=dt.datetime.fromisoformat(t.replace('Z','+00:00'))
    if x.tzinfo is None:raise ValueError('timezone absent: '+t)
    return x
def iso(t):return ts(parse(t))
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(v):return hashlib.sha256(v).hexdigest()
def bbox_hit(b,x,y):return b[0]<=x<b[2] and b[1]<=y<b[3]
def intersects(box,geom):
    if geom is None:return False
    w,s,e,n=box
    g=ogr.CreateGeometryFromJson(json.dumps(geom));r=ogr.CreateGeometryFromWkt(f'POLYGON (({w} {s},{e} {s},{e} {n},{w} {n},{w} {s}))')
    if g is None:raise ValueError('unreadable geometry')
    return bool(r.Intersects(g))
def historic_issue(pid):
    if not re.fullmatch(r'\d{12}-[A-Z0-9]+-[A-Z0-9]+-[A-Z0-9]+(?:-[A-Z0-9]+)?',pid):raise ValueError('unknown archive product ID')
    return ts(dt.datetime.strptime(pid[:12],'%Y%m%d%H%M').replace(tzinfo=dt.timezone.utc))
def read(url):
    with urlopen(Request(url,headers={'User-Agent':UA,'Cache-Control':'no-cache','Accept':'application/geo+json, application/json'}),timeout=22) as f:
        b=f.read(8_000_001);received=ts(now())
        if len(b)>8_000_000:raise ValueError('response too large')
        j=json.loads(b)
        if j.get('type')!='FeatureCollection' or not isinstance(j.get('features'),list):raise ValueError('invalid collection')
        if any(x.get('rel')=='next' for x in j.get('links',[])) or j.get('pagination',{}).get('next'):raise ValueError('additional pages: coverage unknown')
        if j.get('numberReturned',len(j['features']))!=len(j['features']):raise ValueError('feature count does not reconcile')
        return j,dict(url=url,bytes=len(b),received_utc=received,sha256=digest(b),http_date=f.headers.get('Date'),source_updated=j.get('updated') or j.get('timeStamp'),server_items=len(j['features']))
def task(kind,dom,url,wfo=''):
    return dict(kind=kind,domain=dom,url=url,wfo=wfo)
def queries(t):
    end=t.replace(second=0,microsecond=0);g0=end-T(hours=2);w0=end-T(hours=24);l0=end-T(hours=48)
    out=[task('cap','both','https://api.weather.gov/alerts/active?event=Flash%20Flood%20Warning')]
    for dom,c in DOMAINS.items():
        out.append(task('gauge',dom,'https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/items?'+urlencode(dict(f='json',bbox=','.join(map(str,c['bbox_wsen'])),parameter_code='00060',datetime=ts(g0)+'/'+ts(end),limit=10000))))
        for wfo in c['wfos']:
            out.append(task('lsr',dom,'https://mesonet.agron.iastate.edu/geojson/lsr.php?'+urlencode(dict(sts=l0.strftime('%Y%m%d%H%M'),ets=end.strftime('%Y%m%d%H%M'),wfos=wfo)),wfo))
            out.append(task('ffw',dom,'https://mesonet.agron.iastate.edu/api/1/vtec/sbw_interval.geojson?'+urlencode(dict(begints=w0.strftime('%Y-%m-%dT%H:%MZ'),endts=end.strftime('%Y-%m-%dT%H:%MZ'),ph='FF',wfo=wfo,only_new='false',include_can='true')),wfo))
    return out
def convert(query, j, received, anchor):
    out=[]
    kind=query['kind']; dom=query['domain']
    def add(loc,key,p):out.append(dict(kind=kind,domain=loc,key=key,version=digest(canonical(p).encode()),received_utc=received,payload=p))
    b=DOMAINS[dom]['bbox_wsen'] if dom in DOMAINS else None
    for f in j['features']:
        p=f['properties']; geom=f['geometry']
        if kind=='cap':
            if p['event']!='Flash Flood Warning' or p.get('status')!='Actual' or p.get('messageType') not in ('Alert','Update'):continue
            if geom is None:raise ValueError('FFW has no polygon: CAP geographic coverage unknown')
            for city,c in DOMAINS.items():
                if intersects(c['bbox_wsen'],geom):
                    pay=dict(id=p['id'],issued_utc=iso(p['sent']),begin_utc=iso(p['effective']),end_utc=iso(p.get('ends') or p['expires']),geometry=geom,headline=p['headline'],message_type=p['messageType'],sender=p.get('senderName'),vtec=p.get('parameters',{}).get('VTEC'))
                    if parse(pay['issued_utc'])>parse(received):raise ValueError('future CAP issue')
                    add(city,pay['id'],pay)
        elif kind=='gauge':
            sid=p['monitoring_location_id'].removeprefix('USGS-'); key=DOMAINS[dom]['sites'].get(sid,{})
            if p['time_series_id']!=key.get('q_series_id'):continue
            assert p['parameter_code']=='00060' and p['unit_of_measure']=='ft^3/s'
            valid=iso(p['time'])
            if not anchor.replace(second=0,microsecond=0)-T(hours=2)<=parse(valid)<=anchor:raise ValueError('gauge outside query window')
            if p['value'] is None:continue
            value=float(p['value'])
            if not math.isfinite(value):raise ValueError('nonfinite gauge value')
            pay=dict(site=sid,series_id=p['time_series_id'],valid_utc=valid,value=value,unit='ft^3/s',approval=p['approval_status'],qualifier=p['qualifier'],last_modified_utc=iso(p['last_modified']) if p.get('last_modified') else None)
            add(dom,sid+'/'+valid,pay)
        elif kind=='lsr':
            if p['typetext'] not in {'FLASH FLOOD','FLOOD','DEBRIS FLOW','LANDSLIDE','HEAVY RAIN'}:continue
            if not bbox_hit(b,p['lon'],p['lat']):continue
            k=p['product_id'];issue=historic_issue(k);valid=iso(p['valid'])
            if parse(issue)>parse(received) or parse(valid)>anchor:raise ValueError('future LSR')
            if parse(valid)<anchor.replace(second=0,microsecond=0)-T(hours=48):continue
            ident='|'.join(map(str,[query['wfo'],valid,p['lon'],p['lat'],p['typetext'],p['city']]))
            add(dom,ident,dict(id=ident,observed_utc=valid,issued_utc=issue,lon=p['lon'],lat=p['lat'],event_type=p['typetext'],remark=p.get('remark'),source=p.get('source'),product_id=k,city=p['city'],wfo=query['wfo'],bulletin='https://mesonet.agron.iastate.edu/api/1/nwstext/'+k))
        elif kind=='ffw':
            if p['ph_sig']!='FF.W' or p['wfo']!=query['wfo'] or not intersects(b,geom):continue
            k=p['product_id'];issue=historic_issue(k)
            if parse(issue)>parse(received):raise ValueError('future FFW issue')
            begin,end=iso(p['utc_polygon_begin']),iso(p['utc_polygon_end'])
            if parse(begin)>anchor or parse(end)<=anchor.replace(second=0,microsecond=0)-T(hours=24):continue
            ident='|'.join([p['wfo'],'FF.W',str(p['eventid']),k])
            add(dom,ident,dict(id=ident,product_id=k,issued_utc=issue,begin_utc=begin,end_utc=end,geometry=geom,action=p['status'],wfo=p['wfo'],event=p['eventid'],bulletin='https://mesonet.agron.iastate.edu/api/1/nwstext/'+k))
    return out
def collect(q,anchor):
    started=ts(now()); m={}
    try:
        j,m=read(q['url']);rows=convert(q,j,m['received_utc'],anchor)
        groups={r['key'] for r in rows};status='ok'
        if q['kind']=='gauge':
            sites={r['payload']['site'] for r in rows};m['missing_sites']=sorted(set(DOMAINS[q['domain']]['sites'])-sites);status='partial' if m['missing_sites'] else 'ok'
            if len(groups)!=len(rows):raise ValueError('duplicate gauge logical key in a poll')
        return ({**q,**m,'started_utc':started,'status':status,'n':len(rows)},rows)
    except Exception as e:
        return ({**q,**m,'started_utc':started,'failed_utc':ts(now()),'status':'error','error':f'{type(e).__name__}: {e}','n':None},[])
def atomic(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',dir=path.parent,delete=False) as f:f.write(data);temp=Path(f.name)
    temp.replace(path)
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--state',required=True,type=Path);a.add_argument('--export',type=Path);args=a.parse_args()
    state=args.state/"evidence";state.mkdir(parents=True,exist_ok=True); db=sqlite3.connect(state/'evidence.sqlite3',timeout=45)
    db.execute('CREATE TABLE IF NOT EXISTS versions (kind TEXT,domain TEXT,key TEXT,version TEXT,first_seen_utc TEXT,payload_json TEXT, PRIMARY KEY(kind,domain,key,version))')
    anchor=now();begin=ts(anchor);s=dict(started_utc=begin,domains_sha256=digest((HERE/'domains.json').read_bytes()),sources=[],records=[])
    with ThreadPoolExecutor(4) as pool: results=list(pool.map(lambda q:collect(q,anchor),queries(anchor)))
    with db:
        for meta,rows in results:
            new=0
            for r in rows:
                keys=tuple(r[k] for k in ('kind','domain','key','version'))
                cur=db.execute('INSERT OR IGNORE INTO versions VALUES (?,?,?,?,?,?)',keys+(r['received_utc'],canonical(r['payload'])));new+=cur.rowcount
                r['first_seen_utc']=db.execute('SELECT first_seen_utc FROM versions WHERE kind=? AND domain=? AND key=? AND version=?',keys).fetchone()[0];s['records'].append(r)
            meta['new_versions']=new;s['sources'].append(meta)
    db.close();s['ended_utc']=ts(now());s['status']='ok' if all(m['status']=='ok' for m in s['sources']) else 'partial'
    filename=begin.replace(':','').replace('-','')+'.json';target=state/'snapshots'/begin[:10]/filename;txt=canonical(s)+'\n';atomic(target,txt)
    if args.export:atomic(args.export,txt)
    print(canonical(dict(started_utc=begin,ended_utc=s['ended_utc'],status=s['status'],source_calls=len(s['sources']),records=len(s['records']),inserted=sum(m['new_versions'] for m in s['sources']),snapshot=str(target))))
    return int(s['status']!='ok')
if __name__=='__main__':sys.exit(main())
