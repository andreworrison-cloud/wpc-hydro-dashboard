"""Frozen-case RRFS/HRRR comparison; run after fetching, against hash-verified prior archives."""
import json,csv,hashlib,sys
from pathlib import Path
from datetime import datetime,timedelta,timezone
from email.utils import parsedate_to_datetime
import numpy as np
from osgeo import gdal
from pyproj import Transformer
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P/'helpers/atlas'))
from basins import weights
gdal.UseExceptions()
PHASE=['CRAIN','CSNOW','CICEP','CFRZR']
H=timedelta(hours=1)
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def utc(s):return datetime.fromisoformat(s.replace('Z','+00:00'))
def iso(t):return t.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
def write(name,rows):
 if not rows:return
 with (P/name).open('w') as f:
  w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def sample(ds,b,X,Y):
 gt=ds.GetGeoTransform();assert gt[2]==gt[4]==0
 x,y=Transformer.from_crs('EPSG:4326',ds.GetProjection(),always_xy=True).transform(X,Y)
 if ds.GetSpatialRef().IsGeographic() and gt[0]>=0:x=x%360
 cols=np.floor((x-gt[0])/gt[1]).astype(int);rows=np.floor((y-gt[3])/gt[5]).astype(int)
 c0,c1,r0,r1=cols.min(),cols.max(),rows.min(),rows.max()
 assert 0<=c0<=c1<ds.RasterXSize and 0<=r0<=r1<ds.RasterYSize
 a=b.ReadAsArray(int(c0),int(r0),int(c1-c0+1),int(r1-r0+1)).astype(float)
 a[a==b.GetNoDataValue()]=np.nan
 return a[rows-r0,cols-c0]
def model(k,init,model,X,Y):
 if model=='hrrr':
  home=P.parent/'desk/cache'/k;info=read(P.parent/'desk'/(k+'-sources.json'));assert utc(info['model_init'])==init
 else:home=P/'rrfs'/k
 phase={};hourly={};land=None;latest=[]
 for h in range(3,10):
  if model=='hrrr':
   source=info['hrrr'][str(h)];assert sha(home/f'f{h:02}.idx')==source['index']['sha256']
   clocks=[utc(source['index']['last_modified'])]
   files=[(home/f'f{h:02}_{v}.grib2',j) for v,j in source['fields'].items()];clocks.extend(utc(j['last_modified']) for _,j in files)
  else:
   idx=home/f'f{h:02}.idx';j=read(idx.with_suffix('.idx.json'));assert sha(idx)==j['sha256'];clocks=[parsedate_to_datetime(j['modified'])]
   files=[]
   for v in (['LAND'] if h==3 else ['APCP'])+['phase']:
    p=home/f'f{h:02}_{v}.grib2';j=read(p.with_suffix('.grib2.json'));files.append((p,j));clocks.append(parsedate_to_datetime(j['modified']))
    assert all(l in idx.read_text().splitlines() for l in j['index_entries'])
  latest.append(max(clocks));values={}
  for p,j in files:
   assert sha(p)==j['sha256'];d=gdal.Open(str(p))
   for i in range(1,d.RasterCount+1):
    b=d.GetRasterBand(i);m=b.GetMetadata();v=m['GRIB_ELEMENT']
    assert int(m['GRIB_REF_TIME'])==int(init.timestamp()) and int(m['GRIB_VALID_TIME'])==int((init+h*H).timestamp()) and m['GRIB_SHORT_NAME']=='0-SFC'
    a=sample(d,b,X,Y)
    if v in ['APCP','APCP01']:
     assert h>=4 and m['GRIB_UNIT']=='[kg/(m^2)]' and int(m['GRIB_FORECAST_SECONDS'])==(h-1)*3600
     pp=list(map(int,m['GRIB_PDS_TEMPLATE_ASSEMBLED_VALUES'].split()));assert pp[23]==1 and pp[25:27]==[1,1] and np.nanmin(a)>=0
     assert h not in hourly;hourly[h]=a/25.4
    else:
     assert v in PHASE+['LAND'] and np.isin(a[np.isfinite(a)],[0,1]).all()
     if v=='LAND':assert h==3 and land is None;land=a==1
     else:assert v not in values;values[v]=a
  assert set(values)==set(PHASE)
  phase[h]=(values['CRAIN']==1,~np.isfinite(values['CRAIN'])|np.logical_or.reduce([values[v]!=0 for v in PHASE[1:]]))
 assert set(hourly)==set(range(4,10)) and land is not None
 stack=np.stack([hourly[h] for h in range(4,10)]);good=[]
 for h in range(4,10):
  rain,bad=phase[h];prev,pbad=phase[h-1]
  good.append(land&np.isfinite(hourly[h])&((hourly[h]==0)|((rain|prev)&~bad&~pbad)))
 return stack,np.array(good),latest
