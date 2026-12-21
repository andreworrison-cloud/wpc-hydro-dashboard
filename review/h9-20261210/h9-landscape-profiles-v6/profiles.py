"""Build overlapping research profile membership; no calibrated score, no cross-type outcome pooling."""
from pathlib import Path
import json,csv,collections,math,statistics,datetime
P=Path(__file__).resolve().parent;ROOT=P.parent;O=P/'out';V=ROOT/'inputs/v5';A=V/'phase5/publish';B=V/'phase6/publish'
D=json.load(open(A/'data.json'));F=json.load(open(P/'frozen.json'));rules=F['profiles'];C={x['id']:x for x in F['cases']}
def rows(p):return list(csv.DictReader(open(p)))
def n(x):return float(x) if x is not None and x!='' and math.isfinite(float(x))else None
def dt(x):return datetime.datetime.fromisoformat(x.replace('Z','+00:00'))
def cov(v,c):return n(v) if n(c)is not None and n(c)>=90-1e-8 else None
def write(p,r):
 if not r:return
 with open(p,'w')as f:
  w=csv.DictWriter(f,list(dict.fromkeys(k for x in r for k in x)),lineterminator='\n');w.writeheader();w.writerows(r)
def tri(x,op,limit):return 'unknown'if x is None else 'matches'if op(x,limit) else 'outside'
def membership(r,ur=20,we=80,st=5,bu=25):
 import operator
 g=lambda k:n(r.get(k));u=tri(g('imperv'),operator.ge,ur);rural=tri(g('imperv'),operator.le,10);wet=tri(g('soil'),operator.ge,we);rw='outside'if 'outside' in (rural,wet)else'matches'if rural==wet=='matches'else'unknown'
 return dict(urban=u,rural_wet=rw,steep=tri(g('slope'),operator.ge,st),postfire=tri(g('sbs'),operator.ge,bu))
ground={x['site']:x for x in rows(B/'ground.csv')};case_meta={};geo={};R=[]
def addcase(c,region,box,name):
 case_meta[c['id']]=dict(id=c['id'],region=region,name=name,start=c['start'],end=c['end'],role=c.get('role',c.get('kind','research shift')),box=box,basis=c.get('basis',c.get('source','Fixed historical window')))
