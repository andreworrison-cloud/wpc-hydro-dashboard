#!/usr/bin/env python3
"""Matched 1/3/6h forecast accumulations and frozen issue-time FFG context.
No contemporaneous future FFG implied. Uses same basin quadrature as bridge.py."""
import sys,json,csv,math,hashlib
from pathlib import Path
from datetime import datetime,timezone
from osgeo import gdal,ogr,osr
import numpy as np
gdal.UseExceptions()
P=Path(sys.argv[1]);O=Path(sys.argv[2])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def srs(i):
 a=osr.SpatialReference();a.ImportFromEPSG(i);a.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);return a
A=srs(5070);W=srs(4326);wa=osr.CoordinateTransformation(W,A);aw=osr.CoordinateTransformation(A,W)
brows=list(csv.DictReader(open(O/'basin_bridge.csv')))
G={f['properties']['key']:ogr.CreateGeometryFromJson(json.dumps(f['geometry'])) for f in json.load(open(O/'basins.geojson'))['features']}
allcoords=[]; segments={};pos=0
for b in brows:
 k=b['key']
 if b['status']!='paired D2 common coverage':continue
 q=G[k];q.Transform(wa);step=250;x,X,y,Y=q.GetEnvelope();x=math.floor(x/step)*step;Y=math.ceil(Y/step)*step
 nx=math.ceil((X-x)/step);ny=math.ceil((Y-y)/step)
 mem=gdal.GetDriverByName('MEM').Create('',nx,ny,1,gdal.GDT_Byte);mem.SetGeoTransform((x,step,0,Y,0,-step));mem.SetProjection(A.ExportToWkt())
 src=ogr.GetDriverByName('Memory').CreateDataSource('');ly=src.CreateLayer('p',A,geom_type=ogr.wkbUnknown);f=ogr.Feature(ly.GetLayerDefn());f.SetGeometry(q);ly.CreateFeature(f);gdal.RasterizeLayer(mem,[1],ly,burn_values=[1])
 yy,xx=np.where(mem.ReadAsArray()==1);coords=np.column_stack([x+(xx+.5)*step,Y-(yy+.5)*step])
 assert len(coords)==int(b['quadrature_count'])
 ll=np.array(aw.TransformPoints(coords.tolist()))[:,:2];allcoords.append(ll);segments[k]=slice(pos,pos+len(ll));pos+=len(ll)
ll=np.concatenate(allcoords)
def sample(ds,band):
 pr=osr.SpatialReference();pr.ImportFromWkt(ds.GetProjection());pr.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
 tr=osr.CoordinateTransformation(W,pr);xy=np.array(tr.TransformPoints(ll.tolist()))[:,:2]
 g=ds.GetGeoTransform();assert g[2]==g[4]==0
 xx=np.floor((xy[:,0]-g[0])/g[1]).astype(int);yy=np.floor((xy[:,1]-g[3])/g[5]).astype(int)
 a=band.ReadAsArray();nd=band.GetNoDataValue();ok=(xx>=0)&(xx<a.shape[1])&(yy>=0)&(yy<a.shape[0])
 v=np.full(len(ll),np.nan);v[ok]=a[yy[ok],xx[ok]]
 if nd is not None:v[v==nd]=np.nan
 v[(v<0)|(v>1000)]=np.nan
 return v/25.4
