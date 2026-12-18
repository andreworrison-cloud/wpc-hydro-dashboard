"""Shift-start forecasts from NOAA HRRR and the preceding nominal IEM FFG cycle; never forward-fill missing signed data. Python 3, GDAL, NumPy, pyproj."""
from pathlib import Path
import argparse,csv,json,re,time,hashlib,datetime as dt
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
from urllib.request import Request,urlopen
from threading import Lock
import numpy as np
from osgeo import gdal
from pyproj import Transformer
O=Path(__file__).resolve().parent;UTC=dt.timezone.utc;gdal.UseExceptions();LOCK=Lock();PCT=['CRAIN','CSNOW','CICEP','CFRZR']
def z(t):return t.astimezone(UTC).strftime('%Y-%m-%dT%H:%M:%SZ')
def tm(t):return dt.datetime.fromisoformat(t.replace('Z','+00:00'))
def sha(b):return hashlib.sha256(b).hexdigest()
def get(p,url,byte=None):
 side=p.with_suffix(p.suffix+'.json');
 if p.exists() and side.exists():
  j=json.loads(side.read_text());assert j['url']==url and j.get('bytes_requested')==byte and sha(p.read_bytes())==j['sha256'];return j
 for i in range(5):
  try:
   with urlopen(Request(url,headers={'User-Agent':'WPC-H9-review/1.0',**({'Range':'bytes=%s-%s'%tuple(byte)} if byte else {})}),timeout=38) as r:
    b=r.read(8_000_001);assert len(b)<=8_000_000
    if byte:assert r.status==206 and r.headers['Content-Range'].startswith('bytes %d-%d/'%tuple(byte)) and len(b)==byte[1]-byte[0]+1
    j=dict(url=url,bytes_requested=byte,sha256=sha(b),last_modified=z(parsedate_to_datetime(r.headers['Last-Modified'])),etag=r.headers.get('ETag'),length=len(b));p.write_bytes(b);side.write_text(json.dumps(j));return j
  except Exception:
   if i==4:raise
   time.sleep(i+1)
def fetch_shift(cache,shift):
 start=tm(shift['start_utc']);init=start-dt.timedelta(hours=3);hh=init.strftime('%Y%m%d%H');folder=cache/shift['shift_id'];folder.mkdir(exist_ok=True,parents=True)
 def gethour(h):
  pref='https://noaa-hrrr-bdp-pds.s3.amazonaws.com/hrrr.%s/conus/hrrr.t%02dz.wrfsfcf%02d.grib2'%(init.strftime('%Y%m%d'),init.hour,h);ip=folder/f'f{h:02}.idx';meta=get(ip,pref+'.idx');lines=ip.read_text().splitlines();fields={}
  for v in (['LAND'] if h==3 else ['APCP'])+PCT:
   step=f'{h-1}-{h} hour acc fcst' if v=='APCP' else f'{h} hour fcst';matches=[i for i,l in enumerate(lines) if f'd={hh}:{v}:surface:{step}:' in l];assert len(matches)==1,(hh,v,step);i=matches[0];ran=[int(lines[i].split(':')[1]),int(lines[i+1].split(':')[1])-1];p=folder/f'f{h:02}_{v}.grib2';fields[v]=dict(**get(p,pref+'?part='+str(ran[0]),ran),index_entry=lines[i]);
  return h,dict(index=meta,fields=fields)
 with ThreadPoolExecutor(max_workers=4) as pool:data=dict(pool.map(gethour,range(3,10)))
 directories=[];candidates=[]; cutoff=start.strftime('%Y%m%d%H');seen=set()
 for stamp in [start-dt.timedelta(hours=1),start-dt.timedelta(hours=24)]:
  dayurl=stamp.strftime('https://mesonet.agron.iastate.edu/archive/data/%Y/%m/%d/model/ffg/')
  if dayurl in seen:continue
  seen.add(dayurl);listing=folder/f'listing_{stamp:%Y%m%d}.html';directory=get(listing,dayurl);directories.append(directory);names=sorted(set(re.findall(r'href="(5kmffg_(\d{10})[.]grib2)"',listing.read_text())));candidates.extend((t,dayurl+name) for name,t in names if t<cutoff and t>=(start-dt.timedelta(hours=24)).strftime('%Y%m%d%H'))
 assert candidates;nom,url=max(candidates);ff=folder/'ffg.grib2';fg=get(ff,url);return dict(model_init=z(init),hrrr=data,ffg_listings=directories,ffg=fg,ffg_selected_snapshot=z(dt.datetime.strptime(nom,'%Y%m%d%H').replace(tzinfo=UTC)),earlier_snapshots=sorted(set(candidates)))

