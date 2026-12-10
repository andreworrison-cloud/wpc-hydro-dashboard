"""Supplemental, impact-selected single shift. Run separately from six-shift workload, using the pinned Charlotte crop & cues."""
import sys,csv,json,argparse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from osgeo import ogr,osr
D=Path(__file__).resolve().parent;CASE=D.parent;BUNDLE=CASE.parent
sys.path.insert(0,str(BUNDLE/'rain'));import fetch as F;import replay as R
sec=R.sec;iso=R.iso

def csvs(p):
 with p.open() as f:return list(csv.DictReader(f))
def writecsv(p,rr):
 with p.open('w',newline='') as f:w=csv.DictWriter(f,list(rr[0]));w.writeheader();w.writerows(rr)
def native_journal(row,cache):
 sid=row['shift_id'];start=sec(row['start_utc']);end=sec(row['end_utc']);assert end-start==21600;cache.mkdir(parents=True,exist_ok=True);(D/'fields').mkdir(exist_ok=True);plan=[]
 for delta in range(-195,361,15):
  t=start+delta*60;pre=F.pref(F.Q,t);key=pre+F.ut(t).strftime('%H%M%S')+'.grib2.gz';plan.append(dict(shift_id=sid,product=F.Q,key=key,valid_utc=iso(t)))
 pref=sorted({F.pref(F.Q,sec(j['valid_utc'])) for j in plan});
 with ThreadPoolExecutor(4) as pool:inv=dict(zip(pref,pool.map(F.inventory,pref)))
 for j in plan:j.update(inv[F.pref(F.Q,sec(j['valid_utc']))].get(j['key'],dict(missing=True)))
 with ThreadPoolExecutor(6) as pool:obs=list(pool.map(lambda j:F.extract(j,cache),plan))
 a=lambda j:np.full((R.NR,R.NC),np.nan,'f4') if j.get('missing') else np.load(cache/(Path(j['key']).name+'.npy'))
 np.savez_compressed(D/'fields'/f'{sid}.npz',mm=np.stack([a(j) for j in obs]),lat=np.round(R.N-(np.arange(R.NR)+.5)*.01,3),lon=np.round(R.W+(np.arange(R.NC)+.5)*.01,3),valid_utc=np.array([j['valid_utc'] for j in obs]),archive_utc=np.array([j.get('archive_utc','') for j in obs]));(D/'sources.json').write_text(json.dumps(dict(origin=F.BASE,objects=obs),indent=1)+'\n')

