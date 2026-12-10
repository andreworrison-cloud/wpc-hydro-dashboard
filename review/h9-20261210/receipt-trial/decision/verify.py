"""Operational-clock links to later outcome evidence. NO alerts; supply the evidence cutoff explicitly."""
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
from datetime import timedelta
import argparse,json
import numpy as np
from osgeo import ogr
from score import utc,iso,P,META,DOM,NAMES,compute,f,lines
def priors(clocks,at):
 c=[x for x in clocks if utc(x['at_utc'])<=at and (at-utc(x['at_utc'])).total_seconds()<=300]
 return max(c,key=lambda z:z['at_utc']) if c else None
def evidence(state,asof):
 rows={};polls=[]
 for p in sorted((state/'evidence/snapshots').glob('*/*.json')):
  snap=json.loads(p.read_text())
  if utc(snap['ended_utc'])>asof:continue
  polls.extend(snap['sources'])
  for r in snap['records']:
   if utc(r['first_seen_utc'])<=asof:
    key=(r['domain'],r['kind'],r['key'],r['version'])
    if key not in rows:rows[key]=r
 return list(rows.values()),polls
def observed(r):return r.get('first_seen_utc') # only a genuine prospective receipt may occupy this field
def available(r):return r.get('retrospective_retrieved_utc',r.get('received_utc'))
def retrospective(rows,path,asof):
 result=json.loads(Path(path).read_text())
 if result.get('retrieved_utc') and utc(result['retrieved_utc'])>asof:raise ValueError('post-shift run was not yet complete at requested verification cutoff')
 if result.get('mode')=='prospective' or not isinstance(result.get('records'),list):raise ValueError('not post-shift evidence')
 ids={(r['domain'],r['kind'],r['key'],r['version']):r for r in rows}
 extra=[]
 for r in result['records']:
  if 'first_seen_utc' in r or 'received_utc' in r:raise ValueError('post-shift input must not insert desk receipts')
  retrieval=r['retrospective_retrieved_utc']
  if utc(retrieval)>asof:raise ValueError('evidence was retrieved after verification cutoff; choose a later cutoff')
  version=r.get('version');key=(r['domain'],r['kind'],r['key'],version)
  local=ids.get(key);first=observed(local) if local else None
  if r.get('matched_prospective_first_seen_utc') and r['matched_prospective_first_seen_utc']!=first:raise ValueError('matched receipt not independently present in trial state')
  extra.append({**r,'first_seen_utc':first,'record_provenance':'post-shift reconciliation'})
 meta={k:v for k,v in result.items() if k not in ('records','sources')};meta.update(source_receipts=len(result.get('sources',[])),records=len(extra));return rows+extra,meta
def warnings(rows,polls,dom,at,lon,lat):
 poly=lambda a:ogr.CreateGeometryFromJson(json.dumps(a))
 point=ogr.Geometry(ogr.wkbPoint);point.AddPoint_2D(lon,lat)
 events={}
 # Version-level effective interval is authoritative; choose latest issue revision for an event.
 for x in rows:
  if x['domain']!=dom or x['kind']!='ffw':continue
  p=x['payload'];event=(p['wfo'],p['event'])
  if utc(p['issued_utc'])<=at and utc(p['begin_utc'])<=at<utc(p['end_utc']):
   events.setdefault(event,[]).append(x)
 def matched(known):
  hit=[]
  for group in events.values():
   cand=[x for x in group if not known or (observed(x) and utc(observed(x))<=at)]
   if not cand:continue
   cur=max(cand,key=lambda x:(x['payload']['issued_utc'],available(x)))
   if cur['payload']['action'] not in ('CAN','EXP') and poly(cur['payload']['geometry']).Intersects(point):hit.append(cur['payload']['product_id'])
  return hit
 anyret,desk=matched(False),matched(True)
 # Absence is not a claim of no warning at another desk; sources may predate any issuance.
 return dict(in_published_warning_versions=sorted(set(anyret)),in_locally_received_warning_versions=sorted(set(desk)))
def planned_slots(state,asof):
 if not (state/'runner/plan.json').is_file():return None
 # Reuse the canonical report reconciliation to prevent two cadence policies.
 spec=spec_from_file_location('h9_report_accounting',P.parent/'report/summarize.py');mod=module_from_spec(spec);spec.loader.exec_module(mod);view=mod.compute(state,asof);plan=view['plan']
 if not plan.get('evaluation_start_utc') or not plan.get('evaluation_end_utc'):raise ValueError('fixed plan lacks evaluation bounds')
 return (utc(plan['evaluation_start_utc']),utc(plan['evaluation_end_utc'])),{utc(row['slot_utc']):utc(row['decision_utc']) if row['status']=='scored' else None for row in view['slots'] if row.get('phase')=='evaluation'}
