from pathlib import Path
import csv,json,datetime,math,collections
P=Path(__file__).resolve().parent;O=P/'out';R=P/'raw'
def dt(x):return datetime.datetime.fromisoformat(x.replace('Z','+00:00'))
rows=list(csv.DictReader(open(O/'basins.csv')));out=[]
for c in json.load(open(P/'frozen.json'))['cases']:
 d=json.load(open(R/c['id']/'00060.json'));s=collections.defaultdict(lambda:collections.defaultdict(list))
 for f in d['features']:
  a=f['properties'];s[a['monitoring_location_id']][dt(a['time'])].append(a)
 for r in [x for x in rows if x['case']==c['id']]:
  t=dt(r['decision']);h=int(r['horizon']);time=[t+datetime.timedelta(minutes=15*i)for i in range(-4,4*h+1)];v=[s[r['site']].get(u,[])for u in time];cnt=collections.Counter(x[0]['approval_status'] if len(x)==1 else 'missing_or_duplicate'for x in v);valid=[]
  for a in v:
   try:
    x=a[0];y=float(x['value']);assert len(a)==1 and x['approval_status'] in ['Approved','Provisional']and not(set(x['qualifier']or [])-{'REVISED'})and x['unit_of_measure']=='ft^3/s'and math.isfinite(y)and y>=0;valid.append(y)
   except:valid.append(None)
  accepted=all(x is not None for x in valid);status='approved'if accepted and cnt['Approved']==len(v)else 'provisional-inclusive'if accepted else'incomplete or invalid'
  out.append(dict(case=r['case'],site=r['site'],horizon=h,expected=len(time),approved=cnt['Approved'],provisional=cnt['Provisional'],other=len(v)-cnt['Approved']-cnt['Provisional'],status=status,approved_rise=r['rise'] if status=='approved'else None,provisional_inclusive_rise=max(0,max(valid[5:])-valid[4])/float(r['area'])if status=='provisional-inclusive'else None,actual_receipt=None))
  assert (status=='approved')==bool(r['rise'])
with open(O/'flow-status.csv','w')as f:
 w=csv.DictWriter(f,list(out[0]),lineterminator='\n');w.writeheader();w.writerows(out)
print(collections.Counter(x['status']for x in out))