def main():
 p=argparse.ArgumentParser();p.add_argument('--shift',type=Path,default=CASE/'shifts.csv');p.add_argument('--reports',type=Path,default=CASE/'reports.csv');p.add_argument('--warnings',type=Path,default=CASE/'warnings.geojson');p.add_argument('--cache',type=Path,default=Path('/tmp/clt-positive-check'));p.add_argument('--fetch-only',action='store_true');p.add_argument('--fetch',action='store_true');args=p.parse_args();rows=csvs(args.shift);assert len(rows)==1;row=rows[0];sid=row['shift_id'];start=sec(row['start_utc']);
 if args.fetch_only or args.fetch:native_journal(row,args.cache)
 if args.fetch_only:return
 R.ROOT=D;rad=R.Radar(sid);from copy import copy;nom=copy(rad);nom.archive=nom.valid.copy();reports=csvs(args.reports);wp=json.loads(args.warnings.read_text())['features'];bas=json.loads((BUNDLE/'basins/basins.geojson').read_text())['features'];out=[];latency=[];keys=('latest','age30','age60','h1','h3');seen=set()
 for r in sorted(reports,key=lambda q:(q['impact_valid_utc'],q['report_id'])):
  x,y=float(r['lon']),float(r['lat']);pt=ogr.Geometry(ogr.wkbPoint);pt.AddPoint_2D(x,y);t=sec(r['impact_valid_utc']);i=int(np.floor(round((R.N-y)*100,7)));j=int(np.floor(round((x-R.W)*100,7)));assert 0<=i<R.NR and 0<=j<R.NC
  if (x,y) in seen:continue
  seen.add((x,y));inside=[b['properties']['site'] for b in bas if ogr.CreateGeometryFromJson(json.dumps(b['geometry'])).Intersects(pt)]
  for off in [0,15]:
   clock=t-off*60;cu,valid,v=rad.at(clock);dep,_ok,_v=rad.depths(clock);assert v==_v;active=[f for f in wp if sec(f['properties']['begin_utc'])<=clock<sec(f['properties']['end_utc'])];warn=[str(f['properties']['event']) for f in active if ogr.CreateGeometryFromJson(json.dumps(f['geometry'])).Intersects(pt)];nw=np.s_[max(i-1,0):min(i+2,R.NR),max(j-1,0):min(j+2,R.NC)];eligible=(rad.archive<=clock)&(rad.valid<=clock);bursts=np.where(R.qualifies_mm(rad.mm[:,i,j],6.35)&eligible)[0];ag=(clock-rad.valid[bursts[-1]])/60 if bursts.size else None
   rec=dict(shift_id=sid,report_id=r['report_id'],location=r['location'],lon=x,lat=y,impact_valid_utc=r['impact_valid_utc'],first_bulletin_utc=r['bulletin_issue_utc'],desk_utc=iso(clock),minutes_before=off,within_shift=int(clock>=start),usable=int(valid[i,j]),mapped_gauge_basins=';'.join(inside),warning_events=';'.join(warn),warning=int(bool(warn)),radar_end_utc=v or '',radar_last_archive=rad.latest(clock)[1] or '',cell_lon=rad.lon[j],cell_lat=rad.lat[i],age_since_last_burst_minutes=round(ag,2) if ag is not None else '',last_quarter_inch_burst_end_utc=rad.valid_utc[bursts[-1]] if bursts.size else '',largest_available_q15_in=round(float(rad.mm[eligible,i,j].max())/25.4,4) if eligible.any() and np.isfinite(rad.mm[eligible,i,j]).all() else '',**{k+'_inch':round(float(a[i,j]),4) if np.isfinite(a[i,j]) else '' for k,a in dep.items()},n3x3_valid=int(np.count_nonzero(valid[nw])))
   for k in keys:rec[k]=int(cu[k][i,j]) if valid[i,j] else '';rec[k+'_3x3_cells']=int(np.count_nonzero(cu[k][nw]&valid[nw]));rec[k+'_3x3_majority']=int(rec[k+'_3x3_cells']>rec['n3x3_valid']/2) if rec['n3x3_valid'] else ''
   out.append(rec)
   idx=np.flatnonzero(eligible);last=int(idx[-1]) if idx.size else None;fresh=last is not None and clock-rad.valid[last]<=22*60
   methods={'latest':[last] if last is not None else [],'age30':np.flatnonzero((rad.valid>=clock-1800)&(rad.valid<=rad.valid[last])) if last is not None else [],'age60':np.flatnonzero((rad.valid>=clock-3600)&(rad.valid<=rad.valid[last])) if last is not None else [],'h1':np.arange(last-3,last+1) if last is not None and last>=3 else [],'h3':np.arange(last-11,last+1) if last is not None and last>=11 else []}
   nominal,nom_ok,_=nom.at(clock);l=dict(report_id=r['report_id'],minutes_before=off,actual_valid_utc=rad.valid_utc[last] if last is not None else '',actual_archive_utc=rad.archive_utc[last] if last is not None else '',actual_latest_age_min=round((clock-rad.valid[last])/60,2) if last is not None else '',common_usable=int(valid[i,j]),nominal_valid_only_utc=nom.valid_utc[nom._frame(clock)] if nom._frame(clock) is not None else '');
   for k,ix in methods.items():
    independently_ok=fresh and len(ix)>0 and np.all(rad.archive[ix]<=clock) and np.all(np.isfinite(rad.mm[ix,i,j]));l[k+'_individually_usable']=int(independently_ok);l[k+'_if_individually_usable']=int(cu[k][i,j]) if independently_ok else '';l[k+'_nominal_no_latency']=int(nominal[k][i,j]) if nom_ok[i,j] else ''
   latency.append(l)
 # Match the named creek/street in the first six LSR texts to USGS site metadata, never by proximity alone.
 ids=['02146470','0214668150','0214643820','02146700','02146507','02146420'];need=['Seneca Place','Lincrest Place','Sheffield Dr','Sharon View Rd','Archdale Dr','Hillside Ave'];sites={s['site']:s for s in csvs(BUNDLE/'basins/inventory.csv')};reportdict={q['report_id']:q for q in reports};qa=[]
 for rec in out:
  k=int(rec['report_id'][-2:])-1
  if not 0<=k<len(ids):continue
  s=sites[ids[k]];assert need[k].lower() in reportdict[rec['report_id']]['description'].lower() and need[k].lower() in s['name'].lower();x,y=float(s['lon']),float(s['lat']);j=int(np.floor(round((x-R.W)*100,7)));i=int(np.floor(round((R.N-y)*100,7)));clock=sec(rec['desk_utc']);cu,good,_=rad.at(clock);amt,_,_=rad.depths(clock);p=ogr.Geometry(ogr.wkbPoint);p.AddPoint_2D(x,y);loc=dict(report_id=rec['report_id'],minutes_before=rec['minutes_before'],station=s['site'],station_name=s['name'],station_lon=x,station_lat=y,report_lon=rec['lon'],report_lat=rec['lat'],changed_cell=int(rad.lon[j]!=rec['cell_lon'] or rad.lat[i]!=rec['cell_lat']),usable=int(good[i,j]),warning=int(any(sec(f['properties']['begin_utc'])<=clock<sec(f['properties']['end_utc']) and ogr.CreateGeometryFromJson(json.dumps(f['geometry'])).Intersects(p) for f in wp)),**{n:int(cu[n][i,j]) if good[i,j] else '' for n in keys},**{n+'_inch':round(float(a[i,j]),4) if np.isfinite(a[i,j]) else '' for n,a in amt.items()});qa.append(loc)
 writecsv(D/'named-stations.csv',qa)
 writecsv(D/'point-cues.csv',out);writecsv(D/'latency-sensitivity.csv',latency)
 wpout=[]
 for minute in range(360):
  clock=start+minute*60;cu,valid,v=rad.at(clock);wpout.append(dict(utc=iso(clock),valid_cells=int(valid.sum()),**{k:int((cu[k]&valid).sum()) for k in keys}))
 writecsv(D/'minutes.csv',wpout);den=sum(r['valid_cells'] for r in wpout);summary=dict(distinct_report_locations=len(seen),availability=dict(usable_cell_minutes=den,total_cell_minutes=R.NC*R.NR*360),footprint_pct={k:round(100*sum(r[k] for r in wpout)/den,4) if den else None for k in keys},checks={})
 for off in (0,15):
  zz=[r for r in out if r['minutes_before']==off and r['within_shift'] and r['usable']];summary['checks'][str(off)]=dict(usable_locations=len(zz),**{k:sum(r[k] for r in zz) for k in (*keys,'warning')},all_reports_in_shift=sum(r['minutes_before']==off and r['within_shift'] for r in out),warned_all_in_shift=sum(r['warning'] for r in out if r['minutes_before']==off and r['within_shift']),**{k+'_3x3_majority':sum(r[k+'_3x3_majority'] for r in zz) for k in keys})
 (D/'point-summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(summary)
if __name__=='__main__':main()