def geom_add(region,sid,g):geo[region+'|'+sid]=g
def peak(c,b,d):
 S=dt(c['start']);E=dt(c['end']);q=c['quarters'];vals=b['values'][str(d//15)];assert len(q)==len(vals)
 el=[]
 for t,a in zip(q,vals):
  t=dt(t['valid'])
  if S+datetime.timedelta(minutes=d)<=t<=E:
   v=cov(a[0],a[1])
   if v is not None:el.append((v,t.isoformat().replace('+00:00','Z')))
 v,t=max(el,default=(None,None));return v,t,len(el)
for c in D['cases']:
 reg=c['city'];rr=D['regions'][reg];addcase(c,reg,rr['box'],rr['name'])
 for s in rr['sites']:
  sid=s['id'];b=c['basins'].get(sid)
  if b is None:continue
  imp=cov(s.get('imperv'),s.get('impervCoverage'));sl=cov(s.get('slope'),s.get('slopeCoverage'));g=ground.get(sid)if reg=='ms'else None
  if g:imp=cov(g['imperv_pct'],g['imperv_cov']);sl=cov(g['slope_pct'],g['slope_cov'])
  soil=cov(b.get('soil'),b.get('soilCoverage'));sm=c.get('soilSource')or {};sv=sm.get('valid');sc=sm.get('created')
  if not sv or not sc or dt(sv)>=dt(c['start']) or dt(sc)>dt(c['start']):soil=None
  sev=cov(s.get('sbs'),s.get('sbsCoverage'));f=b.get('flow')or{}; status=f.get('status','none');approved=f.get('rise') if status=='approved-only response' else None
  r=dict(case=c['id'],region=reg,site=sid,name=s['name'],area=s['area'],scope='gauge basin'if sid.startswith('USGS-')else 'postfire assessment/study basin',role=case_meta[c['id']]['role'],start=c['start'],end=c['end'],imperv=imp,slope=sl,soil=soil,soil_valid=sv,soil_created=sc,sbs=sev,sbs_publication=(s.get('sbsMeta')or{}).get('published'),prior=cov(*b['prior']),pass2=cov(*b['pass2']),following=None,rise30=f.get('rise30') if approved is not None else None,rise60=approved,response_status=status,original_shift_peak_rise=f.get('rise') if status=='approved' else None,original_peak_time=f.get('peak'),provisional_rise60=f.get('provisionalRise'),sediment_m3=s.get('volume')if reg=='study'and c['id']=='eaton-20250213-study' else None,outcome_note='storm-integrated sediment; cannot assign to 6 h'if reg=='study'and c['id']=='eaton-20250213-study'else 'no sediment outcome assigned' if reg=='study' else '',source='unified v4; Gulf static from v5'if g else 'unified v4')
  for d in [15,30,60,180]:
   v,t,m=peak(c,b,d);r['peak'+str(d)]=v;r['peak'+str(d)+'_end']=t;r['count'+str(d)]=m;r['expected'+str(d)]=25-d//15
  for name,key in [('hrrr','forecastGroup'),('rrfs','rrfsGroup')]:
   w=(c.get(key)or{}).get('windows',{}).get('6-6',{});x=w.get('basins',{}).get(sid,{})
   r.update({name+'_qpf':cov(x.get('qpaired'),x.get('scoverage')),name+'_ffg':cov(x.get('ffg'),x.get('scoverage')),name+'_surplus':cov(x.get('surplus'),x.get('scoverage')),name+'_fraction':cov(x.get('fraction_positive'),x.get('scoverage')),name+'_coverage':x.get('scoverage'),name+'_archive':w.get('archive_modified',w.get('hrrr_archive_modified')),name+'_ffg_archive':w.get('guidance_modified'),name+'_ffg_receipt':w.get('guidance_receipt')})
  R.append(r);geom_add(reg,sid,s['geometry'])
# Newly acquired paired shifts.
G=json.load(open(O/'new-geometry.json'))['features'];new={ (x['case'],x['site']):x for x in rows(O/'new-basins.csv')};fore={(x['case'],x['site']):x for x in rows(O/'new-forecast.csv')if x['duration']=='6'}
for c in F['cases']:addcase(c,c['region'],c['box'],'St. Louis'if c['region']=='stl'else'Eastern Kentucky')
for f in G:geom_add(f['properties']['region'],f['properties']['id'],f['geometry'])
for (k,sid),x in new.items():
 r={z:x[z] for z in ['case','region','role','site','name','start','end','soil_valid','soil_created','response_status','peak15_end','peak30_end','peak60_end','peak180_end']}
 r.update({z:n(x.get(z))for z in ['area','imperv','soil','slope','sbs','prior','pass2','following','rise30','rise60','peak15','peak30','peak60','peak180','count15','count30','count60','count180','expected15','expected30','expected60','expected180','stage_baseline','stage_shift_peak','flow_baseline','flow_shift_peak','flow_following_peak','report_hits','rise60_pairs']})
 r.update(scope='gauge basin',source='new independent paired shift',flow_shift_time=x['flow_shift_time'],flow_following_time=x['flow_following_time'])
 z=fore.get((k,sid),{});r.update(hrrr_qpf=n(z.get('qpf')),hrrr_ffg=n(z.get('ffg')),hrrr_surplus=n(z.get('surplus')),hrrr_fraction=n(z.get('positive_fraction')),hrrr_coverage=n(z.get('nominal_cov')),hrrr_archive=z.get('archive_modified'),hrrr_ffg_archive=z.get('guidance_modified'))
 R.append(r)
# Texas v5 approved exact paired rises, separate larger descriptive.
c=next(c for c in json.load(open(V/'phase6/frozen.json'))if c['id'].startswith('kerr'));addcase(c,'kerr',c['box'],'Guadalupe, Texas')
for f in json.load(open(B/'kerr-eligible.geojson'))['features']:geom_add('kerr',f['properties']['id'],f['geometry'])
kf={x['site']:x for x in rows(B/'kerr-forecast.csv')if x['duration']=='6'}
for x in rows(B/'kerr-response.csv'):
 s=x['site'];g=ground[s];f=kf[s]
 r=dict(case=c['id'],region='kerr',site=s,name=x['name'],area=n(x['area_mi2']),scope='gauge basin'if x['cohort']=='primary'else 'larger descriptive',role='independent documented event',start=c['start'],end=c['end'],imperv=cov(g['imperv_pct'],g['imperv_cov']),slope=cov(g['slope_pct'],g['slope_cov']),soil=cov(g['nwm_soil_pct'],g['nwm_soil_cov']),soil_valid='2025-07-04T04:00:00Z',soil_created='2025-07-04T04:44:21.500Z',sbs=None,prior=n(x['prior_in']),pass2=n(x['pass2_in']),following=n(x['following_in']),rise30=n(x['peak_30m_rise_cfs_mi2']),rise60=n(x['peak_60m_rise_cfs_mi2']),response_status='approved within-shift exact-pair response',flow_baseline=n(x['00060_baseline']),flow_shift_peak=n(x['00060_shift_peak']),flow_shift_time=x['00060_shift_peak_utc'],flow_following_peak=n(x['00060_next6_peak']),source='independent forcing v5',hrrr_qpf=n(f['hrrr_nominal']),hrrr_ffg=n(f['ffg_in']),hrrr_surplus=n(f['surplus']),hrrr_coverage=n(f['nominal_cov']),hrrr_archive=f['hrrr_archive'],hrrr_ffg_archive=f['ffg_archive'])
 for d in [15,30,60,180]:r['peak'+str(d)]=n(x[f'peak_{d}m_in']);r['peak'+str(d)+'_end']=x[f'peak_{d}m_end']
 R.append(r)
# Independent fires: never treat regional event as outcome in each drainage; no new terrain/soil inferred.
fcases=json.load(open(V/'phase6/frozen.json'))+[json.load(open(V/'phase6/extension.json'))]
fg={(x['fire'],x['site']):x for x in rows(B/'fire-ground.csv')}
fire_r=collections.defaultdict(dict)
for x in rows(B/'fire-rain.csv'):fire_r[(x['case'],x['site'])][int(x['duration_min'])]=x
for reg,k in [('grizzly','grizzly-20210730'),('hermits','hermits-20220803')]:
 c=next(c for c in fcases if c['id']==k);addcase(c,reg,c['box'],{'grizzly':'Grizzly Creek','hermits':'Hermits Peak–Calf Canyon'}[reg])
 for f in json.load(open(B/(reg+'-basins.geojson')))['features']:
  s=str(f['properties']['site']);z=fg[(reg,s)];rr=fire_r[(k,s)];geom_add(reg,s,f['geometry'])
  r=dict(case=k,region=reg,site=s,name=reg.title()+' basin '+s,area=n(z['area_mi2']),scope='postfire assessment/study basin',role='independent regional postfire event',start=c['start'],end=c['end'],sbs=cov(z['moderate_high_pct'],z['coverage_pct']),sbs_publication='2020-11-13' if reg=='grizzly' else '2023-12-01',pass2=cov(rr[15]['pass2_in'],rr[15]['pass2_cov']),imperv=None,slope=None,soil=None,response_status='no verified basin impact assignment',source='independent forcing v5',outcome_note='documented regional event; no exact basin join')
  for d in [15,30,60,180]:r['peak'+str(d)]=n(rr[d]['peak_in']);r['peak'+str(d)+'_end']=rr[d]['peak_end']
  R.append(r)
for r in R:
 r.update(membership(r));r['profile_count']=sum(r[k]=='matches'for k in rules)
 r['unknown_count']=sum(r[k]=='unknown'for k in rules)
 r['scale_eligible']=r['scope']=='gauge basin'and .5<=r['area']<=200
 # Never infer unburned from an absent fire assessment.
 assert r['sbs']is not None or r['postfire']=='unknown'
 assert r['soil']is not None or r['rural_wet']!='matches'
 assert r['rise60']is None if r.get('response_status')=='approved' else True
 assert all(r.get(k) is None or 0<=r[k]<=100 for k in ['soil','imperv','sbs'])
assert len({(r['case'],r['site'])for r in R})==len(R)
write(O/'profile-rows.csv',R)
# Profile stability measured on basin-window rows (not independent). Distinct case count and overlap explicit.
S=[]
for k,vals in F['sensitivity'].items():
 if not isinstance(vals,list):continue
 name={'urban_imperv_pct':'urban','rural_wet_soil_pct':'rural_wet','steep_mean_slope_pct':'steep','postfire_moderate_high_pct':'postfire'}[k]
 for v in vals:
  m=[membership(r,**{{'urban':'ur','rural_wet':'we','steep':'st','postfire':'bu'}[name]:v})[name]for r in R]
  S.append(dict(profile=name,cutoff=v,matched=m.count('matches'),outside=m.count('outside'),unknown=m.count('unknown'),cases=len({r['case']for r,s in zip(R,m)if s=='matches'})))
write(O/'screen-sensitivity.csv',S)
# Pair comparisons restricted to new 2022 exact within-window approved response; no inference of non-events.
paired=[]
for event,control in [('stl-20220726','stl-20220719'),('ky-20220728','ky-20220721')]:
 a={r['site']:r for r in R if r['case']==event};b={r['site']:r for r in R if r['case']==control};assert a.keys()==b.keys()
 for sid,x in a.items():
  y=b[sid];z=dict(event=event,comparison=control,site=sid,name=x['name'],area=x['area'])
  for k in ['urban','rural_wet','steep','postfire','soil','imperv','slope','prior','pass2','following','peak15','peak30','peak60','peak180','rise30','rise60','hrrr_surplus']:
   z[k+'_event']=x.get(k);z[k+'_comparison']=y.get(k)
  paired.append(z)
write(O/'paired-holdout.csv',paired)
# Restrict desk cases to explicit shifted cases with support, retain all archived case rows in CSV.
keep=[c for c in case_meta if c in C or c.startswith(('kerr','grizzly','hermits','eaton','la-20261201','ms-','bal-2024','avl-20240927','tpa-2024','tuc-','pit-'))]
data=dict(cases={k:v for k,v in case_meta.items()if k in keep},rows=[r for r in R if r['case']in keep],geometry={k:v for k,v in geo.items()if k.split('|')[0]in {case_meta[c]['region']for c in keep}},states=D['states'],rules=rules)
(O/'desk-data.json').write_text(json.dumps(data,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n')
print('rows',len(R),'cases',len(case_meta),'regions',len(set(r['region']for r in R)),'geometry',len(geo),'desk',len(keep),len(data['rows']))
print('matches',{k:sum(r[k]=='matches'for r in R)for k in rules},'multi',sum(r['profile_count']>1 for r in R),'all unknown',sum(r['unknown_count']==4 for r in R))