def ffg(k,start,X,Y):
 home=P.parent/'desk/cache'/k;info=read(P.parent/'desk'/(k+'-sources.json'));p=home/'ffg.grib2'
 assert sha(p)==info['ffg']['sha256'];d=gdal.Open(str(p));ans={};refs={}
 for i in range(1,d.RasterCount+1):
  b=d.GetRasterBand(i);m=b.GetMetadata();pp=list(map(int,m['GRIB_PDS_TEMPLATE_ASSEMBLED_VALUES'].split()));n=pp[26]
  if n not in (1,3,6):continue
  assert n not in ans and m['GRIB_ELEMENT']=='FFLDG' and m['GRIB_UNIT']=='[kg/(m^2)]' and pp[21]==pp[25]==1
  t=datetime.fromtimestamp(int(m['GRIB_REF_TIME']),timezone.utc)
  assert t<start and int(m['GRIB_VALID_TIME'])==int((t+n*H).timestamp())
  a=sample(d,b,X,Y)/25.4;a[(a<=0)|(a>50)]=np.nan;ans[n]=a;refs[n]=iso(t)
 assert set(ans)=={1,3,6}
 return ans,refs,info['ffg']['last_modified']
def observed(k,start):
 home=P.parent/'forward/raw';data=[];gt=None
 for j in range(1,25):
  with np.load(home/(k+f'-q{j:+03d}.npz')) as d:
   m=json.loads(d['meta'].item());assert utc(m['valid'])==start+j*timedelta(minutes=15) and m['product']=='RadarOnly_QPE_15M'
   if gt is None:gt=d['transform']
   assert np.array_equal(gt,d['transform']);data.append(d['mm']/25.4)
 with np.load(home/(k+'-pass2.npz')) as d:
  m=json.loads(d['meta'].item());assert utc(m['valid'])==start+6*H and m['product']=='MultiSensor_QPE_06H_Pass2' and np.array_equal(gt,d['transform'])
  p2=d['mm']/25.4
 return np.stack(data),p2,gt
def score(mask,h,r,o,g):
 count=int(mask.sum());assert count
 a,b,c,d=h[mask],r[mask],o[mask],g[mask]
 hp,rp,op=a>d,b>d,c>d
 return dict(cells=count,hrrr_mean=round(float(a.mean()),5),rrfs_mean=round(float(b.mean()),5),obs_mean=round(float(c.mean()),5),
  hrrr_mae=round(float(np.abs(a-c).mean()),5),rrfs_mae=round(float(np.abs(b-c).mean()),5),
  hrrr_bias=round(float((a-c).mean()),5),rrfs_bias=round(float((b-c).mean()),5),
  hrrr_positive=int(hp.sum()),rrfs_positive=int(rp.sum()),either_positive=int((hp|rp).sum()),both_positive=int((hp&rp).sum()),
  obs_positive=int(op.sum()),hrrr_hits=int((hp&op).sum()),rrfs_hits=int((rp&op).sum()),either_hits=int(((hp|rp)&op).sum()),both_hits=int((hp&rp&op).sum()))