def compute(root,row,info):
 sid=row['shift_id'];cache=root/sid;ref=int(tm(info['model_init']).timestamp());ng=int(tm(info['ffg_selected_snapshot']).timestamp());screen=O.parent/'cohort';rad=np.load(screen/'screen-fields.npz');qmeta=json.loads((screen/'qpe-sources.json').read_text());qpe_record=next(o for o in qmeta['objects'] if o['valid_utc']==row['end_utc']);mm=rad[sid];assert sha(mm.astype('<f4').tobytes())==qpe_record['crop_sha256_f32_le'];w,e,s,n=qmeta['crop_w_e_s_n'];i0=int(round((n-35.55)*100));j0=int(round((-81.15-w)*100));mm=mm[i0:i0+65,j0:j0+65];assert mm.shape==(65,65);lon=np.round(-81.15+(.5+np.arange(65))*.01,3);lat=np.round(35.55-(.5+np.arange(65))*.01,3);assert (len(lon),len(lat))==(65,65);xx,yy=np.meshgrid(lon,lat);sx=np.append(xx.ravel(),-80.95431);sy=np.append(yy.ravel(),35.22255);shape=xx.shape;T=shape[0]*shape[1];store={}
 def indices(ds):
  geo=ds.GetGeoTransform();assert geo[2]==geo[4]==0;proj=ds.GetProjection();key=(geo,proj)
  if key not in store:
   x,y=Transformer.from_crs('EPSG:4326',proj,always_xy=True).transform(sx,sy);x=np.mod(x,360) if ds.GetSpatialRef().IsGeographic() and geo[0]>=0 else x;cc=np.floor((x-geo[0])/geo[1]).astype(int);rr=np.floor((y-geo[3])/geo[5]).astype(int);store[key]=(rr,cc)
  return store[key]
 def sample(ds,b):
  rr,cc=indices(ds);r,c=rr.min(),cc.min();assert 0<=r<=rr.max()<ds.RasterYSize and 0<=c<=cc.max()<ds.RasterXSize;arr=b.ReadAsArray(int(c),int(r),int(cc.max()-c+1),int(rr.max()-r+1)).astype(float);nod=b.GetNoDataValue();arr[arr==nod]=np.nan;return arr[rr-r,cc-c]
 phases={};apcp={}
 for h in range(3,10):
  p={}
  for v in (['LAND'] if h==3 else ['APCP'])+PCT:
   ds=gdal.Open(str(cache/f'f{h:02}_{v}.grib2'));assert ds.RasterCount==1;b=ds.GetRasterBand(1);m=b.GetMetadata();assert m['GRIB_SHORT_NAME']=='0-SFC' and int(m['GRIB_REF_TIME'])==ref and int(m['GRIB_VALID_TIME'])==ref+3600*h and int(m['GRIB_FORECAST_SECONDS'])==3600*(h-(v=='APCP'));a=sample(ds,b)
   if v=='APCP':
    t=list(map(int,m['GRIB_PDS_TEMPLATE_ASSEMBLED_VALUES'].split()));assert m['GRIB_ELEMENT'] in ('APCP01','APCP') and m['GRIB_UNIT']=='[kg/(m^2)]' and t[23]==1 and t[25:27]==[1,1] and np.nanmin(a)>=0;apcp[h]=a
   else:
    assert m['GRIB_ELEMENT']==v and np.isin(a[np.isfinite(a)],[0,1]).all()
    if v=='LAND':land=a==1
    else:p[v]=a
  phases[h]=(p['CRAIN']==1,~np.isfinite(p['CRAIN'])|np.logical_or.reduce([p[v]!=0 for v in PCT[1:]]))
 f=gdal.Open(str(cache/'ffg.grib2'));candidates=[]
 for i in range(1,f.RasterCount+1):
  b=f.GetRasterBand(i);m=b.GetMetadata();pp=list(map(int,m['GRIB_PDS_TEMPLATE_ASSEMBLED_VALUES'].split()));
  if pp[26]==6:
   assert m['GRIB_ELEMENT']=='FFLDG' and m['GRIB_UNIT']=='[kg/(m^2)]' and pp[21]==pp[25]==1 and int(m['GRIB_REF_TIME'])<int(tm(row['start_utc']).timestamp()) and int(m['GRIB_VALID_TIME'])==int(m['GRIB_REF_TIME'])+21600;ff_ref=int(m['GRIB_REF_TIME']);candidates.append(sample(f,b)/25.4)
 assert len(candidates)==1;ft=candidates[0];ft[(ft<=0)|(ft>50)]=np.nan
 q=sum(apcp.values())/25.4;amb=np.zeros(sx.shape,bool);frozen=np.zeros(sx.shape,bool);eligible=land&np.isfinite(ft)&np.isfinite(q)
 for h in range(4,10):
  wet=apcp[h]>0;rain,bad=phases[h];prev,pbad=phases[h-1];amb|=wet&~(rain|prev);frozen|=wet&(bad|pbad)
 eligible&=~(frozen|amb);su=np.where(eligible,q-ft,np.nan);obs=mm.astype(float)/25.4;kp=(np.abs(lat-35.22255).argmin(),np.abs(lon+80.95431).argmin());
 def num(x):return round(float(x),5) if np.isfinite(x) else ''
 aw=np.maximum(0,q[:-1]-ft[:-1]);ep=eligible[:-1];qp=q[:-1];fg=ft[:-1];actual=obs.ravel();mask=ep&np.isfinite(actual);pos=(qp>fg)&mask;op=(actual>fg)&mask
 latest=max(j['last_modified'] for h,r in info['hrrr'].items() for j in [r['index'],*r['fields'].values()]);assert latest<row['start_utc'];info['latest_hrrr_object']=latest;info['ffg_internal_reference']=z(dt.datetime.fromtimestamp(ff_ref,UTC));info['ffg_archive_available_before_start']=info['ffg']['last_modified']<=row['start_utc'];info['archive_is_not_desk_receipt']=True;info['KCLT_hourly_qpf_in']=[num(apcp[h][-1]/25.4) for h in range(4,10)]
 summary=dict(shift_id=sid,start_utc=row['start_utc'],end_utc=row['end_utc'],model_init=info['model_init'],hrrr_latest_object_utc=latest,ffg_snapshot=info['ffg_selected_snapshot'],ffg_internal_reference=info['ffg_internal_reference'],ffg_archive_last_modified=info['ffg']['last_modified'],KCLT_raw_qpf_in=num(q[-1]),KCLT_nominal_ffg_in=num(ft[-1]),KCLT_signed_surplus_in=num(su[-1]),KCLT_mask_status='eligible' if eligible[-1] else ('missing_FFG' if not np.isfinite(ft[-1]) else 'no_land' if not land[-1] else 'frozen_or_missing_phase' if frozen[-1] else 'unclear_wet_hour_phase'),KCLT_verify_MRMS_in=num(obs[kp]),domain_cells=T,eligible_cells=int(ep.sum()),masked=int(T-ep.sum()),positive_forecast=int((np.isfinite(su[:-1])&(su[:-1]>0)).sum()),verify_common_cells=int(mask.sum()),common_positive_observed=int(op.sum()),common_overlap_positive=int((pos&op).sum()),positive_raw_apcp_before_phase_mask=int((np.isfinite(qp)&np.isfinite(fg)&(qp>fg)).sum()),max_eligible_signed_in=num(np.max(su[:-1][ep]) if ep.any() else np.nan))
 (O/'fields').mkdir(exist_ok=True);np.savez_compressed(O/'fields'/(sid+'.npz'),lon=lon,lat=lat,qpf_in=q[:-1].reshape(shape).astype('f4'),ffg_in=fg.reshape(shape).astype('f4'),signed_surplus_in=su[:-1].reshape(shape).astype('f4'),land=land[:-1].reshape(shape),unclear_phase=amb[:-1].reshape(shape),mixed_or_missing_phase=frozen[:-1].reshape(shape));return summary

def main():
 a=argparse.ArgumentParser();a.add_argument('--cache',type=Path,required=True);a.add_argument('--fetch-only',action='store_true');args=a.parse_args();manifest=O.parent/'cohort/shifts.csv';freeze=json.loads((O.parent/'cohort/freeze.json').read_text());assert sha(manifest.read_bytes())==freeze['sha256']['shifts.csv'];s=list(csv.DictReader(manifest.open()));source={};summary=[]
 def retrieve(row):return row['shift_id'],fetch_shift(args.cache,row)
 with ThreadPoolExecutor(max_workers=3) as pool:source=dict(pool.map(retrieve,s))
 if args.fetch_only:print('fetched',len(source),'forecast/FFG sets');return
 for row in s:
  info=source[row['shift_id']];r=compute(args.cache,row,info);summary.append(r);print(r,flush=True)
 with (O/'summary.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,list(summary[0]),lineterminator='\n');w.writeheader();w.writerows(summary)
 (O/'sources.json').write_text(json.dumps(source,indent=1)+'\n')
if __name__=='__main__':main()
