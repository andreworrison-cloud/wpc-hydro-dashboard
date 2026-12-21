from pathlib import Path
import sys,json,concurrent.futures,datetime,hashlib,xml.etree.ElementTree as ET
from urllib.parse import urlencode
P=Path(__file__).resolve().parent;B=P.parent;R=P/'raw'
ns={'__file__':str(B/'nowcast/acquire.py'),'__name__':'imported'}
exec((B/'nowcast/acquire.py').read_text().split('jobs.sort(')[0],ns)
a=ns['a'];a.R=R;ns['R']=R
en={'__file__':str(B/'synergy/acquire.py'),'__name__':'imported'};exec((B/'synergy/acquire.py').read_text().split("if __name__=='__main__':")[0],en);en['R']=R
utc,iso,H=ns['utc'],ns['iso'],ns['H'];C=json.load(open(P/'frozen.json'))['cases'];whole=en['whole'];stamp=en['stamp']
def inv(c):
 return whole(R/(c['region']+'-sites.json'),'https://api.waterdata.usgs.gov/ogcapi/v1/collections/monitoring-locations/items?'+urlencode(dict(f='json',bbox=','.join(map(str,c['box'])),limit=10000)),40<<20)
def hydro(c,code):
 t=utc(c['decision']);return whole(R/c['id']/(code+'.json'),'https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/items?'+urlencode(dict(f='json',bbox=','.join(map(str,c['box'])),parameter_code=code,datetime=iso(t-H)+'/'+iso(t+3*H),limit=10000)),40<<20)
def ffg(c,t):
 u=f'https://mesonet.agron.iastate.edu/archive/data/{t:%Y/%m/%d}/model/ffg/5kmffg_{t:%Y%m%d%H}.grib2'
 return whole(R/c['id']/f'ffg-{t:%Y%m%d%H}.grib2',u)
def glm_list(c):
 t=utc(c['decision']);end=t-datetime.timedelta(minutes=2);start=end-datetime.timedelta(minutes=20);sat='19'if t.year>=2025 else'16';base=f'https://noaa-goes{sat}.s3.amazonaws.com/';home=R/c['id']/'glm';home.mkdir(exist_ok=True)
 hour=start.replace(minute=0,second=0);n={'s':'http://s3.amazonaws.com/doc/2006-03-01/'};entries=[]
 b,m=whole(home/'list.xml',base+'?'+urlencode({'list-type':'2','prefix':f'GLM-L2-LCFA/{hour:%Y/%j/%H}/'}));root=ET.fromstring(b);assert root.findtext('s:IsTruncated',namespaces=n)=='false'
 for el in root.findall('s:Contents',n):
  key=el.findtext('s:Key',namespaces=n);st=stamp(key,'s');ed=stamp(key,'e');cr=stamp(key,'c');mod=utc(el.findtext('s:LastModified',namespaces=n))
  if st<end and ed>start:
   entries.append(dict(key=key,start=iso(st),end=iso(ed),created=iso(cr),modified=iso(mod),qualifies=ed<=cr<=t and ed<=mod<=t,url=base+key))
 j=dict(case=c['id'],sat=sat,start=iso(start),end=iso(end),decision=c['decision'],actual_receipt=None,entries=entries);(home/'selection.json').write_text(json.dumps(j,indent=2)+'\n')
 return j
def glm(c,e):
 home=R/c['id']/'glm';p=home/e['key'].split('/')[-1]
 if not e['qualifies']:return
 
 if p.exists():
  m=json.load(open(p.with_suffix('.nc.json')));assert hashlib.sha256(p.read_bytes()).hexdigest()==m['sha256']
 else:b,m=whole(p,e['url'],4<<20)
 assert en['dt'](m['modified'])==utc(e['modified'])
def getjob(k,n,f,args):
 try:
  res=f(*args);return {'case':k,'field':n,'status':'complete','details':res if n in ['env','abi']else None}
 except Exception as e:return {'case':k,'field':n,'status':'gap','error':repr(e)}
def make_jobs():
 jobs=[]
 for i,c in enumerate(C):
  k=c['id'];t=utc(c['decision']);home=R/k;home.mkdir(exist_ok=True);ex=dict(c,box=[c['box'][0]-.8,c['box'][1]-.8,c['box'][2]+.8,c['box'][3]+.8])
  if i%2==0:jobs.append((k,'inventory',inv,(c,)))
  for code in ['00060','00045']:jobs.append((k,code,hydro,(c,code)))
  jobs.extend([(k,'lsr',a.lsr,(c,)),(k,'env',en['hrrr'],(c,)),(k,'abi',en['satellite'],(c,))])
  for h in range(2,6):jobs.append((k,f'hrrr{h}',a.fetch_model,(c,'hrrr',h,2)))
  for j in range(8,17):jobs.append((k,f'q{j:02}',ns['radar'],(c,ex,j)))
  for h in range(1,4):jobs.append((k,f'p{h}',a.mrms,(ex,f'p{h}','MultiSensor_QPE_01H_Pass2',t+h*H)))
  syn=t.replace(hour=t.hour//6*6)
  for h in [0,6,12]:
   cyc=syn-h*H
   if t-cyc<=12*H:jobs.append((k,f'ffg-{cyc:%Y%m%d%H}',ffg,(c,cyc)))
  jobs.append((k,'glm_list',glm_list,(c,)))
 return jobs
if __name__=='__main__':
 mode=sys.argv[1];jobs=make_jobs()
 if mode=='glm':
  jobs=[]
  for c in C:
   try:
    j=glm_list(c)
    for e in j['entries']:
     if e['qualifies']:jobs.append((c['id'],e['key'].split('/')[-1],glm,(c,e)))
   except Exception as e:print(c['id'],repr(e),flush=True)
 elif mode=='core':
  jobs=[j for j in jobs if j[1]!='glm_list']
  order=lambda x:0 if x[1]in ['inventory','00060','00045','lsr']else 1 if x[1] in ['env','abi'] or x[1].startswith('hrrr')else 2
  jobs.sort(key=order)
 elif mode=='retry':
  prev=json.load(open(P/'core-acquisition.json'));bad={(j['case'],j['field'])for j in prev if j['status']=='gap' or any(x['status']=='gap' for x in j.get('details')or [])};jobs=[j for j in jobs if (j[0],j[1])in bad]
 out=[]
 with concurrent.futures.ThreadPoolExecutor(12 if mode!='glm'else 16)as e:
  for f in concurrent.futures.as_completed([e.submit(getjob,*j)for j in jobs]):
   r=f.result();out.append(r);print(r,flush=True);(P/(mode+'-acquisition.json')).write_text(json.dumps(out,indent=2)+'\n')
