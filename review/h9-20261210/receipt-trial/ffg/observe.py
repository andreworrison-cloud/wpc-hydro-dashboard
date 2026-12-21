#!/usr/bin/env python3
"""Observe one real WPC FFG HTTP distribution poll. No forecast, alert or publication."""
from __future__ import annotations
import argparse, datetime as dt, hashlib, io, json, os, re, sqlite3, tempfile
from pathlib import Path
from email.utils import parsedate_to_datetime
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import numpy as np
from osgeo import gdal, osr

gdal.UseExceptions()
HERE=Path(__file__).resolve().parent
SOURCE='https://ftp-wpc.ncep.noaa.gov/workoff/ffg/'
DOMAINS={'charlotte':(-81.15,34.90,-80.50,35.55),'st_louis':(-90.59,38.40,-90.07,38.90)}
DUR=(1,3,6)
FULL_CHECK_MINUTES=15
def now(): return dt.datetime.now(dt.timezone.utc)
def stamp(t): return t.astimezone(dt.timezone.utc).isoformat(timespec='microseconds').replace('+00:00','Z')
def parse(s): return dt.datetime.fromisoformat(s.replace('Z','+00:00'))
def sha(b): return hashlib.sha256(b).hexdigest()
def dump(x): return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def req(cond, why):
    if not cond: raise ValueError(why)
def atomic(path,b):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,f=tempfile.mkstemp(dir=path.parent,prefix='.pending-')
    try:
        with os.fdopen(fd,'wb') as h:
            h.write(b);h.flush();os.fsync(h.fileno())
        os.replace(f,path)
    finally:
        Path(f).unlink(missing_ok=True)
def get(url,cap,conditional=None):
    requested=stamp(now());headers={'User-Agent':'WPC-H9-silent-receipt-trial/2','Cache-Control':'no-cache',**(conditional or {})}
    try: response=urlopen(Request(url,headers=headers),timeout=18)
    except HTTPError as exc:
        if exc.code!=304 or not conditional: raise
        response=exc
    with response as r:
        req(r.geturl()==url and (r.status==200 or bool(conditional) and r.status==304),'unexpected status or distribution origin')
        b=r.read(cap+1);ended=stamp(now())
        req(len(b)<=cap,'oversized response')
        if r.status==200:
            req(b,'empty response')
            if r.headers.get('Content-Length'): req(int(r.headers['Content-Length'])==len(b),'incomplete response')
        else: req(not b,'304 contained a body')
        return b,dict(url=url,requested_utc=requested,received_utc=ended,bytes=len(b),sha256=sha(b) if r.status==200 else None,http_status=r.status,body_received=r.status==200,conditional=conditional or {},source_last_modified=r.headers.get('Last-Modified'),source_etag=r.headers.get('ETag'),server_date=r.headers.get('Date'))
def strong_etag(t):
    return bool(t and re.fullmatch(r'"[!#-~]+"',t))
def intact(state,payload):
    try:
        return set(payload['crops'])==set(DOMAINS) and all(sha((state/c['path']).read_bytes())==c['sha256'] for c in payload['crops'].values())
    except (KeyError,OSError): return False
def last_full(db,state,name):
    # Ignore rows on other logical names; reject a failed attempt rather than
    # reusing a possibly superseded version after its validation failed.
    for row, in db.execute('SELECT receipt FROM polls ORDER BY started DESC'):
        q=json.loads(row)
        if q.get('candidate')!=name: continue
        if q.get('status') not in ('ok','unavailable'): return None
        if q.get('http',{}).get('http_status',200)!=200: continue
        if not intact(state,q): return None
        return q
    return None
def pick(listing,cut):
    names=sorted(set(re.findall(r'href="(5kmffg_(\d{10})\.g2)"',listing.decode('utf8'))))
    names=[(name,dt.datetime.strptime(s,'%Y%m%d%H').replace(tzinfo=dt.timezone.utc)) for name,s in names]
    eligible=[(n,t) for n,t in names if t<=cut]
    req(bool(eligible),'no current or prior named hourly snapshot in WPC listing')
    return max(eligible),{'listed_snapshots':len(names),'eligible_snapshot_count':len(eligible),'future_names_skipped':len(names)-len(eligible)}
def complete(b):
    off=0;messages=0
    while off<len(b):
        req(len(b)-off>=20 and b[off:off+4]==b'GRIB' and b[off+7]==2,'not a complete GRIB2 message')
        n=int.from_bytes(b[off+8:off+16],'big')
        req(n>=20 and off+n<=len(b) and b[off+n-4:off+n]==b'7777','truncated or broken GRIB')
        off+=n;messages+=1
    req(messages>0,'empty GRIB')
    return messages
