"""Build standalone map and timeline using only the frozen Charlotte bundle. Python 3 + NumPy + Pillow."""
from pathlib import Path
import csv,gzip,json,base64,sys,io
from PIL import Image
import numpy as np
D=Path(__file__).resolve().parent;P=D.parent;sys.path.insert(0,str(P/'rain'));from replay import Radar,sec,W,E,S,N

def csvs(path):
 with (P/path).open() as f:return list(csv.DictReader(f))
def jj(path):return json.loads((P/path).read_text())
def rings(geom):return [[[[round(a,5),round(b,5)] for a,b in ring] for ring in polygon] for polygon in (geom['coordinates'] if geom['type']=='MultiPolygon' else [geom['coordinates']])]
def main():
 bas=jj('basins/basins.geojson')['features'];basins={r['site']:dict(name=r['name'].replace(', NC','').title().replace(' At ', ' at ').replace(' Nr ', ' near '),area=float(r['area_mi2']),xy=[float(r['lon']),float(r['lat'])]) for r in csvs('basins/stations.csv')}
 for b in bas:basins[b['properties']['site']]['geo']=rings(b['geometry'])
 data=dict(bounds=[W,S,E,N],basins=basins,shifts=[],masks=[],amounts=[],cols=65,rows=65);amounts=data['amounts'];raw_grids={};catalog={};masks=data['masks'];checks={};checksums={}
 def mask(v):
  raw=np.packbits(v.reshape(-1),bitorder='little').tobytes();
  if raw not in catalog:catalog[raw]=len(masks);masks.append(base64.b64encode(raw).decode())
  return catalog[raw]
 def depth_id(grid):
  # Run-length pack thousandths of one inch and 65,535=unknown. Bit masks use native (unrounded) depth.
  assert not np.isfinite(grid).any() or np.nanmax(grid)<65.534
  ar=np.where(np.isfinite(grid),np.rint(grid*1000),65535).astype('<u2').ravel();starts=np.r_[0,1+np.where(np.diff(ar)!=0)[0]];out=np.empty((len(starts),2),'<u2');out[:,0]=np.diff(np.r_[starts,len(ar)]);out[:,1]=ar[starts];raw=out.tobytes()
  if raw not in raw_grids:raw_grids[raw]=len(amounts);amounts.append(base64.b64encode(raw).decode())
  return raw_grids[raw]
 ctx=csvs('ground/context.csv');q=csvs('flow/response.csv');rain=csvs('rain/basins.csv');wr=jj('impact/warnings.geojson')['features'];reports=csvs('impact/reports.csv');counts=csvs('rain/minute-counts.csv')
 with gzip.open(P/'flow/samples.csv.gz','rt') as fh:rr=list(csv.DictReader(fh))
 for sh in csvs('cohort/shifts.csv'):
  sid=sh['shift_id'];st=sec(sh['start_utc']);rad=Radar(sid);x={};frames=[];latest=[r for r in counts if r['shift_id']==sid];assert len(latest)==360
  fc=None
  if (P/'forecast/fields'/f'{sid}.npz').exists():
   with np.load(P/'forecast/fields'/f'{sid}.npz') as ff:
    assert np.allclose(ff['lon'],rad.lon) and np.allclose(ff['lat'],rad.lat)
    su=ff['signed_surplus_in'];good=np.isfinite(su);colors=['#a8aba8','#456888','#7094b3','#a1c0d0','#d0e0e3','#f0d29c','#bc693e'];vals=np.zeros(su.shape,np.uint8);vals[good]=1+np.digitize(su[good],[-3,-2,-1,0,1]);im=Image.fromarray(vals).convert('P');im.putpalette([n for c in colors for n in bytes.fromhex(c[1:])]);buf=io.BytesIO();im.save(buf,format='PNG',optimize=True);pic='data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()
   meta=next(r for r in csvs('forecast/summary.csv') if r['shift_id']==sid);assert good.sum()==int(meta['eligible_cells']) and (su[good]>0).sum()==int(meta['positive_forecast']);fc=dict(image=pic,model=meta['model_init'],reference=meta['ffg_internal_reference'],modified=meta['ffg_archive_last_modified'],eligible=int(good.sum()),masked=int((~good).sum()),positive=int(meta['positive_forecast']),colors=colors)
  cacheGrid={}
  for minute in range(360):
   clock=st+minute*60;mm,ok,t=rad.at(clock)
   if t is None:
    assert not ok.any() and int(latest[minute]['valid_cells'])==0
    empty=mask(ok);unk=depth_id(np.full(ok.shape,np.nan));frames.append(dict(valid=None,post=None,m=[empty]*5,ok=empty,counts=[0]*5,n=0,d=[unk]*2));continue
   idx=np.flatnonzero(rad.valid_utc==t).item();post=int(rad.archive[idx]-st);valid=int(rad.valid[idx]-st);keys=['latest','age30','age60','h1','h3']
   nums=[int(np.sum(ok&mm[k])) for k in keys];assert nums==[int(latest[minute][k]) for k in keys] and np.sum(ok)==int(latest[minute]['valid_cells'])
   if (idx,tuple(np.flatnonzero(rad.archive<=clock))) not in cacheGrid:
    dep,_,v=rad.depths(clock);assert v==t;cacheGrid[(idx,tuple(np.flatnonzero(rad.archive<=clock)))]=[depth_id(dep[k]) for k in ('h1','h3')]
   depths=cacheGrid[(idx,tuple(np.flatnonzero(rad.archive<=clock)))]
   frames.append(dict(valid=valid,post=post,m=[mask(mm[k]&ok) for k in keys],ok=mask(ok),counts=nums,n=int(ok.sum()),d=depths));assert post<=minute*60
  for site in basins:
   def match(lst):return next(r for r in lst if r['site']==site and r['shift_id']==sid)
   g,f,ra=map(match,[ctx,q,rain]);o=dict(sat=float(g['nwm_sat_pct']) if g['nwm_sat_pct'] else None,cover=float(g['nwm_valid_pct']),imperv=float(g['imperv_pct']) if g['imperv_pct'] else None,model=g['analysis_valid_utc'],published=g['archive_created_utc'],flowok=f['eligible']=='1',qual=f['peak_qualifier'],edge=f['last_30min_peak']=='1',rain=float(ra['pass2_6h_in']),rainNext=float(ra['pass2_next6h_in']));assert not o['published'] or sec(o['published'])<=st
   o.update(q=[],peak=None,peakAt=None); 
   if o['flowok']:
    o['peak']=float(f['peak_increment_cfs_mi2']);o['peakAt']=f['peak_time_utc'];base=float(f['baseline_q_cfs']);area=basins[site]['area'];o['q']=[[int((sec(r['valid_utc'])-st)/60),round((float(r['q_cfs'])-base)/area,3)] for r in rr if r['shift_id']==sid and r['site']==site and r['status']=='Approved' and 0<=sec(r['valid_utc'])-st<=12*3600];assert o['q']
   x[site]=o
  wrows=[dict(event=w['properties']['event'],begin=w['properties']['begin_utc'],end=w['properties']['end_utc'],geo=rings(w['geometry'])) for w in wr if w['properties']['shift_id']==sid];rep=[dict(xy=[float(r['lon']),float(r['lat'])],valid=r['impact_valid_utc'],issue=r['bulletin_issue_utc']) for r in reports if r['shift_id']==sid];data['shifts'].append(dict(id=sid,start=sh['start_utc'],frames=frames,sites=x,w=wrows,rep=rep,fc=fc))
 # Choose a start view by added rainfall coverage alone; never use gauge response or warning outcomes.
 si,mi=max(((s,m) for s,sh in enumerate(data['shifts']) for m in range(360)), key=lambda z: data['shifts'][z[0]]['frames'][z[1]]['counts'][4]-data['shifts'][z[0]]['frames'][z[1]]['counts'][2]); initial=data['shifts'][si]; sites=[k for k in basins if initial['sites'][k]['flowok']];data['start']=[si,mi,sites[0] if sites else next(iter(basins))]
 html=(D/'template.html').read_text().replace('__DATA__',json.dumps(data,separators=(',',':'),allow_nan=False).replace('</','<\\/'));(P/'shift-review.html').write_text(html);print('Shift viewer:',len(data['shifts']),'shifts,',len(masks),'unique masks,',len(html),'bytes')
if __name__=='__main__':main()
