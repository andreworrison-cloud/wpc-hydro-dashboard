"""UTC desk selection from the first *locally validated* copies. No download and no alerts."""
from pathlib import Path
from datetime import datetime,timezone,timedelta
from importlib.util import spec_from_file_location,module_from_spec
import argparse,hashlib,json,os,tempfile
import numpy as np
P=Path(__file__).resolve().parent
META=json.loads((P/'weights.json').read_text()); DOM=json.loads((P.parent/'evidence/domains.json').read_text())
NAMES=('latest','age30','age60','h1','h3')
def utc(at):
 if isinstance(at,str):
  at=datetime.fromisoformat(at.replace('Z','+00:00'))
 if not isinstance(at,datetime) or at.tzinfo is None:raise ValueError('timezone-aware UTC clock required')
 return at.astimezone(timezone.utc)
def iso(at):return utc(at).isoformat(timespec='microseconds').replace('+00:00','Z')
def saved(state,at):return state/'decision/clocks'/utc(at).strftime('%Y%m%dT%H%M%S%fZ.json')
def adapter(name):
 spec=spec_from_file_location('prospective_'+name,P.parent/name/'observe.py');m=module_from_spec(spec);spec.loader.exec_module(m);return m
def lines(p):return [json.loads(s) for s in p.read_text().splitlines() if s.strip()] if p.exists() else []
def f(v):return round(float(v),6) if np.isfinite(v) else None
def immutable(file,payload):
 file.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.NamedTemporaryFile(dir=file.parent,mode='w',delete=False) as o:
  json.dump(payload,o,sort_keys=True,separators=(',',':'),allow_nan=False);o.write('\n');o.flush();os.fsync(o.fileno());tmp=o.name
 try:os.link(tmp,file)
 except FileExistsError:
  if json.loads(file.read_text())!=json.loads(json.dumps(payload,allow_nan=False)):raise RuntimeError('refusing to replace saved decision: '+str(file))
 finally:os.unlink(tmp)
def inventory(state,at):
 hist={}
 for r in sorted(lines(state/'radar/events.jsonl'),key=lambda x:utc(x['ready_utc'])):
  v=utc(r['valid_utc']);rt=utc(r['ready_utc'])
  if v<=at and rt<=at and v>=at-timedelta(hours=7):
   if utc(r['payload_received_utc'])>rt or v.minute%15 or v.second or v.microsecond:raise ValueError('unacceptable event clocks')
   hist[v]=r
 return hist
def load_grids(base,hist,end,age):
 grid={};errors={};used={}
 if end is None or age>22*60:return grid,errors,used
 for i in range(24):
  t=end-timedelta(minutes=i*15);r=hist.get(t)
  if not r:continue
  p=base/r['crop_file']
  try:
   if hashlib.sha256(p.read_bytes()).hexdigest()!=r['crop_sha256']:raise ValueError('invalid crop hash')
   with np.load(p,allow_pickle=False) as z:
    tmp={m:z[m].astype('f8') for m in META}
   for m,ar in tmp.items():
    w,e,s,n=META[m]['edges_wesn']
    if ar.shape!=(round((n-s)*100),round((e-w)*100)) or np.any(ar[np.isfinite(ar)]<0):raise ValueError('invalid crop shape/values')
   grid[i]=tmp;used[i]={'valid_utc':r['valid_utc'],'ready_utc':r['ready_utc'],'payload_sha256':r['payload_sha256'],'crop_sha256':r['crop_sha256']}
  except (OSError,ValueError,KeyError,EOFError) as err:errors[str(i)]=str(err)
 return grid,errors,used
def masks(grid,m,at,end,shape):
 nan=np.full(shape,np.nan);a={i:x[m] for i,x in grid.items()}
 def stack(ix,mode):
  return (np.sum if mode=='sum' else np.max)([a[i] for i in ix],axis=0) if ix and all(i in a for i in ix) else nan.copy()
 indices=lambda n:[i for i in range(12) if end is not None and at-timedelta(minutes=n)<=end-timedelta(minutes=i*15)<=at]
 fields={k:stack(list(range(n)),'sum') for k,n in [('latest',1),('h1',4),('h3',12),('h6',24)]}
 for k,n in [('age30',30),('age60',60)]:fields[k]=stack(indices(n),'max')
 return fields
def qmask(a,mark):return np.isfinite(a)&(np.round(a,5)>=mark)
def mean(a,w):
 valid=np.isfinite(a);wt=float(w[valid].sum()/w.sum())
 return {'valid_area_fraction':round(wt,6),'in':f(np.sum(a[valid]*w[valid])/w[valid].sum()/25.4) if wt>=.90 else None}