ffg_rec=json.load(open(O/'ffg_receipts.json'))
ffg={}; qpf={}; verified=[]
rr=json.load(open(P/'qpf/receipts.json')) if (P/'qpf/receipts.json').exists() else []
for m in ('hrrr','rrfs'):
 p=P/f'ffg_{m}.grib2';req=ffg_rec[m]['metadata']['last_attempt']['source_request'];assert sha(p)==req['sha256']
 ds=gdal.Open(str(p));assert ds.RasterCount==3
 ffg[m]={}
 for i,h in enumerate((1,3,6),1):
  band=ds.GetRasterBand(i);meta=band.GetMetadata();assert meta['GRIB_ELEMENT']=='FFLDG' and meta['GRIB_UNIT']=='[kg/(m^2)]'
  assert int(meta['GRIB_VALID_TIME'])-int(meta['GRIB_REF_TIME'])==h*3600
  ffg[m][h]=sample(ds,band)
  verified.append({'model':m,'type':'FFG','duration_h':h,'file_sha256':sha(p),'nominal_ref_utc':datetime.fromtimestamp(int(meta['GRIB_REF_TIME']),timezone.utc).isoformat(),'nominal_end_utc':datetime.fromtimestamp(int(meta['GRIB_VALID_TIME']),timezone.utc).isoformat(),'original_retrieved_at':req['retrieved_at']})
 recs=[r for r in rr if r['model']==m and r['status']=='verified original indexed range']
 if sorted(r['lead'] for r in recs)!=list(range(25,49)):continue
 a=[]
 for r in sorted(recs,key=lambda r:r['lead']):
  p=P/'qpf'/r['file'];assert sha(p)==r['sha256']
  ds=gdal.Open(str(p));assert ds.RasterCount==1
  band=ds.GetRasterBand(1);meta=band.GetMetadata()
  assert meta['GRIB_ELEMENT']=='APCP01' and meta['GRIB_UNIT']=='[kg/(m^2)]'
  ref=int(meta['GRIB_REF_TIME']);vtime=int(meta['GRIB_VALID_TIME'])
  assert ref==int(datetime.fromisoformat('2026-12-21T12:00:00+00:00').timestamp()) and vtime==ref+r['lead']*3600
  a.append(sample(ds,band))
 qpf[m]=np.stack(a)
rows=[]; hourly=[]
for key,sl in segments.items():
 common=np.ones(sl.stop-sl.start,dtype=bool)
 for m in ffg:
  for h in ffg[m]:common &= np.isfinite(ffg[m][h][sl])
  if m in qpf:common &= np.isfinite(qpf[m][:,sl]).all(axis=0)
 coverage=float(common.mean())
 for m in ffg:
  for h in (1,3,6):
   f=ffg[m][h][sl]
   row={'basin':key,'model':m,'duration_h':h,'common_coverage':coverage,'ffg_issue_time_mean_in':None,'qpf_peak_basin_mean_in':None,'qpf_peak_basin_end_utc':None,'qpf_at_peak_minus_frozen_ffg_in':None,'fraction_basin_grid_exceed_at_peak':None,'max_instantaneous_area_exceed_fraction':None,'fraction_any_time_exceed':None,'qpf_24h_basin_mean_in':None,'comparison_status':'insufficient common coverage'}
   if coverage>=.9:
    row['ffg_issue_time_mean_in']=float(f[common].mean())
    row['comparison_status']='FFG context only; QPF incomplete'
    if m in qpf:
     a=qpf[m][:,sl][:,common]; rolls=np.stack([a[i:i+h].sum(0) for i in range(25-h)])
     means=rolls.mean(1);i=int(means.argmax());peak=means[i]
     exc=rolls>f[common]
     if h==1:
      for j,rain in enumerate(a.mean(1)):hourly.append({'basin':key,'model':m,'lead':25+j,'valid_end_utc':datetime.fromtimestamp(1797854400+(25+j)*3600,timezone.utc).isoformat(),'hourly_basin_mean_in':float(rain),'common_coverage':coverage})
     row.update(max_instantaneous_area_exceed_fraction=float(exc.mean(1).max()),fraction_any_time_exceed=float(exc.any(0).mean()),qpf_peak_basin_mean_in=float(peak),qpf_peak_basin_end_utc=datetime.fromtimestamp(1797854400+(24+i+h)*3600,timezone.utc).isoformat(),qpf_at_peak_minus_frozen_ffg_in=float(peak-f[common].mean()),fraction_basin_grid_exceed_at_peak=float((rolls[i]>f[common]).mean()),qpf_24h_basin_mean_in=float(a.sum(0).mean()),comparison_status='duration-matched forecast vs frozen initial FFG; not future FFG exceedance')
   rows.append(row)
with (O/'qpf_ffg_basin.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
if hourly:
 with (O/'qpf_basin_hourly.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,list(hourly[0]));w.writeheader();w.writerows(hourly)
(O/'qpf_ffg_numeric_receipts.json').write_text(json.dumps({'ffg':verified,'qpf':rr,'complete_models':list(qpf),'common_coverage_min':min(r['common_coverage'] for r in rows),'rows':len(rows)},indent=2)+'\n')
print('verified complete models',list(qpf),'rows',len(rows),'minimum common coverage',min(r['common_coverage'] for r in rows))