def summarize(state,asof,post=None):
 rows,polls=evidence(state,asof);clocks=[json.loads(p.read_text()) for p in sorted((state/'decision/clocks').glob('*.json'))];clocks=[c for c in clocks if utc(c['at_utc'])<=asof]
 recon=None
 scope=None;accounting=planned_slots(state,asof);eligible_slots=None
 if accounting:
  scope,eligible_slots=accounting
  exact={t for t in eligible_slots.values() if t is not None}
  clocks=[c for c in clocks if utc(c['at_utc']) in exact]
 if post:
  rows,recon=retrospective(rows,post,asof)
  if recon.get('start_utc') and recon.get('end_utc'):
   interval=(utc(recon['start_utc']),utc(recon['end_utc']));scope=(max(scope[0],interval[0]),min(scope[1],interval[1])) if scope else interval
   clocks=[c for c in clocks if scope[0]<=utc(c['at_utc'])<scope[1]]
 reports={};qs={}
 for r in sorted(rows,key=lambda x:(x['payload'].get('issued_utc') or available(x), available(x))):
  p=r['payload'];key=(r['domain'],r['key'])
  if r['kind']=='lsr' and p['event_type']=='FLASH FLOOD' and (scope is None or scope[0]<=utc(p['observed_utc'])<scope[1]):reports.setdefault(key,r) # retain earliest local version
  if r['kind']=='gauge':qs.setdefault((r['domain'],p['site']),{}).setdefault(utc(p['valid_utc']),[]).append(r)
 records=[];cache={}
 for (dom,_),r in reports.items():
  p=r['payload'];impact=utc(p['observed_utc']);m=dom.replace('-','_')
  for lag in (15,0):
   t=impact-timedelta(minutes=lag);c=priors(clocks,t)
   if eligible_slots is not None:
    owner=next((decision for slot,decision in eligible_slots.items() if slot<=t<slot+timedelta(minutes=5)),None)
    if owner is None or c is None or utc(c['at_utc'])!=owner:c=None
   if scope and not (scope[0]<=t<scope[1]):c=None
   rr=dict(domain=dom,id=p['id'],source=p['source'],remark=p['remark'],reported_occurrence_utc=p['observed_utc'],issued_utc=p['issued_utc'],first_collector_receipt_utc=observed(r),record_provenance=r.get('record_provenance','prospective'),retrospective_retrieved_utc=r.get('retrospective_retrieved_utc'),minutes_before=lag,target_utc=iso(t),desk_clock_utc=c['at_utc'] if c else None,location_xy=[p['lon'],p['lat']],**warnings(rows,polls,dom,utc(c['at_utc']) if c else t,p['lon'],p['lat']))
   if not c:rr['reason']='target before evaluation window; no in-window prospective clock' if scope and t<scope[0] else ('no eligible planned clock for target slot' if eligible_slots is not None else 'no saved desk clock in preceding 5 minutes');records.append(rr);continue
   clock=c['at_utc']
   if clock not in cache:cache[clock]=compute(state,utc(clock))
   rebuilt,maps=cache[clock];w,e,s,n=META[m]['edges_wesn'];ri=int(np.floor((n-p['lat'])/.01));ci=int(np.floor((p['lon']-w)/.01));shape=maps[m]['latest'].shape
   if not (0<=ri<shape[0] and 0<=ci<shape[1]):rr['reason']='coordinate outside native support';records.append(rr);continue
   if rebuilt['frames']!={int(i):v for i,v in c['frames'].items()}:rr['reason']='numerical inputs differ from saved desk manifest';records.append(rr);continue
   mm={k:maps[m][k][ri,ci] for k in NAMES};rr['in']={k:f(v/25.4) for k,v in mm.items()};rr['reached']={k:bool(np.round(v,5)>=lim) if np.isfinite(v) else None for (k,v),lim in zip(mm.items(),[6.35,6.35,6.35,12.7,25.4])};rr['known_by_desk_clock']=bool(observed(r) and utc(observed(r))<=utc(clock) and utc(p['issued_utc'])<=utc(clock));records.append(rr)
 hour_clocks={}
 for c in clocks:
  t=utc(c['at_utc']);h=t.replace(minute=0,second=0,microsecond=0)
  if (t-h).total_seconds()<300:hour_clocks.setdefault(h,c)
 pairs=[]
 for c in hour_clocks.values():
  at=utc(c['at_utc'])
  if at+timedelta(hours=1)>asof:continue
  for m,info in c['metros'].items():
   dom=m.replace('_','-')
   for site,b in info['basins'].items():
    source=qs.get((dom,site),{});base=[(t,rr) for t,group in source.items() for rr in group if at-timedelta(minutes=10)<=t<=at and rr['payload'].get('value') is not None and np.isfinite(rr['payload']['value']) and observed(rr) and not rr.get('record_provenance') and utc(observed(rr))<=at]
    row=dict(domain=dom,decision_utc=c['at_utc'],site=site,h1_in=b['h1']['in'],h3_in=b['h3']['in'],latest_15_in=b['latest']['in'],usable=False)
    if not base:row['reason']='baseline sample not locally known/fresh';pairs.append(row);continue
    tb,r=max(base,key=lambda z:(z[0],z[1]['first_seen_utc']));future=sorted((t,max(g,key=available)) for t,g in source.items() if at<t<=at+timedelta(hours=1))
    future=[(t,g) for t,g in future if g['payload'].get('value') is not None and np.isfinite(g['payload']['value'])]
    if not future or (at+timedelta(hours=1)-future[-1][0]).total_seconds()>600 or max((t-u).total_seconds() for (u,_),(t,_) in zip([(tb,r)]+future,future))>900:row['reason']='following observations incomplete';pairs.append(row);continue
    if any(row[k] is None for k in ('h1_in','h3_in','latest_15_in')):row['reason']='incomplete basin rainfall';pairs.append(row);continue
    basep=r['payload'];v=float(basep['value']);peak=max(float(rr['payload']['value']) for _,rr in future);area=DOM[dom]['sites'][site]['area_mi2'];labels=sorted({basep['approval'],*(z['payload']['approval'] for _,z in future)},key=str)
    row['postshift_samples_in_following_hour']=sum(bool(vv.get('record_provenance')) for _,vv in future)
    if post:
     # Verification-only recomputation may use a final independent baseline at that
     # exact time, even if its numeric value changed. Never overwrite desk baseline.
     latest=max(source[tb],key=available);bp=latest['payload'];vs=[bp,*[v['payload'] for _,v in future]]
     row['verification_all_approved']=bool(bp['value'] is not None and np.isfinite(bp['value']) and all(v['approval']=='Approved' for v in vs))
     row['verification_baseline_cfs']=bp['value'];row['verification_positive_rise_cfs_per_mi2']=round(max(0.,peak-bp['value'])/area,6) if bp['value'] is not None and np.isfinite(bp['value']) else None
    row.update(usable=True,baseline_valid_utc=iso(tb),baseline_first_seen_utc=r['first_seen_utc'],baseline_cfs=v,following_max_cfs=peak,positive_rise_cfs_per_mi2=round(max(0.,peak-v)/area,6),qualifications=labels,all_approved=all(x=='Approved' for x in labels));pairs.append(row)
 return {'mode':'postshift_outcomes_with_frozen_desk_inputs' if post else 'prospective_ledger_only','reconciliation':recon,'verification_all_approved_pairs':sum(bool(x.get('verification_all_approved')) for x in pairs) if post else None,'asof_evidence_utc':iso(asof),'clock_selection':'exact scheduled evaluation heartbeat plus saved decision' if accounting else 'unscheduled actual saved clock','actual_desk_clocks':len(clocks),'reported_locations_in_evidence':len(reports),'point_comparisons':records,'following_hour_comparisons':pairs,'usable_approved_pairs':sum(bool(x.get('all_approved')) for x in pairs),'usable_provisional_or_other_pairs':sum(bool(x.get('usable') and not x.get('all_approved')) for x in pairs),'scope':'descriptive, no flood probability or lead-time score'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--state',type=Path,required=True);p.add_argument('--as-of',required=True);p.add_argument('--out',type=Path);p.add_argument('--retrospective',type=Path,help='post-shift evidence reconciliation; never imported into prospective state');a=p.parse_args();o=summarize(a.state,utc(a.as_of));
 if a.retrospective:o['postshift_outcome_verification']=summarize(a.state,utc(a.as_of),a.retrospective)
 data=json.dumps(o,indent=1,allow_nan=False)+'\n'
 if a.out:a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(data)
 else:print(data)
