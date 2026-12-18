"""Extract common-support decision rows from v0.1 and separate small basin evidence."""
from pathlib import Path
import sys,json,csv,math
from collections import defaultdict
from datetime import timedelta
import numpy as np
from osgeo import gdal
P=Path(__file__).resolve().parent;ROOT=P.parent;G=ROOT/'geographic-prototype'
sys.path.insert(0,str(G));from build import utc,avg,write,digest
from verify import pick,observed
sys.path.insert(0,str(ROOT/'atlas'));from basins import weights
sys.path.insert(0,str(ROOT/'national'));from evaluate import projected,projected_weights
def read(p):return json.loads(p.read_text())
def coverage_average(a,w):
 mask=np.isfinite(a)&(w>0);c=w[mask].sum()
 return (float(np.average(a[mask],weights=w[mask])) if c>=.9 else None,float(c))
def subset(ds,g):
 from osgeo import gdal
 x,dx,_,y,_,dy=ds.GetGeoTransform();W,E,S,N=projected(g,ds.GetSpatialRef()).GetEnvelope()
 i,j=math.floor((W-x)/dx)-1,math.floor((N-y)/dy)-1
 w,h=math.ceil((E-x)/dx)-i+1,math.ceil((S-y)/dy)-j+1
 assert 0<=i<i+w<=ds.RasterXSize and 0<=j<j+h<=ds.RasterYSize
 z=gdal.GetDriverByName('MEM').Create('',w,h,1,gdal.GDT_Byte)
 z.SetProjection(ds.GetProjection());z.SetGeoTransform([x+i*dx,dx,0,y+j*dy,0,dy]);return z,(i,j,w,h)
def static(s,home):
 c=s['city'];g=s['geometry'];raw=home/'raw'
 land=gdal.Open(str(raw/(c+'-land.tif')));imp=gdal.Open(str(raw/(c+'-imperv.tif')))
 assert np.allclose(land.GetGeoTransform(),imp.GetGeoTransform(),atol=.01,rtol=0)
 z,box=subset(land,g);w=projected_weights(g,z,3);l=land.GetRasterBand(1).ReadAsArray(*box);i=imp.GetRasterBand(1).ReadAsArray(*box)
 known=np.isin(l,[11,12,21,22,23,24,31,41,42,43,52,71,81,82,90,95]);mask=known&(l!=11)
 if w[known].sum()<.9 or w[mask].sum()<.25:ip=None;ic=0.
 else:ip,ic=coverage_average(np.where(i<=100,i,np.nan),w*mask/w[mask].sum())
 with np.load(raw/(c+'-slope.npz')) as z:
  a=z['data'].astype(float);w=weights(g,z['transform'],a.shape,80);sl,sc=coverage_average(np.where(a>=0,a*100,np.nan),w)
 return dict(id=s['site'],name=s['name'],area=s['area'],point=s['point'],geometry=g,imperv=ip,impervCoverage=ic*100,slope=sl,slopeCoverage=sc*100,larger_overlap=s['larger_overlap'],overlap_fraction=s['overlap_fraction'])
def small_shift(e,sites,home):
 raw=home/'raw';k=e['id'];out={};src=read(raw/(k+'-soil.json'))
 d=gdal.Open(str(raw/(k+'-top.tif')));assert d.GetMetadata()['parent_sha256']==src['sha256'] and utc(src['valid'])==utc(e['start'])-timedelta(hours=2) and utc(src['timeCreated'])<=utc(e['start'])
 with np.load(raw/(k+'-radar.npz')) as a:
  mm=a['mm'];gt=a['transform'];assert mm.shape[0]==26
 with np.load(raw/(k+'-previous.npz')) as a:
  assert np.array_equal(a['transform'],gt);pm=a['mm']
 for s in sites:
  g=s['geometry'];z,(i,j,w,h)=subset(d,g)
  soil=d.GetRasterBand(1).ReadAsArray(i,j,w,h);soil,sc=coverage_average(np.where((soil>=0)&(soil<=1000),soil/10,np.nan),projected_weights(g,z,80))
  wg=weights(g,gt,mm.shape[1:],80)
  pr=avg(pm,wg);ps=avg(mm[24],wg)
  vals={str(n):[avg(np.sum(mm[j-n+1:j+1],axis=0),wg) if j+1>=n else [None,None] for j in range(24)] for n in (1,2,4,12)}
  out[s['id']]=dict(soil=soil,soilCoverage=sc*100,values=vals,prior=pr,pass2=ps,radar_cells=int((wg>0).sum()),radar_effective_cells=float(1/np.sum(wg**2)))
 return out
