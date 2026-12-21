"""Duration-matched signed research forecast fields with explicit phase, land and clocks.
Verification: radar-only quarters for 1/3/6h, multi-sensor Pass2 for 6h.
Any archive guidance retrieved late is nominal only; no reconstructed receipts.
"""
from source import *
from collections import defaultdict
from pathlib import Path
import math,sys
sys.path.insert(0,str(O.parent/'atlas'))
from basins import weights
def read(p):return json.loads(p.read_text())
def ds_sample(ds,band,X,Y):
 gt=ds.GetGeoTransform();assert gt[2]==gt[4]==0
 x,y=Transformer.from_crs('EPSG:4326',ds.GetProjection(),always_xy=True).transform(X,Y)
 if ds.GetSpatialRef().IsGeographic() and gt[0]>=0:x=x%360
 c=np.floor((x-gt[0])/gt[1]).astype(int);r=np.floor((y-gt[3])/gt[5]).astype(int)
 c0,c1,r0,r1=int(c.min()),int(c.max()),int(r.min()),int(r.max())
 assert 0<=c0<=c1<ds.RasterXSize and 0<=r0<=r1<ds.RasterYSize
 a=band.ReadAsArray(c0,r0,c1-c0+1,r1-r0+1).astype(float)
 a[a==band.GetNoDataValue()]=np.nan
 return a[r-r0,c-c0]
