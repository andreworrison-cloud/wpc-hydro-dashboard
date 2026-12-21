"""One retrospective review of Oregon, no triggers or in-event decisions.
Invoke after both the response interval and Pass 2 allowance have elapsed.
"""
from datetime import datetime,timezone,timedelta
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request,urlopen
from statistics import median
import argparse,gzip,hashlib,io,json
from osgeo import gdal
import numpy as np
from basins import weights,average
from national import dump

HERE=Path(__file__).resolve().parent
UTC=timezone.utc
BEGIN=datetime(2026,12,18,6,tzinfo=UTC)
H=timedelta(hours=1)
END=BEGIN+6*H
STOP=END+6*H
PRODUCT='MultiSensor_QPE_06H_Pass2'
SERIES={'14301500':'67f51c88639b44449bb107fb7fc45bb1','14302480':'9463bda9a3bb42ee8c1be5944c0781dc'}
def iso(d):return d.astimezone(UTC).isoformat().replace('+00:00','Z')
def parse(s):
    t=datetime.fromisoformat(s.replace('Z','+00:00'))
    if t.tzinfo is None:raise ValueError('Timezone missing')
    return t.astimezone(UTC)
def sha(payload):return hashlib.sha256(payload).hexdigest()


def get(out,tag,url,limit):
    # Retrieval time describes this archive read, never availability during the event.
    info={'url':url,'requested_utc':iso(datetime.now(UTC))}
    try:
        with urlopen(Request(url,headers={'User-Agent':'H9-water-research/1.0'}),timeout=45) as f:
            raw=f.read(limit+1)
            info.update(retrieved_utc=iso(datetime.now(UTC)),modified=f.headers.get('Last-Modified'),
                        bytes=len(raw),sha256=sha(raw))
            if not raw or len(raw)>limit or len(raw)!=int(f.headers.get('Content-Length',len(raw))):
                raise ValueError('Invalid length')
        (out/tag).write_bytes(raw)
        return raw
    except Exception as exc:
        info.update(error=str(exc));raise
    finally:
        dump(out/(tag+'.meta.json'),info)


def rainfall(raw,t,stations):
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f:
        buf=f.read((64<<20)+1)
    if len(buf)>64<<20 or not buf.startswith(b'GRIB') or buf[7]!=2 or not buf.endswith(b'7777') or len(buf)!=int.from_bytes(buf[8:16],'big'):
        raise ValueError('Invalid GRIB2 length')
    path='/vsimem/h9-or-'+sha(buf)
    gdal.FileFromMemBuffer(path,buf)
    try:
        d=gdal.Open(path)
        if (d.RasterXSize,d.RasterYSize,d.RasterCount)!=(7000,3500,1) or not d.GetSpatialRef().IsGeographic() or not np.allclose(
                d.GetGeoTransform(),[-130,.01,0,55,0,-.01],atol=1e-6,rtol=0):
            raise ValueError('Grid mismatch')
        b=d.GetRasterBand(1)
        m=b.GetMetadata()
        if not (m['GRIB_ELEMENT']==PRODUCT and m['GRIB_UNIT']=='[mm]' and '6-hour' in m['GRIB_COMMENT']
            and m['GRIB_DISCIPLINE']=='209' and m['GRIB_PDS_TEMPLATE_NUMBERS'].split()[:2]==['6','39']
            and int(m['GRIB_VALID_TIME'])==int(m['GRIB_REF_TIME'])==int(t.timestamp())):
            raise ValueError('Unexpected time, units, duration or product')
        # [-124,-123] × [45,46], contains both frozen footprints.
        z=b.ReadAsArray(600,900,100,100).astype(float)
        z[(z==b.GetNoDataValue())|~np.isfinite(z)|(z<0)]=np.nan
        ans={}
        for st in stations:
            area=weights(st['geometry'],[-124,.01,0,46,0,-.01],z.shape)
            value,cov=average(z/25.4,area)
            ans[st['site']]={'pass2_in':value,'covered_pct':cov}
        return ans
    finally:
        b=d=None;gdal.Unlink(path)