def rows_for(e,region,home,series,cohort):
 p=home/'raw'/(e['id']+'-flow.json');f=read(p);assert not any(l.get('rel')=='next' for l in f.get('links',[]))
 flows=defaultdict(list);bad=defaultdict(list)
 for a in f['features']:
  r=a['properties'];sid=r['monitoring_location_id']
  if sid not in series or r['time_series_id']!=series[sid]:continue
  assert r['parameter_code']=='00060' and r['unit_of_measure']=='ft^3/s'
  t=utc(r['time']);v=r['value']
  if r['approval_status']!='Approved' or set(r['qualifier'] or [])-{'REVISED'} or v is None or not math.isfinite(float(v)) or float(v)<0:bad[sid].append(t);continue
  flows[sid].append((t,float(v)))
 for s in flows:
  flows[s].sort();assert len({t for t,v in flows[s]})==len(flows[s])
 start=utc(e['start']);out=[];ledger=[]
 for minute in range(5,301,5):
  t=start+timedelta(minutes=minute);records=[];reason=defaultdict(int)
  for s in region:
   sid=s['id'];b=e['basins'][sid]
   x={f'rain{15*n}':pick(b,e['availability'],minute,n) for n in (1,2,4,12)}
   prior=b['prior'][0] if e['priorAvailability'] is not None and e['priorAvailability']<=minute else None
   if any(v is None for v in (*x.values(),prior)):reason['rain']+=1;continue
   if any(v is None for v in (b['soil'],s['imperv'],s['slope'])):reason['ground']+=1;continue
   if any(t-timedelta(minutes=15)<=z<=t+timedelta(hours=1) for z in bad[sid]):reason['flow']+=1;continue
   y=observed(flows[sid],t,s['area'])
   if y is None:reason['flow']+=1;continue
   records.append(dict(cohort=cohort,shift=e['id'],city=e['city'],start=e['start'],minute=minute,site=sid,area=s['area'],**x,prior=prior,soil=b['soil'],imperv=s['imperv'],slope=s['slope'],observed=y))
  out.extend(records)
  ys=[r['observed']for r in records];rankable=len(ys)>=3 and len(set(ys))>=2 and max(ys)>0
  ledger.append(dict(cohort=cohort,shift=e['id'],city=e['city'],minute=minute,n=len(ys),total=len(region),rain_missing=reason['rain'],ground_missing=reason['ground'],flow_missing=reason['flow'],rankable=int(rankable)))
 return out,ledger
def main():
 d=read(G/'data.json');new=read(P/'small-geometry.json');small=defaultdict(list);smallmeta={}
 inputs={};sr=[]
 for s in new:
  try:r=static(s,ROOT/s['home']);small[s['city']].append(r);smallmeta[s['site']]=s['series'];sr.append({k:v for k,v in r.items() if k not in ('geometry','point')})
  except Exception as er:print('static support fail',s['site'],repr(er),flush=True);sr.append(dict(id=s['site'],name=s['name'],area=s['area'],imperv=None,impervCoverage=None,slope=None,slopeCoverage=None,larger_overlap=s['larger_overlap'],overlap_fraction=s['overlap_fraction']))
 print('small static',len(sr),sum(len(x)for x in small.values()),flush=True)
 # JSON files are cross-checked by existing evidence checksums; new small inputs source hashes preserved separately.
 rows=[];ledger=[];extras=[]
 for e in d['cases']:
  home=ROOT/('upstream' if e['city'] in ('avl','tpa') else 'transfer')
  sites=d['regions'][e['city']]['sites']
  series={s['site']:s['series'] for s in read(home/'basins.json') if s['decision']=='selected' and s['city']==e['city']}
  r,l=rows_for(e,sites,home,series,'large');rows+=r;ledger+=l
  ss=small[e['city']]
  if not ss:continue
  # all small geometries must be within the existing frozen grid footprints.
  bs=small_shift(e,ss,home);ee={**e,'basins':bs}
  r,l=rows_for(ee,ss,home,smallmeta,'small');rows+=r;ledger+=l
  extras.append(dict(id=e['id'],city=e['city'],start=e['start'],availability=e['availability'],priorAvailability=e['priorAvailability'],basins=bs))
  print(e['id'],len(ss),len(r),flush=True)
 write(P/'decision-rows.csv',rows);write(P/'slot-coverage.csv',ledger)
 (P/'small-static.json').write_text(json.dumps(sr,indent=2)+'\n')
 (P/'small-data.json').write_text(json.dumps(dict(regions=small,cases=extras),separators=(',',':'),allow_nan=False)+'\n')
 print('rows',len(rows),'slots',len(ledger))
if __name__=='__main__':main()