def write(path,rows):
 if not rows:return
 with path.open('w')as f:
  w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def calc(row):
 k=row['shift_id'];home=O.parent/row['folder'];folder=O/'cache'/k;info=read(O/(k+'-sources.json'))
 radar=np.load(home/'raw'/(k+'-radar.npz'));mm=radar['mm'];gt=radar['transform']
 assert mm.shape[0]==26
 start=tm(row['start_utc']);ref=int(tm(info['model_init']).timestamp());assert ref==int(start.timestamp())-10800
 records=json.loads(str(radar['meta']))
 for j in range(24):assert tm(records[j]['valid'])==start+dt.timedelta(minutes=(j+1)*15)
 assert tm(records[24]['valid'])==tm(row['end_utc'])
 _,ny,nx=mm.shape;x,dx,_,y,_,dy=gt;X,Y=np.meshgrid(x+(np.arange(nx)+.5)*dx,y+(np.arange(ny)+.5)*dy)
 hourly={};phase={};dts=[]
 for h in range(3,10):
  fields=info['hrrr'][str(h)];p={}
  for v,j in fields['fields'].items():
   f=folder/f'f{h:02}_{v}.grib2';assert sha(f.read_bytes())==j['sha256']
   dts.append(j['last_modified']);ds=gdal.Open(str(f));assert ds.RasterCount==1
   b=ds.GetRasterBand(1);m=b.GetMetadata()
   assert int(m['GRIB_REF_TIME'])==ref and int(m['GRIB_VALID_TIME'])==ref+3600*h and m['GRIB_SHORT_NAME']=='0-SFC'
   a=ds_sample(ds,b,X,Y)
   if v=='APCP':
    assert m['GRIB_ELEMENT'] in ('APCP','APCP01') and m['GRIB_UNIT']=='[kg/(m^2)]' and int(m['GRIB_FORECAST_SECONDS'])==3600*(h-1)
    pp=list(map(int,m['GRIB_PDS_TEMPLATE_ASSEMBLED_VALUES'].split()))
    assert pp[23]==1 and pp[25:27]==[1,1] and np.nanmin(a)>=0
    hourly[h]=a/25.4
   else:
    assert m['GRIB_ELEMENT']==v and np.isin(a[np.isfinite(a)],[0,1]).all()
    if v=='LAND':land=a==1
    else:p[v]=a
  phase[h]=(p['CRAIN']==1,~np.isfinite(p['CRAIN'])|np.logical_or.reduce([p[v]!=0 for v in PCT[1:]]))
 latest=max(dts+[v['index']['last_modified'] for v in info['hrrr'].values()]);assert tm(latest)<start
 f=folder/'ffg.grib2';assert sha(f.read_bytes())==info['ffg']['sha256'];d=gdal.Open(str(f));ffg={};clocks={}
 for j in range(1,d.RasterCount+1):
  b=d.GetRasterBand(j);m=b.GetMetadata();pp=list(map(int,m['GRIB_PDS_TEMPLATE_ASSEMBLED_VALUES'].split()))
  hours=pp[26]
  if hours not in (1,3,6):continue
  assert hours not in ffg and m['GRIB_ELEMENT']=='FFLDG' and m['GRIB_UNIT']=='[kg/(m^2)]' and pp[21]==pp[25]==1
  valid=int(m['GRIB_VALID_TIME']);rt=int(m['GRIB_REF_TIME'])
  assert valid==rt+3600*hours and rt<int(start.timestamp())
  a=ds_sample(d,b,X,Y)/25.4;a[(a<=0)|(a>50)]=np.nan;ffg[hours]=a;clocks[hours]=z(dt.datetime.fromtimestamp(rt,UTC))
 assert set(ffg)=={1,3,6}
 sites=[r for r in read(home/'basins.json')if r['decision']=='selected' and k.startswith(r['city']+'-')]
 w={}
 for s in sites:
  g=read(home/'raw'/(s['site']+'.geojson'))['features'][0]['geometry'];w[s['site']]=weights(g,gt,(ny,nx))
 stack=np.stack([hourly[h] for h in range(4,10)])
 good=[]
 for h in range(4,10):
  rain,bad=phase[h];prev,pbad=phase[h-1]
  good.append(np.isfinite(hourly[h])&((hourly[h]==0)|((rain|prev)&~bad&~pbad)))
 good=np.array(good);out=[];basins=[];arrays={}
 for duration in (1,3,6):
  for offset in range(7-duration):
   end=offset+duration;q=stack[offset:end].sum(axis=0);obs=mm[offset*4:end*4].sum(axis=0)/25.4
   common=land&good[offset:end].all(axis=0)&np.isfinite(ffg[duration])&np.isfinite(obs)
   obs2=mm[24]/25.4 if duration==6 else np.full(q.shape,np.nan)
   common2=common&np.isfinite(obs2)
   sf=np.where(common,q-ffg[duration],np.nan);so=np.where(common,obs-ffg[duration],np.nan);s2=np.where(common2,obs2-ffg[duration],np.nan)
   tag=f'{duration}h-end{end}'
   arrays.update({tag+'-qpf':q.astype('f4'),tag+'-ffg':ffg[duration].astype('f4'),tag+'-surplus':sf.astype('f4'),tag+'-radar':np.where(common,obs,np.nan).astype('f4'),tag+'-pass2':np.where(common2,obs2,np.nan).astype('f4')})
   p=sf>0;r=so>0;p2=s2>0
   out.append(dict(shift=k,duration=duration,from_utc=z(start+dt.timedelta(hours=offset)),to_utc=z(start+dt.timedelta(hours=end)),guidance_ref=clocks[duration],guidance_age_h=(start-tm(clocks[duration])).total_seconds()/3600,guidance_archive_mtime=info['ffg']['last_modified'],guidance_archive_before_start=int(tm(info['ffg']['last_modified'])<=start),latest_hrrr=latest,domain_cells=int(common.size),land_cells=int(land.sum()),common_cells=int(common.sum()),positive_forecast=int(p.sum()),positive_observed_radar=int(r.sum()),overlap_radar=int((p&r).sum()),common_pass2=int(common2.sum()),positive_observed_pass2=int(p2.sum()),overlap_pass2=int((p&p2).sum()),max_surplus_in=round(float(np.nanmax(sf)),5)if common.any()else None))
   for s in sites:
    wg=w[s['site']];mask=common&(wg>0);cov=wg[mask].sum()
    def mean(a):return round(float(np.average(a[mask],weights=wg[mask])),5)if cov>=.9 else None
    cov2=wg[common2&(wg>0)].sum()
    basins.append(dict(shift=k,site=s['site'],duration=duration,end_utc=z(start+dt.timedelta(hours=end)),coverage=round(float(cov),5),qpf_in=mean(q),ffg_in=mean(ffg[duration]),signed_in=mean(sf),radar_in=mean(obs),pass2_in=mean(obs2)if duration==6 and cov2>=.9 and np.isfinite(obs2[mask]).all()else None,fraction_positive=mean(p*1.),fraction_obs_positive=mean(r*1.)))
 np.savez_compressed(O/(k+'-fields.npz'),transform=gt,**arrays)
 return out,basins
def main():
 out=[];basins=[];gaps=[]
 for row in read(O/'frozen.json'):
  if not (O/(row['shift_id']+'-sources.json')).exists():gaps.append(row['shift_id']);continue
  a,b=calc(row);out+=a;basins+=b
  print(row['shift_id'],len(a),len(b),flush=True)
 write(O/'window-scores.csv',out);write(O/'basin-scores.csv',basins);print('missing',gaps,flush=True)
if __name__=='__main__':main()
