"""Recompute forecast-only and nominal FFG support without any future QPE dependency.
Reuse frozen HRRR/FFG range bytes and independent MRMS grids; archived times never receipts.
"""
from pathlib import Path
import sys,csv,json,math
from datetime import timedelta
import numpy as np
from osgeo import gdal
from PIL import Image
import base64,io
P=Path(__file__).resolve().parent;ROOT=P.parent
sys.path.insert(0,str(ROOT/'surplus-windows'))
from source import tm,z,sha,PCT
from analyze import ds_sample
sys.path.insert(0,str(ROOT/'atlas'));from basins import weights

QCUT=[.001,.10,.25,.5,1,2,3,4,6];QCOL=['#f7f5ea','#cce9df','#92d4b8','#53bd9a','#167f9b','#2469a7','#785aa8','#973b84','#6f2252','#311d40']
SCUT=[-4,-2,-1,-.5,-.01,.01,.5,1,2,4];SCOL=['#143962','#285b9b','#6ba4cf','#b1d4e8','#e3edf0','#f8f7ef','#fee2b1','#ffc16e','#df783e','#b63c37','#782e4a']
def png(a,cuts,colors):
 rgb=np.array([[int(c[i:i+2],16) for i in (1,3,5)]+[255] for c in colors],dtype='uint8')
 idx=np.searchsorted(cuts,np.nan_to_num(a,nan=0.),side='right')
 out=rgb[idx];out[~np.isfinite(a)]=[0,0,0,0]
 b=io.BytesIO();Image.fromarray(out,'RGBA').save(b,format='PNG',optimize=True)
 return 'data:image/png;base64,'+base64.b64encode(b.getvalue()).decode()
def read(p):return json.loads(p.read_text())
def rowmean(a,w,mask=None):
 valid=np.isfinite(a)&(w>0)
 if mask is not None:valid&=mask
 cov=float(w[valid].sum())
 return [round(float(np.average(a[valid],weights=w[valid])),5) if cov>=.9-1e-8 else None,round(cov*100,3)]