def flow(rows,k,area):
    obs={}
    for f in rows:
        r=f['properties']
        if r['monitoring_location_id']!='USGS-'+k or r['time_series_id']!=SERIES[k]:continue
        if r['parameter_code']!='00060' or r['unit_of_measure']!='ft^3/s' or r['statistic_id']!='00011':
            raise ValueError('Wrong quantity')
        t=parse(r['time'])
        if not BEGIN-3*H<=t<=STOP:continue
        if t in obs:raise ValueError('Duplicate time')
        if r['approval_status'] not in ('Provisional','Approved') or r['value'] is None:continue
        x=float(r['value'])
        if not np.isfinite(x) or x<0:continue
        obs[t]=(x,r['approval_status'],r.get('qualifier'))
    baseline=sorted(t for t in obs if t<BEGIN)
    response=sorted(t for t in obs if t>=BEGIN)
    result=dict(n_before=len(baseline),n_after=len(response),
        approved=sum(r[1]=='Approved' for r in obs.values()),provisional=sum(r[1]=='Provisional' for r in obs.values()))
    def complete(ts,l,r):
        if not ts or ts[0]-l>H/4 or r-ts[-1]>H/4:return False
        if any(b-a>H/2 for a,b in zip(ts,ts[1:])):return False
        return all(any(l+i*H/2<=t<l+(i+1)*H/2 for t in ts) for i in range(int((r-l)/(H/2))))
    pairs=[(obs[t][0]-obs[t-H][0],t) for t in response if t-H>=BEGIN and t-H in obs]
    if not complete(baseline,BEGIN-3*H,BEGIN) or not complete(response,BEGIN,STOP) or not pairs:
        return dict(result,status='incomplete',rise_cfs_mi2=None)
    peak=max(response,key=lambda t:obs[t][0])
    base=median(obs[t][0] for t in baseline)
    change,when=max(pairs,key=lambda p:p[0])
    return dict(result,status='includes provisional' if result['provisional'] else 'approved',
        baseline_cfs=base,peak_cfs=obs[peak][0],peak_utc=iso(peak),peak_approval=obs[peak][1],
        peak_qualifier=obs[peak][2],rise_cfs_mi2=round((obs[peak][0]-base)/area,3),
        last30m_peak=any(t>=STOP-H/2 and obs[t][0]==obs[peak][0] for t in response),
        largest_hour_cfs_mi2=round(change/area,3),hour_ending_utc=iso(when))


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('--out',required=True,type=Path)
    out=cli.parse_args().out
    if datetime.now(UTC)<STOP+4*H:
        cli.error('Do not run before 2026-12-18 22:00Z; outcomes are not ready')
    if out.exists():cli.error('Must use a new output directory')
    raw=(HERE/'web/oregon.json').read_bytes()
    if sha(raw)+'  oregon.json' not in (HERE/'assets.sha256').read_text().splitlines():raise ValueError('Changed case')
    d=json.loads(raw)
    out.mkdir(parents=True)
    rows={r['site']:dict(wpc_in=r['wpc'],ndfd_in=r['ndfd']) for r in d['stats']}
    errors={}
    for t,tag in [(END,'shift'),(STOP,'following')]:
        url=f'https://noaa-mrms-pds.s3.amazonaws.com/CONUS/{PRODUCT}_00.00/{t:%Y%m%d}/MRMS_{PRODUCT}_00.00_{t:%Y%m%d-%H%M%S}.grib2.gz'
        try:
            rain=rainfall(get(out,tag+'.grib2.gz',url,32<<20),t,d['stations'])
            for k in rows:
                rows[k][tag]=rain[k]
                if tag=='shift' and rain[k]['pass2_in'] is not None:
                    for src in ('wpc','ndfd'):
                        rows[k][src+'_minus_pass2_in']=round(rows[k][src+'_in']-rain[k]['pass2_in'],4)
        except Exception as exc:errors[tag]=str(exc)
    url='https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/items?'+urlencode(dict(
        f='json',bbox='-123.95,45.27,-123.34,45.82',parameter_code='00060',
        datetime=iso(BEGIN-3*H)+'/'+iso(STOP),limit=10000))
    try:
        doc=json.loads(get(out,'flow.json',url,10<<20))
        if any(r.get('rel')=='next' for r in doc.get('links',[])):raise ValueError('Truncated flow response')
        for st in d['stations']:
            k=st['site']
            rows[k]['discharge']=flow(doc['features'],k,st['area'])
    except Exception as exc:errors['flow']=str(exc)
    gaps=bool(errors) or any(r.get('discharge',{}).get('rise_cfs_mi2') is None or
           any(r.get(t,{}).get('pass2_in') is None for t in ['shift','following']) for r in rows.values())
    result=dict(case='OR-20261218T06Z',start=iso(BEGIN),end=iso(END),response_end=iso(STOP),
        case_sha256=sha(raw),assessment='archive comparison only; no desk receipts, lead, or flood classification',
        status='gaps' if gaps else 'available',stations=rows,errors=errors)
    dump(out/'review.json',result)
    (out/'SHA256SUMS').write_text(''.join(sha(p.read_bytes())+'  '+p.name+'\n' for p in sorted(out.iterdir())))
    print(json.dumps(result,indent=2))
    if gaps:raise SystemExit(1)

if __name__=='__main__':main()