def window(g, target, box):
    src=osr.SpatialReference();src.ImportFromEPSG(4326)
    for s in (src,target): s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    w,so,e,n=box; transform=osr.CoordinateTransformation(src,target); points=transform.TransformPoints([(x,y) for x in np.linspace(w,e,32) for y in (so,n)]+[(x,y) for x in (w,e) for y in np.linspace(so,n,32)])
    gt=g.GetGeoTransform(); inverse=gdal.InvGeoTransform(gt); px=np.array([gdal.ApplyGeoTransform(inverse,x,y) for x,y,_ in points]);lo=np.floor(px.min(0)).astype(int);hi=np.ceil(px.max(0)).astype(int)
    req(0<=lo[0]<hi[0]<=g.RasterXSize and 0<=lo[1]<hi[1]<=g.RasterYSize,'metro out of native domain')
    x,y=gdal.ApplyGeoTransform(gt,*lo.tolist());return {'wsen':list(box),'native_pixel_window':[int(v) for v in (*lo,*(hi-lo))],'geotransform':[x,gt[1],gt[2],y,gt[4],gt[5]]}
def decode(b,snap):
    m=complete(b);baseline=json.loads((HERE/'coverage-baseline.json').read_text())
    with tempfile.NamedTemporaryFile(suffix='.grib2') as tmp:
        tmp.write(b);tmp.flush();g=gdal.Open(tmp.name)
        req(g.GetDriver().ShortName=='GRIB' and [g.RasterYSize,g.RasterXSize]==baseline['shape'],'unrecognized FFG GRIB grid')
        s=g.GetSpatialRef();expect=osr.SpatialReference();expect.ImportFromWkt(baseline['crs_wkt']);req(s and s.IsSame(expect),'unexpected FFG coordinate system')
        a=baseline['affine'];gt=[a[2],a[0],a[1],a[5],a[3],a[4]];req(np.allclose(g.GetGeoTransform(),gt,rtol=0,atol=.001),'unexpected native grid transform')
        windows={k:window(g,s,v) for k,v in DOMAINS.items()}; arrays={k:{} for k in windows};bandmeta={};refset=set()
        for k in range(1,g.RasterCount+1):
            rb=g.GetRasterBand(k);t=rb.GetMetadata()
            req(t.get('GRIB_DISCIPLINE')=='1(Hydrological)' and t.get('GRIB_ELEMENT')=='FFLDG' and t.get('GRIB_UNIT')=='[kg/(m^2)]' and t.get('GRIB_SHORT_NAME')=='0-SFC' and t.get('GRIB_PDS_PDTN')=='8' and 'CENTER=7(US-NCEP)' in t['GRIB_IDS'] and re.search(r'\bSUBCENTER=(?:5\(|255\b)',t['GRIB_IDS']),'unrecognized FFG quantity, origin, level or template')
            p=list(map(int,t['GRIB_PDS_TEMPLATE_ASSEMBLED_VALUES'].split()))
            req(len(p)==29 and p[21]==p[25]==1,'unknown FFG time range')
            h=p[26];ref=int(t['GRIB_REF_TIME']);end=int(t['GRIB_VALID_TIME'])
            req(int(t['GRIB_FORECAST_SECONDS'])==0 and end-ref==h*3600,'FFG duration and GRIB times disagree')
            if h not in DUR: continue
            req(str(h) not in bandmeta,'duplicate FFG duration')
            z=rb.ReadAsArray();nod=rb.GetNoDataValue();valid=np.ones(z.shape,bool) if nod is None else z!=nod;v=z[valid];req(v.size and np.isfinite(v).all() and (v>0).all() and (v<=1000).all(),'invalid numeric FFG')
            base=baseline['durations'][str(h)];step=baseline['tile_size'];req(abs(int(valid.sum())-base['valid_cells'])<=base['valid_cells']*.005,'FFG national coverage changed')
            for iy,y in enumerate(range(0,g.RasterYSize,step)):
                for ix,x in enumerate(range(0,g.RasterXSize,step)):
                    want=base['tiles'][iy][ix];req(abs(int(valid[y:y+step,x:x+step].sum())-want)<=max(5,want*.02),'FFG regional coverage changed')
            bandmeta[str(h)]={'source_band':k,'period_end_utc':stamp(dt.datetime.fromtimestamp(end,dt.timezone.utc)),'conus_valid_cells':int(v.size)};refset.add(ref)
            for label,win in windows.items():
                x,y,nx,ny=win['native_pixel_window'];grid=np.where(valid[y:y+ny,x:x+nx],z[y:y+ny,x:x+nx],np.nan);arrays[label][h]=grid.astype('float32')
                good=grid[np.isfinite(grid)];win.setdefault('by_duration',{})[str(h)]={'valid':int(good.size),'total':grid.size,'min_mm':float(good.min()) if good.size else None,'max_mm':float(good.max()) if good.size else None}
        req(set(map(int,bandmeta))==set(DUR) and len(refset)==1,'incomplete duration set or mixed reference cycles')
        ref=dt.datetime.fromtimestamp(refset.pop(),dt.timezone.utc);req(ref<=snap,'reference later than snapshot')
        matrices={k:np.stack([arrays[k][h] for h in DUR]) for k in windows};crops={}
        for label,grid in matrices.items():
            f=io.BytesIO();np.savez_compressed(f,mm=grid,grid_json=dump({'duration_hours':list(DUR),'units':'mm','wkt':s.ExportToWkt(),**windows[label]}));crops[label]=f.getvalue()
        g=None
        return dict(reference_utc=stamp(ref),snapshot_utc=stamp(snap),bands=bandmeta,domains=windows,grib_message_count=m),crops