def one(c,sites,home,info,gt,radarq,pass2):
 start=tm(c['start']);init=tm(info['model_init']);assert init==start-timedelta(hours=3)
 ny,nx=pass2.shape; x,dx,_,y,_,dy=gt;X,Y=np.meshgrid(x+(np.arange(nx)+.5)*dx,y+(np.arange(ny)+.5)*dy)
 hourly={};phase={};byclock={}
 for h in range(3,10):
  fields=info['hrrr'][str(h)];p={};clocks=[fields['index']['last_modified']]
  for v,j in fields['fields'].items():
   f=home/f'f{h:02}_{v}.grib2';assert sha(f.read_bytes())==j['sha256']
   clocks.append(j['last_modified']);ds=gdal.Open(str(f));assert ds.RasterCount==1
   b=ds.GetRasterBand(1);m=b.GetMetadata()
   assert int(m['GRIB_REF_TIME'])==int(init.timestamp()) and int(m['GRIB_VALID_TIME'])==int((init+timedelta(hours=h)).timestamp()) and m['GRIB_SHORT_NAME']=='0-SFC'
   a=ds_sample(ds,b,X,Y)
   if v=='APCP':
    assert m['GRIB_ELEMENT'] in ('APCP','APCP01') and m['GRIB_UNIT']=='[kg/(m^2)]' and int(m['GRIB_FORECAST_SECONDS'])==3600*(h-1)
    pp=list(map(int,m['GRIB_PDS_TEMPLATE_ASSEMBLED_VALUES'].split()));assert pp[23]==1 and pp[25:27]==[1,1] and np.nanmin(a)>=0
    hourly[h]=a/25.4
   else:
    assert m['GRIB_ELEMENT']==v and np.isin(a[np.isfinite(a)],[0,1]).all()
    if v=='LAND':land=a==1
    else:p[v]=a
  byclock[h]=max(clocks)
  phase[h]=(p['CRAIN']==1,~np.isfinite(p['CRAIN'])|np.logical_or.reduce([p[v]!=0 for v in PCT[1:]]))
 f=home/'ffg.grib2';assert sha(f.read_bytes())==info['ffg']['sha256'];d=gdal.Open(str(f));ffg={};ref={}
 for j in range(1,d.RasterCount+1):
  b=d.GetRasterBand(j);m=b.GetMetadata();pp=list(map(int,m['GRIB_PDS_TEMPLATE_ASSEMBLED_VALUES'].split()));h=pp[26]
  if h not in (1,3,6):continue
  assert h not in ffg and m['GRIB_ELEMENT']=='FFLDG' and m['GRIB_UNIT']=='[kg/(m^2)]' and pp[21]==pp[25]==1
  assert int(m['GRIB_VALID_TIME'])==int(m['GRIB_REF_TIME'])+3600*h
  ref[h]=z(__import__('datetime').datetime.fromtimestamp(int(m['GRIB_REF_TIME']),start.tzinfo))
  assert tm(ref[h])<start
  a=ds_sample(d,b,X,Y)/25.4;a[(a<=0)|(a>50)]=np.nan;ffg[h]=a
 assert set(ffg)=={1,3,6}
 good=[];stack=np.stack([hourly[h] for h in range(4,10)])
 for h in range(4,10):
  rain,bad=phase[h];prev,pbad=phase[h-1]
  good.append(np.isfinite(hourly[h])&((hourly[h]==0)|((rain|prev)&~bad&~pbad)))
 good=np.array(good);w={s['id']:weights(s['geometry'],gt,(ny,nx),80)for s in sites};out={};ledger=[]
 for n in (1,3,6):
  for end in range(n,7):
   off=end-n;tag=f'{n}-{end}';q=stack[off:end].sum(axis=0);pub=max(byclock[h]for h in range(3+off,4+end))
   pub=max(pub,byclock[3]);ok=land&good[off:end].all(axis=0)
   q=np.where(ok,q,np.nan);shared=ok&np.isfinite(ffg[n]);s=np.where(shared,q-ffg[n],np.nan)
   obs=radarq[off*4:end*4].sum(axis=0)/25.4
   common=shared&np.isfinite(obs);pass_common=shared&np.isfinite(pass2) if n==6 else np.zeros_like(shared)
   p=common&(s>0);o=common&(obs>ffg[n]);p2=pass_common&(pass2/25.4>ffg[n])
   record=dict(shift=c['id'],duration=n,end=end,from_utc=z(start+timedelta(hours=off)),to_utc=z(start+timedelta(hours=end)),hrrr_init=z(init),hrrr_archive_modified=pub,qpf_available_start=int(tm(pub)<=start),guidance_ref=ref[n],guidance_modified=info['ffg']['last_modified'],qpf_cells=int(ok.sum()),nominal_cells=int(shared.sum()),common_cells=int(common.sum()),positive_forecast=int(p.sum()),positive_radar=int(o.sum()),overlap=int((p&o).sum()),pass2_common=int(pass_common.sum()),pass2_positive=int(p2.sum()),pass2_overlap=int((p2&(s>0)).sum()),qpf_max=round(float(np.nanmax(q)),4)if ok.any()else None)
   ledger.append(record)
   basin={}
   for sid,wg in w.items():
    qmean,qcov=rowmean(q,wg);smean,scov=rowmean(s,wg);fmean,_=rowmean(ffg[n],wg,shared);qpaired,_=rowmean(q,wg,shared)
    if smean is not None:assert abs(qpaired-fmean-smean)<.000025
    frac,_=rowmean((s>0).astype(float),wg,shared)
    observed,ocov=rowmean(obs,wg,common);obsffg,_=rowmean(ffg[n],wg,common)
    # Point and basin metrics use explicit support. Later observation cannot change forecast-only or nominal values.
    basin[sid]=dict(qpf=qmean,qcoverage=qcov,qpaired=qpaired,ffg=fmean,surplus=smean,scoverage=scov,fraction_positive=frac,radar_review=observed,radar_review_coverage=ocov,radar_ref=obsffg)
   out[tag]=dict(**record,qimage=png(q,QCUT,QCOL),simage=png(s,SCUT,SCOL),basins=basin)
 return dict(grid=[float(x) for x in gt],shape=[ny,nx],windows=out),ledger
