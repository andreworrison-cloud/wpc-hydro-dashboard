from pathlib import Path
from datetime import datetime,timezone,timedelta
import hashlib,json,tempfile,unittest,numpy as np
from score import utc,iso,META,DOM,compute,mean,immutable,inventory,metro
from verify import priors,warnings,summarize
class GateTest(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.rd=self.root/'radar';self.rd.mkdir();self.at=utc('2026-01-01T04:06:00Z');self.end=self.at-timedelta(minutes=6)
 def frame(self,i,val,delay=2,modifier='a',missing=0):
  valid=self.end-timedelta(minutes=15*i);p=self.rd/(str(i)+modifier+'.npz');d={}
  for m,(h,w) in [('charlotte',(65,65)),('st_louis',(50,52))]:
   a=np.full((h,w),val,dtype='f4');a.ravel()[:missing]=np.nan;d[m]=a
  np.savez_compressed(p,**d);d=hashlib.sha256(p.read_bytes()).hexdigest();ready=iso(valid+timedelta(minutes=delay));r=dict(valid_utc=iso(valid),ready_utc=ready,payload_received_utc=ready,crop_file=p.name,crop_sha256=d,payload_sha256=d)
  with (self.rd/'events.jsonl').open('a') as f:f.write(json.dumps(r)+'\n')
 def test_gates(self):
  for i in range(24):self.frame(i,0 if i<4 else 4)
  self.frame(0,20,7,'rev')
  r,mm=compute(self.root,self.at);v=r['metros']['charlotte'];self.assertEqual(v['wet_clock'],'meets');self.assertEqual(v['modes']['h3']['cells_at_mark_on_common'],4225);self.assertEqual(v['modes']['age60']['cells_at_mark_on_common'],0);self.assertFalse(r['ffg']['usable']);self.assertEqual(len(v['basin_6h_radar']['meets_0_40in']),10)
  rr,_=compute(self.root,self.at+timedelta(minutes=1));self.assertEqual(rr['metros']['charlotte']['modes']['latest']['cells_at_mark_on_common'],4225)
  at22,_=compute(self.root,self.end+timedelta(minutes=22));after,_=compute(self.root,self.end+timedelta(minutes=22,microseconds=1));self.assertEqual(at22['metros']['charlotte']['wet_clock'],'meets');self.assertEqual(after['metros']['charlotte']['wet_clock'],'unknown')
  (self.rd/'6a.npz').unlink();broken,_=compute(self.root,self.at);v=broken['metros']['charlotte'];self.assertEqual(v['wet_clock'],'unknown');self.assertEqual(v['modes']['h1']['valid_cells'],4225);self.assertEqual(v['modes']['h3']['cells_at_mark_on_common'],None);self.assertIn('6',broken['radar_file_errors'])
 def test_coverage_and_missing_file(self):
  for i in range(12):self.frame(i,0,missing=65)
  r,_=compute(self.root,self.at);v=r['metros']['charlotte'];self.assertGreater(v['common_valid']/v['footprint_cells'],.9);self.assertEqual(v['wet_clock'],'unknown');self.assertEqual(v['duration_union_count_on_common'],0)
  for i in range(12):self.frame(i,0,modifier='b',delay=3)
  r,_=compute(self.root,self.at);self.assertEqual(r['metros']['charlotte']['wet_clock'],'below');self.assertEqual(r['metros']['charlotte']['basin_6h_radar']['status'],'unknown')
 def test_decision_age_and_immutability(self):
  t=self.at;cl=[dict(at_utc=iso(t+timedelta(minutes=1))),dict(at_utc=iso(t-timedelta(minutes=5)))]
  self.assertEqual(priors(cl,t),cl[1]);self.assertIsNone(priors(cl,t+timedelta(microseconds=1)))
  f=self.root/'locked.json';immutable(f,{'a':1});immutable(f,{'a':1})
  with self.assertRaises(RuntimeError):immutable(f,{'a':2})
 def test_actual_join(self):
  from score import saved
  for i in range(12):self.frame(i,6)
  at=self.at;baseline=at-timedelta(minutes=5)
  for clock in [at,at+timedelta(minutes=15)]:
   d,_=compute(self.root,clock);immutable(saved(self.root,clock),d)
  loc={'id':'report','event_type':'FLASH FLOOD','source':'test','remark':'test report','lon':-80.85,'lat':35.16,'issued_utc':iso(at+timedelta(minutes=45)),'observed_utc':iso(at+timedelta(minutes=15))}
  def rec(kind,key,p,seen):return dict(kind=kind,key=key,domain='charlotte',payload=p,version='a',first_seen_utc=iso(seen),received_utc=iso(seen))
  g={'type':'Polygon','coordinates':[[[-81,35],[-80.6,35],[-80.6,35.4],[-81,35.4],[-81,35]]]}
  wp=dict(id='w',event=1,wfo='GSP',product_id='W1',action='NEW',geometry=g,begin_utc=iso(baseline),issued_utc=iso(baseline),end_utc=iso(at+timedelta(hours=2)))
  entries=[rec('lsr','report',loc,at+timedelta(hours=1)),rec('ffw','w',wp,at+timedelta(minutes=10))]
  asof=at+timedelta(hours=2)
  ff=self.root/'evidence/snapshots/day/test.json';ff.parent.mkdir(parents=True);ff.write_text(json.dumps(dict(ended_utc=iso(asof),sources=[],records=entries)))
  v=summarize(self.root,asof);point=v['point_comparisons'];self.assertEqual(len(point),2);self.assertEqual(point[0]['minutes_before'],15);self.assertFalse(point[0]['known_by_desk_clock']);self.assertEqual(point[0]['in_locally_received_warning_versions'],[]);self.assertEqual(point[0]['in_published_warning_versions'],['W1']);self.assertEqual(point[1]['in_locally_received_warning_versions'],['W1']);self.assertTrue(point[0]['reached']['h3'])
 def test_following_hour_provisional_never_part_of_approved(self):
  from score import saved
  t=self.end+timedelta(minutes=3)
  for i in range(12):self.frame(i,2)
  d,_=compute(self.root,t);immutable(saved(self.root,t),d)
  site=META['charlotte']['sites'][0];s=DOM['charlotte']['sites'][site]
  ev=[]
  for i in range(13):
   valid=t+timedelta(minutes=(i-1)*5+5 if i else -5)
   seen=valid+timedelta(minutes=1);pv=dict(value=100+i,approval='Provisional',site=site,valid_utc=iso(valid))
   ev.append(dict(kind='gauge',domain='charlotte',key=str(i),version='a',payload=pv,received_utc=iso(seen),first_seen_utc=iso(seen)))
  asof=t+timedelta(hours=2);ff=self.root/'evidence/snapshots/day/a.json';ff.parent.mkdir(parents=True);ff.write_text(json.dumps(dict(ended_utc=iso(asof),sources=[],records=ev)))
  result=summarize(self.root,asof);self.assertEqual(result['usable_approved_pairs'],0);self.assertEqual(result['usable_provisional_or_other_pairs'],1);rr=next(r for r in result['following_hour_comparisons'] if r.get('usable'));self.assertEqual(rr['baseline_cfs'],100);self.assertEqual(rr['following_max_cfs'],112)
  ev[0]['first_seen_utc']=iso(t+timedelta(minutes=1));ff.write_text(json.dumps(dict(ended_utc=iso(asof),sources=[],records=ev)));self.assertEqual(summarize(self.root,asof)['usable_provisional_or_other_pairs'],0)
 def test_delayed_report_and_approved_revisions(self):
  from score import saved
  t=self.end+timedelta(minutes=3)
  for i in range(12):self.frame(i,6)
  c,_=compute(self.root,t);immutable(saved(self.root,t),c);snapself=self.root/'evidence/snapshots/day/start.json';snapself.parent.mkdir(parents=True)
  site=META['charlotte']['sites'][0];tb=t-timedelta(minutes=5);key=site+'/base';seed=dict(site=site,valid_utc=iso(tb),value=100.,approval='Provisional')
  local=dict(domain='charlotte',kind='gauge',key=key,version='a',first_seen_utc=iso(t-timedelta(minutes=1)),received_utc=iso(t-timedelta(minutes=1)),payload=seed)
  snapself.write_text(json.dumps(dict(ended_utc=iso(t),sources=[],records=[local])));asof=t+timedelta(hours=3)
  def post(kind,k,v):return dict(domain='charlotte',kind=kind,key=k,version='b',retrospective_retrieved_utc=iso(asof),payload=v)
  reports=[post('gauge',key,{**seed,'value':95.,'approval':'Approved'})]+[post('gauge',site+'/'+str(i),dict(site=site,valid_utc=iso(t+timedelta(minutes=5*i)),value=100.+i,approval='Approved')) for i in range(1,13)]
  reports.append(post('lsr','rep',dict(id='rep',source='public',remark='test',event_type='FLASH FLOOD',lon=-80.85,lat=35.16,observed_utc=iso(t+timedelta(minutes=1)),issued_utc=iso(t+timedelta(hours=2)))))
  pf=self.root/'final.json';pf.write_text(json.dumps(dict(retrieved_utc=iso(asof),sources=[],records=reports)))
  orig=summarize(self.root,asof);x=summarize(self.root,asof,pf);self.assertEqual(orig['reported_locations_in_evidence'],0);self.assertEqual(x['reported_locations_in_evidence'],1);self.assertEqual(x['verification_all_approved_pairs'],1);q=next(z for z in x['following_hour_comparisons'] if z.get('usable'));self.assertEqual((q['baseline_cfs'],q['verification_baseline_cfs'],q['following_max_cfs']),(100.,95.,112.));self.assertFalse(q['all_approved']);self.assertTrue(q['verification_all_approved']);self.assertEqual(q['postshift_samples_in_following_hour'],12)
  self.assertIsNone(x['point_comparisons'][0]['desk_clock_utc']);r=x['point_comparisons'][1];self.assertFalse(r['known_by_desk_clock']);self.assertIsNone(r['first_collector_receipt_utc']);self.assertTrue(r['reached']['h3']);self.assertEqual(len(list((self.root/'decision/clocks').glob('*'))),1)
  with self.assertRaises(ValueError):summarize(self.root,t,pf)
 def test_planned_offslot_and_warmup_excluded(self):
  from score import saved
  a=self.end
  runner=self.root/'runner';runner.mkdir();plan=dict(first_slot_utc=iso(a),last_slot_utc=iso(a+timedelta(minutes=20)),evaluation_start_utc=iso(a+timedelta(minutes=5)),evaluation_end_utc=iso(a+timedelta(minutes=20)));(runner/'plan.json').write_text(json.dumps(plan));beats=[]
  for mins,out in [(0,1),(5,6),(10,15),(15,16),(15,17),(20,21)]:
   slot=a+timedelta(minutes=mins);at=a+timedelta(minutes=out);d,_=compute(self.root,at);immutable(saved(self.root,at),d);beats.append(dict(slot_utc=iso(slot),started_utc=iso(slot),decision_utc=iso(at),ended_utc=iso(at)))
  (runner/'heartbeats.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in beats));asof=a+timedelta(hours=2);pf=self.root/'r.json';ev=[]
  for mins in [1,7,10,17,21]:
   t=iso(a+timedelta(minutes=mins));ev.append(dict(domain='charlotte',kind='lsr',key=t,version='a',retrospective_retrieved_utc=iso(asof),payload=dict(id=t,source='test',remark='',event_type='FLASH FLOOD',observed_utc=t,issued_utc=t,lat=35.16,lon=-80.85)))
  pf.write_text(json.dumps(dict(start_utc=iso(a),end_utc=iso(asof),retrieved_utc=iso(asof),records=ev)));v=summarize(self.root,asof,pf)
  self.assertEqual(v['actual_desk_clocks'],1);self.assertEqual(v['reported_locations_in_evidence'],3);ons=[z for z in v['point_comparisons'] if z['minutes_before']==0];self.assertEqual([z['desk_clock_utc'] is not None for z in ons],[True,False,False]);self.assertEqual(ons[0]['desk_clock_utc'],iso(a+timedelta(minutes=6)))
if __name__=='__main__':unittest.main()