def fresh(a,when):
    ref=parse(a['reference_utc']);snap=parse(a['snapshot_utc']);expiry=min(ref+dt.timedelta(hours=9),snap+dt.timedelta(hours=3))
    return {'expires_utc':stamp(expiry),'snapshot_age_min':round((when-snap).total_seconds()/60,3),'reference_age_min':round((when-ref).total_seconds()/60,3),'within_freshness':bool(snap<=when<expiry)}
def observe(state,fetch=get,clock=now,keep_raw=False):
    state=Path(state)/'ffg';state.mkdir(parents=True,exist_ok=True);db=sqlite3.connect(state/'ffg.sqlite3',timeout=25)
    db.executescript("""CREATE TABLE IF NOT EXISTS versions (name TEXT,sha TEXT,received TEXT,ready TEXT,payload TEXT,PRIMARY KEY(name,sha)); CREATE TABLE IF NOT EXISTS polls (started TEXT PRIMARY KEY,receipt TEXT);""")
    out=dict(source='ffg',started_utc=stamp(clock()),status='error',usable=False)
    try:
        listing,l=fetch(SOURCE,2_000_000);out['listing']=l
        (name,snap),selection=pick(listing,parse(l['received_utc']));out.update(selection,candidate=name,snapshot_utc=stamp(snap))
        prior=last_full(db,state,name);cond={};last_http=prior['http'] if prior else {}
        if prior and not keep_raw and dt.timedelta(0)<=parse(l['received_utc'])-parse(last_http['received_utc'])<dt.timedelta(minutes=FULL_CHECK_MINUTES):
            if strong_etag(last_http.get('source_etag')): cond={'If-None-Match':last_http['source_etag']}
            elif last_http.get('source_last_modified'): cond={'If-Modified-Since':last_http['source_last_modified']}
        url=SOURCE+name
        raw,m=fetch(url,25_000_000,cond) if cond else fetch(url,25_000_000)
        out['http']=m
        if m.get('http_status',200)==304:
            req(cond and prior and raw==b'' and not m.get('sha256'),'unexpected or invalid 304')
            bad=(('If-None-Match' in cond and m.get('source_etag')!=cond['If-None-Match']) or ('If-Modified-Since' in cond and m.get('source_last_modified') not in (None,cond['If-Modified-Since'])))
            if bad:
                out['conditional_response_before_refetch']=m;raw,m=fetch(url,25_000_000);out['http']=m
        retrieved=m.get('http_status',200)==200;req(retrieved or m['http_status']==304,'unexpected HTTP response')
        if retrieved: req(sha(raw)==m['sha256'],'body checksum')
        version=m['sha256'] if retrieved else prior['version_sha256']
        out.update(version_sha256=version,validation_method=('full_body_sha256' if retrieved else ('304_strong_etag' if 'If-None-Match' in cond else '304_last_modified')),last_full_body_received_utc=m['received_utc'] if retrieved else last_http['received_utc'])
        if m.get('source_last_modified'):
            mod=parsedate_to_datetime(m['source_last_modified']);req(snap-dt.timedelta(minutes=5)<=mod<=parse(m['received_utc'])+dt.timedelta(minutes=5),'suspicious HTTP modification time')
        row=db.execute('SELECT received,ready,payload FROM versions WHERE name=? AND sha=?',(name,version)).fetchone()
        if row and intact(state,json.loads(row[2])):
            payload=json.loads(row[2]);first,ready=row[:2]
        else:
            req(retrieved,'304 cannot repair missing numerical archive')
            payload,crops=decode(raw,snap);payload['crops']={}
            for label,b in crops.items():
                cid=sha(b);rel='crops/'+cid+'.npz';atomic(state/rel,b)
                req(sha((state/rel).read_bytes())==cid,'persisted crop checksum')
                payload['crops'][label]={'path':rel,'sha256':cid,'bytes':len(b)}
            first,ready=row[:2] if row else (m['received_utc'],stamp(clock()))
            db.execute('INSERT OR REPLACE INTO versions VALUES(?,?,?,?,?)',(name,version,first,ready,dump(payload)))
        if keep_raw and retrieved: atomic(state/'raw'/version,raw)
        samesnap=db.execute('SELECT count(*) FROM versions WHERE name=?',(name,)).fetchone()[0]
        out.update(payload,first_received_utc=first,first_validated_utc=ready,validated_this_poll_utc=ready if row is None else stamp(clock()),new_version=row is None,versions_for_snapshot=samesnap,**fresh(payload,clock()))
        out['domain_usable']={d:out['within_freshness'] and all(x['valid']>=.9*x['total'] for x in w['by_duration'].values()) for d,w in payload['domains'].items()}
        out['usable']=all(out['domain_usable'].values());out['status']='ok' if out['usable'] else 'unavailable'
    except Exception as e:
        out.update(status='error',usable=False,error=type(e).__name__+': '+str(e));db.rollback()
    finally:
        out['finished_utc']=stamp(clock())
        db.execute('INSERT INTO polls VALUES(?,?)',(out['started_utc'],dump(out)));db.commit();db.close()
    return out