def main():
 desk=read(P.parent/'desk/data.json');ready={x['shift'] for x in read(P/'fetch-status.json') if x['status']=='complete'}
 ledger=[];basin=[];clock=[];points=[];timeline=[]
 for case in read(P/'frozen.json'):
  k=case['shift_id'];start=utc(case['start_utc']);init=start-3*H
  if k not in ready:continue
  c=next(c for c in desk['cases'] if c['id']==k);sites=desk['regions'][c['city']]['sites'];assert c['start']==case['start_utc']
  obs,p2,gt=observed(k,start);ny,nx=p2.shape;x,dx,_,y,_,dy=gt
  X,Y=np.meshgrid(x+(np.arange(nx)+.5)*dx,y+(np.arange(ny)+.5)*dy)
  h,hg,hc=model(k,init,'hrrr',X,Y);r,rg,rc=model(k,init,'rrfs',X,Y);g,refs,fclk=ffg(k,start,X,Y)
  clock.append(dict(shift=k,init=iso(init),start=iso(start),hrrr_latest=iso(max(hc)),rrfs_latest=iso(max(rc)),both_archive_by_start=int(max(hc+rc)<=start),nominal_ffg=refs[6],ffg_modified=fclk,ffg_archive_by_start=int(utc(fclk)<=start)))
  w={s['id']:weights(s['geometry'],gt,(ny,nx),80) for s in sites}
  for n in (1,3,6):
   for end in range(n,7):
    off=end-n;a=h[off:end].sum(axis=0);b=r[off:end].sum(axis=0);q=obs[off*4:end*4].sum(axis=0)
    m1=hg[off:end].all(axis=0);m2=rg[off:end].all(axis=0);f=g[n];fvalid=np.isfinite(f)
    old=c['forecastGroup']['windows'][f'{n}-{end}']; # prior arithmetic reproduction
    oldcommon=m1&fvalid&np.isfinite(q)
    assert int(m1.sum())==old['qpf_cells'] and int(oldcommon.sum())==old['common_cells']
    assert int((oldcommon&(a>f)).sum())==old['positive_forecast'] and int((oldcommon&(q>f)).sum())==old['positive_radar']
    nominal=m1&m2&fvalid
    time=dict(shift=k,duration=n,end_hour=end,from_utc=iso(start+off*H),to_utc=iso(start+end*H))
    if k=='zio-20260831' and n==1:
     # Explicit report coordinate; not a basin average or the USGS rain gauge location.
     iy=int(np.floor((37.19-y)/dy));ix=int(np.floor((-113.0-x)/dx))
     include=bool(nominal[iy,ix] and np.isfinite(q[iy,ix]))
     timeline.append(dict(**time,lat=37.19,lon=-113.0,common=int(include),**{key:round(float(arr[iy,ix]),5) if include else None for key,arr in zip(['hrrr_in','rrfs_in','radar_in','ffg_in'],[a,b,q,f])}))
    for tag,o in [('radar',q)]+([('pass2',p2)] if n==6 else []):
     mask=nominal&np.isfinite(o);assert mask.any()
     ledger.append(dict(**time,reference=tag,hrrr_support=int(m1.sum()),rrfs_support=int(m2.sum()),both_nominal=int(nominal.sum()),**score(mask,a,b,o,f)))
     for site,wg in w.items():
      coverage=float(wg[mask].sum())
      row=dict(**time,reference=tag,site=site,covered_pct=round(100*coverage,4))
      if coverage>=.9:
       vals=[float(np.average(arr[mask],weights=wg[mask])) for arr in [a,b,o,f]]
       row.update({key:round(v,5) for key,v in zip(['hrrr_in','rrfs_in','obs_in','ffg_in','hrrr_surplus_in','rrfs_surplus_in','obs_minus_ffg_in'],vals+[vals[i]-vals[3] for i in range(3)])})
      else:row.update({key:None for key in ['hrrr_in','rrfs_in','obs_in','ffg_in','hrrr_surplus_in','rrfs_surplus_in','obs_minus_ffg_in']})
      basin.append(row)
     # Later report points are verification locations only; containing windows can end after occurrence.
     for report in c['reports']:
      dt=utc(report['valid'])
      if not start+off*H<dt<=start+end*H:continue
      iy=int(np.floor((float(report['lat'])-y)/dy));ix=int(np.floor((float(report['lon'])-x)/dx))
      inside=0<=ix<nx and 0<=iy<ny and bool(mask[iy,ix])
      point=dict(**time,reference=tag,report_utc=report['valid'],city=report['city'],lat=report['lat'],lon=report['lon'],bulletin=report['product'],common=int(inside))
      point.update({key:round(float(arr[iy,ix]),5) if inside else None for key,arr in zip(['hrrr_in','rrfs_in','obs_in','ffg_in'],[a,b,o,f])})
      points.append(point)
     if tag=='pass2':
      np.savez_compressed(P/(k+'-six-hour.npz'),hrrr=np.where(mask,a,np.nan),rrfs=np.where(mask,b,np.nan),observed=np.where(mask,o,np.nan),guidance=np.where(mask,f,np.nan),transform=gt,common=mask)
 write('window-comparison.csv',ledger);write('basin-comparison.csv',basin);write('clocks.csv',clock);write('report-point-review.csv',points);write('springdale-hourly.csv',timeline)
 print('rows',len(ledger),len(basin));print(clock)
if __name__=='__main__':main()