def metro(mm,m):
 w,e,s,n=META[m]['edges_wesn']
 # Metric counts native cells; add area weighting only within the gauged basin geometries.
 marks=dict(latest=6.35,age30=6.35,age60=6.35,h1=12.7,h3=25.4)
 masks={k:qmask(mm[k],v) for k,v in marks.items()};valid=np.logical_and.reduce([np.isfinite(mm[k]) for k in NAMES]);nvalid=int(valid.sum());total=valid.size
 h=int(((masks['h1']|masks['h3'])&valid).sum());nmiss=total-nvalid
 status='unknown' if nvalid<.9*total else ('meets' if h>=.01*total else ('below' if h+nmiss<.01*total else 'unknown'))
 modes={k:dict(valid_cells=int(np.isfinite(mm[k]).sum()),cells_at_mark_on_valid=int(masks[k].sum()) if np.isfinite(mm[k]).any() else None,cells_at_mark_on_common=int((masks[k]&valid).sum()) if nvalid else None,max_in=f(np.nanmax(mm[k])/25.4) if np.isfinite(mm[k]).any() else None) for k in NAMES}
 sites=DOM[m.replace('_','-')]['sites'];b={}
 with np.load(P/'weights.npz',allow_pickle=False) as weights:
  for site in META[m]['sites']:
   wg=weights[site].astype('f8');b[site]={k:mean(mm[k],wg) for k in ('latest','h1','h3','h6')}
   lon,phi=sites[site]['lon'],sites[site]['lat'];ri=int((n-phi)/.01);ci=int((lon-w)/.01);b[site]['outlet_cell_in']={k:f(mm[k][ri,ci]/25.4) for k in NAMES}
 q6=[v['h6']['in'] for v in b.values() if v['h6']['in'] is not None]
 # Rain input here is unadjusted radar, unlike the historical Pass 2 selection.
 basin6={'eligible_basins':len(q6),'meets_0_40in':[site for site,v in b.items() if v['h6']['in'] is not None and v['h6']['in']>=.4],
        'status':'unknown' if len(q6)<8 else ('meets' if max(q6)>=.4 else ('below' if len(q6)==len(sites) else 'unknown'))}
 return dict(footprint_cells=total,common_valid=nvalid,common_unknown=nmiss,modes=modes,wet_clock=status,duration_union_count_on_common=h if nvalid else None,duration_outside_age60_count_on_common=int(((masks['h1']|masks['h3'])&~masks['age60']&valid).sum()) if nvalid else None,basin_6h_radar=basin6,basins=b)
def compute(state,at):
 hist=inventory(state,at);end=max(hist,default=None);age=(at-end).total_seconds() if end is not None else None;grids,errs,used=load_grids(state/'radar',hist,end,age)
 o=dict(schema=1,at_utc=iso(at),latest_valid_utc=iso(end) if end else None,latest_age_sec=age,latest_ready_utc=hist[end]['ready_utc'] if end else None,radar_file_errors=errs,frames=used,metros={})
 outputs={}
 for m,meta in META.items():
  w,e,s,n=meta['edges_wesn'];shape=(round((n-s)*100),round((e-w)*100));mm=masks(grids,m,at,end,shape);outputs[m]=mm;o['metros'][m]=metro(mm,m)
 try:
  fs=adapter('ffg').asof(state,at)
  o['ffg']={k:fs.get(k) for k in ('status','usable','domain_usable','snapshot_utc','reference_utc','first_received_utc','first_validated_utc','expires_utc','version_sha256','last_poll_status','last_poll_finished_utc','reason','crops')}
 except (OSError,ValueError,KeyError) as ex:o['ffg']={'status':'unknown','usable':False,'reason':str(ex)}
 return o,outputs
def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--state',required=True,type=Path);parser.add_argument('--at',required=True);parser.add_argument('--maps',type=Path,help='export continuous numerical maps at this instant, inches, NaN=unknown');parser.add_argument('--query-only',action='store_true',help='offline verification; never insert a missed desk clock');args=parser.parse_args()
 at=utc(args.at)
 if at>datetime.now(timezone.utc):parser.error('decision clock cannot be in the future')
 p=saved(args.state,at)
 if p.exists() and not args.maps:
  out=json.loads(p.read_text())
 else:
  out,maps=compute(args.state,at)
  if args.maps:args.maps.parent.mkdir(parents=True,exist_ok=True);np.savez_compressed(args.maps,**{m+'_'+k:v/25.4 for m,views in maps.items() for k,v in views.items()})
  if not args.query_only:
   if (datetime.now(timezone.utc)-at).total_seconds()>120:parser.error('past cutoff: offline only; use --query-only')
   immutable(p,out)
 print(json.dumps({'at_utc':out['at_utc'],'ffg':{k:out['ffg'].get(k) for k in ('usable','status','snapshot_utc')},'latest_age_sec':out['latest_age_sec'],'metros':{m:{k:v[k] for k in ('wet_clock','duration_union_count_on_common','common_valid','footprint_cells','basin_6h_radar')} for m,v in out['metros'].items()}},separators=(',',':')))
if __name__=='__main__':main()