def asof(state,at):
    """Numerical guidance proven usable by an explicit UTC clock. Reads only durable records."""
    at=parse(at) if isinstance(at,str) else at
    req(at.tzinfo is not None,'supply explicit timezone');cut=stamp(at)
    root=Path(state);dbpath=root/'ffg'/'ffg.sqlite3'
    result={'source':'ffg','asof_utc':cut,'status':'unknown','usable':False,'reason':'no prior validated FFG'}
    if not dbpath.is_file(): return result
    with sqlite3.connect(dbpath.resolve().as_uri()+'?mode=ro',uri=True) as db:
        polls=[json.loads(r[0]) for r in db.execute('SELECT receipt FROM polls WHERE started<=? ORDER BY started DESC',(cut,))]
    finished=[r for r in polls if r['finished_utc']<=cut]
    if finished:
        q=finished[0];result.update(last_poll_status=q['status'],last_poll_finished_utc=q['finished_utc'],last_poll_candidate=q.get('candidate'),last_poll_error=q.get('error'))
    eligible=[]
    for p in polls:
        if p.get('status') not in ('ok','unavailable'): continue
        verified=p.get('validated_this_poll_utc',p['first_validated_utc'] if p.get('new_version') else p['finished_utc'])
        if verified<=cut and p['snapshot_utc']<=cut:
            eligible.append((p['snapshot_utc'],verified,p))
    if not eligible: return result
    _,verified,p=max(eligible,key=lambda t:t[:2]);times=fresh(p,at)
    result.update({k:p[k] for k in ('candidate','snapshot_utc','reference_utc','version_sha256','first_received_utc','first_validated_utc','domains','bands')})
    result.update(times,validation_method=p.get('validation_method','full_body_sha256'),last_full_body_received_utc=p.get('last_full_body_received_utc',p['http']['received_utc']),last_version_check_utc=verified,crops={k:{**v,'path':'ffg/'+v['path']} for k,v in p['crops'].items()})
    for crop in result['crops'].values():
        path=root/crop['path']
        if not path.is_file() or sha(path.read_bytes())!=crop['sha256']:
            result['reason']='missing or corrupt retained numerical crop';return result
    result['domain_usable']={d:times['within_freshness'] and all(x['valid']>=.9*x['total'] for x in w['by_duration'].values()) for d,w in p['domains'].items()}
    result['usable']=all(result['domain_usable'].values());result['status']='ok' if result['usable'] else 'unavailable'
    result['reason']='within local freshness and coverage policy' if result['usable'] else ('expired' if not times['within_freshness'] else 'less than 90% valid local area')
    return result
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--state',type=Path,required=True);p.add_argument('--out',type=Path);p.add_argument('--keep-raw',action='store_true',help='optional temporary raw validation cache');ns=p.parse_args()
    o=observe(ns.state,keep_raw=ns.keep_raw)
    if ns.out: atomic(ns.out,(json.dumps(o,indent=2,allow_nan=False)+'\n').encode())
    print(dump(o));return 0 if o['status']=='ok' else 2
if __name__=='__main__': raise SystemExit(main())
