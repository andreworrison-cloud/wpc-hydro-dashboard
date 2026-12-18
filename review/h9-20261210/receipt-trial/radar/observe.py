"""Prospective first LOCAL numerical receipt (NOAA public MRMS mirror). Never uses archive posting as receipt."""
from __future__ import annotations
import argparse, concurrent.futures, fcntl, gzip, hashlib, io, json, os, re, sys, tempfile
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET
import numpy as np
from osgeo import gdal

gdal.UseExceptions()
gdal.SetCacheMax(64<<20)
ROOT='https://noaa-mrms-pds.s3.amazonaws.com/'
PRODUCT='RadarOnly_QPE_15M'
METROS={'charlotte':(-81.15,-80.50,34.90,35.55),'st_louis':(-90.59,-90.07,38.40,38.90)}
def now(): return datetime.now(timezone.utc)
def stamp(t): return t.astimezone(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')
def tm(s): return datetime.fromisoformat(s.replace('Z','+00:00'))
def digest(d): return hashlib.sha256(d).hexdigest()
def request(url,limit):
    with urlopen(Request(url,headers={'User-Agent':'WPC-Hydro-H9-SilentResearch/1.0'}),timeout=20) as r:
        data=r.read(limit+1); end=stamp(now()); heads={k.lower():v for k,v in r.headers.items()}
    if len(data)>limit: raise ValueError('response oversized')
    return data,end,heads
def append(p,j):
    with p.open('a',encoding='utf8') as f:
        f.write(json.dumps(j,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n'); f.flush();os.fsync(f.fileno())
def records(p):
    if not p.exists():return []
    return [json.loads(line) for line in p.read_text().splitlines() if line.strip()]
def catalog(day):
    name=day.strftime('%Y%m%d');prefix=f'CONUS/{PRODUCT}_00.00/{name}/'
    url=ROOT+'?'+urlencode({'list-type':'2','prefix':prefix})
    started=stamp(now());raw,received,h=request(url,2<<20);x=ET.fromstring(raw)
    if x.findtext('{*}IsTruncated')!='false' or x.findtext('{*}Prefix')!=prefix: raise ValueError('incomplete index')
    entries=[]
    for c in x.findall('{*}Contents'):
        key=c.findtext('{*}Key')
        m=re.fullmatch(re.escape(prefix+'MRMS_'+PRODUCT+'_00.00_'+name+'-')+r'(\d{6})\.grib2\.gz',key)
        if not m:continue
        valid=datetime.strptime(name+m[1],'%Y%m%d%H%M%S').replace(tzinfo=timezone.utc)
        if valid.minute%15 or valid.second:continue
        entries.append({'key':key,'valid_utc':stamp(valid),'index_modified_utc':stamp(tm(c.findtext('{*}LastModified'))),'etag':c.findtext('{*}ETag').strip('"'),'size':int(c.findtext('{*}Size')),'index_seen_utc':received})
    return entries,{'request_started_utc':started,'utc':received,'url':url,'count':len(entries),'source_date':h.get('date'),'sha256':digest(raw)}
def fetch(v):
    started=stamp(now());raw,received,heads=request(ROOT+v['key'],32<<20)
    if len(raw)!=v['size'] or heads['etag'].strip('"')!=v['etag'] or stamp(parsedate_to_datetime(heads['last-modified']))!=v['index_modified_utc']: raise ValueError('listing/object changed between requests; retry on next poll')
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f:data=f.read((48<<20)+1)
    if len(data)>48<<20 or data[:4]!=b'GRIB' or data[7]!=2 or int.from_bytes(data[8:16],'big')!=len(data) or data[-4:]!=b'7777': raise ValueError('not an intact single GRIB2 message')
    return data,dict(**v,payload_sha256=digest(raw),get_started_utc=started,payload_received_utc=received,object_source_date=heads.get('date'),http_content_length=int(heads.get('content-length',len(raw))))
def decode(grib,j,out):
    path='/vsimem/prospective_'+j['payload_sha256'];gdal.FileFromMemBuffer(path,grib)
    try:
        ds=gdal.Open(path);band=ds.GetRasterBand(1);m=band.GetMetadata()
        if (ds.RasterXSize,ds.RasterYSize,ds.RasterCount)!=(7000,3500,1) or not np.allclose(ds.GetGeoTransform(),[-130,.01,0,55,0,-.01],rtol=0,atol=1e-6) or not ds.GetSpatialRef().IsGeographic():raise ValueError('unexpected native geometry')
        if (m['GRIB_ELEMENT'],m['GRIB_UNIT'],m['GRIB_DISCIPLINE'],m['GRIB_COMMENT'])!=(PRODUCT,'[mm]','209','Radar precipitation accumulation 15-minute [mm]') or int(m['GRIB_VALID_TIME'])!=tm(j['valid_utc']).timestamp():raise ValueError('wrong GRIB product, duration, units or valid time')
        fields={};cov={}
        for metro,(w,e,s,n) in METROS.items():
            a=band.ReadAsArray(round((w+130)*100),round((55-n)*100),round((e-w)*100),round((n-s)*100)).astype('float32')
            nodata=band.GetNoDataValue();a[(a<0)|(~np.isfinite(a))]=np.nan
            if nodata is not None:a[a==nodata]=np.nan
            fields[metro]=a;good=np.isfinite(a)
            cov[metro]={'valid_cells':int(good.sum()),'total_cells':int(a.size),'wet_cells':int((a>0).sum()),'max_mm':round(float(np.nanmax(a)),4) if good.any() else None}
        filename=Path(j['key']).name.removesuffix('.grib2.gz')+'_'+j['payload_sha256']+'.npz'
        d=out/'fields';d.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=d,suffix='.npz',delete=False) as f:
            np.savez_compressed(f,**fields);f.flush();os.fsync(f.fileno());tmp=Path(f.name)
        final=d/filename;os.replace(tmp,final)
        return dict(**j,ready_utc=stamp(now()),product=PRODUCT,source=ROOT+j['key'],crop_file='fields/'+filename,crop_sha256=digest(final.read_bytes()),coverage=cov)
    finally:
        band=ds=None;gdal.Unlink(path)
def inventory_before(events,asof):
    # For each valid time select last revision this collector had actually decoded by the decision instant.
    p={}
    for v in sorted(events,key=lambda a:a['ready_utc']):
        valid=tm(v['valid_utc'])
        if tm(v['ready_utc'])<=asof and valid<=asof:p[valid]=v
    return p
def evaluate(out,asof,events=None):
    hist=inventory_before(records(out/'events.jsonl') if events is None else events,asof)
    if not hist:return {'decision_utc':stamp(asof),'latest_valid_utc':None,'reason':'no previously decoded local field','metros':{}}
    end=max(hist); latest=hist[end];age=(asof-end).total_seconds();stale=age>22*60
    result={'decision_utc':stamp(asof),'latest_valid_utc':stamp(end),'latest_ready_utc':latest['ready_utc'],'age_seconds':round(age,3),'reason':'latest older than 22 min' if stale else 'fresh','metros':{}}
    fields={}
    for i in range(12):
        t=end-timedelta(minutes=15*i)
        if t not in hist or stale:continue
        r=hist[t];p=out/r['crop_file']
        if not p.exists() or digest(p.read_bytes())!=r['crop_sha256']:continue
        with np.load(p,allow_pickle=False) as z:fields[i]={m:z[m].astype('float64') for m in METROS}
    for name in METROS:
        modes={}
        for mode,n,cut in [('latest_15m',1,6.35),('rolling_1h',4,12.7),('rolling_3h',12,25.4)]:
            if any(i not in fields for i in range(n)):
                modes[mode]={'status':'unknown','reason':'stale latest' if stale else 'one or more adjacent numerical frames unavailable'};continue
            vals=np.sum([fields[i][name] for i in range(n)],axis=0);good=np.isfinite(vals)
            modes[mode]={'status':'available' if good.any() else 'unknown','valid_cells':int(good.sum()),'total_cells':int(vals.size),'cells_at_research_mark':int(np.count_nonzero(np.round(vals,5)>=cut)) if good.any() else None,'max_in':round(float(np.nanmax(vals))/25.4,4) if good.any() else None}
        result['metros'][name]=modes
    return result
def run(state):
    out=state/'radar'; out.mkdir(parents=True,exist_ok=True)
    with (out/'collector.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        start=now();floor=start.replace(minute=start.minute//15*15,second=0,microsecond=0);cutoff=floor-timedelta(hours=3,minutes=30)
        events=records(out/'events.jsonl');hist=inventory_before(events,start);prior=records(out/'polls.jsonl');errors=[];indices=[];candidates=[]
        for d in sorted({cutoff.date(),floor.date()}):
            try:entries,idx=catalog(d);indices.append(idx);candidates.extend(e for e in entries if cutoff<=tm(e['valid_utc'])<=floor)
            except Exception as ex:errors.append({'phase':'list','date':str(d),'message':str(ex)})
        candidates.sort(key=lambda j:j['valid_utc'],reverse=True)
        touched=[]; skipped=0
        for j in candidates:
            old=hist.get(tm(j['valid_utc']))
            if old and all(j[k]==old[k] for k in ['etag','size','index_modified_utc']) and (out/old['crop_file']).is_file() and digest((out/old['crop_file']).read_bytes())==old['crop_sha256']:
                skipped+=1;continue
            touched.append(j)
        new=[]
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
            fs={ex.submit(fetch,j):j for j in touched}
            for f in concurrent.futures.as_completed(fs):
                j=fs[f]
                try:
                    data,r=f.result(); rec=decode(data,r,out); old=hist.get(tm(j['valid_utc']))
                    rec['previous_sha256']=old['payload_sha256'] if old else None
                    negative=next((q for q in reversed(prior) if j['valid_utc'] in (q.get('missing_at_listing') or [])),None)
                    rec['observed_after_missing_list_utc']=next((i['utc'] for i in negative['indexes'] if tm(j['valid_utc']).strftime('%Y%m%d') in i['url']),None) if negative else None
                    rec['had_prior_poll']=bool(prior)
                    rec['receipt_kind']='new_valid_time' if not old else ('reobserved_same_content' if old['payload_sha256']==rec['payload_sha256'] else 'revised')
                    append(out/'events.jsonl',rec);events.append(rec);new.append(rec['valid_utc'])
                except Exception as err:
                    errrec={'phase':'object','key':j['key'],'message':str(err),'index_seen_utc':j['index_seen_utc'],'etag':j['etag']}
                    if f.done() and f.exception() is None:
                        decoded=f.result()[1];errrec.update(payload_received_utc=decoded['payload_received_utc'],payload_sha256=decoded['payload_sha256'])
                    errors.append(errrec)
        end=now();summary={'schema':1,'start_utc':stamp(start),'end_utc':stamp(end),'source':'NOAA public MRMS S3','indexes':indices,'listed_in_lookback':len(candidates),'missing_at_listing':[stamp(cutoff+timedelta(minutes=15*i)) for i in range(15) if stamp(cutoff+timedelta(minutes=15*i)) not in {j['valid_utc'] for j in candidates}] if not any(e['phase']=='list' for e in errors) else None,'duplicate_versions':skipped,'newly_received':new,'errors':errors,'desk':evaluate(out,end,events)}
        append(out/'polls.jsonl',summary)
        return summary
if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__);arg.add_argument('--state',type=Path,required=True);arg.add_argument('--as-of',help='UTC decision time: evaluate existing ledger offline');a=arg.parse_args()
    if a.as_of and not a.as_of.endswith('Z'):arg.error('--as-of requires UTC timestamp ending Z')
    result=evaluate(a.state/'radar',tm(a.as_of)) if a.as_of else run(a.state);print(json.dumps(result,sort_keys=True));sys.exit(2 if result.get('errors') else 0)
