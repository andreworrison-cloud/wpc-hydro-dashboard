from acquire import *
from inventory import get as checked
def one(c):
 t=utc(c['start']);d=D['regions'][c['city']];station=d['station']
 q=dict(station=station,network=d['network'],year1=t.year,month1=t.month,day1=t.day,year2=(t+2*H+timedelta(days=2)).year,month2=(t+timedelta(days=2)).month,day2=(t+timedelta(days=2)).day,data='p01i',tz='Etc/UTC',format='onlycomma',latlon='yes',report_type=3,missing='M',trace='T')
 try:
  b=checked(R/(c['id']+'-asos.csv'),'https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?'+urlencode(q));print(c['id'],'asos',len(b),flush=True)
 except Exception as e:print(c['id'],'asos',repr(e),flush=True)
 # precipitation series preserved even when interval or approval does not permit comparison
 q=dict(f='json',bbox=','.join(map(str,d['query'])),parameter_code='00045',datetime=iso(t-3*H)+'/'+iso(t+7*H),limit=10000)
 try:
  b=checked(R/(c['id']+'-precip.json'),'https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/items?'+urlencode(q));j=json.loads(b);assert not any(l.get('rel')=='next'for l in j.get('links',[]));print(c['id'],'precip',len(j['features']),flush=True)
 except Exception as e:print(c['id'],'precip',repr(e),flush=True)
if __name__=='__main__':
 with ThreadPoolExecutor(4) as ex:list(ex.map(one,cases))
 for p in ('00060','00065'):
  q=dict(f='json',monitoring_location_id='USGS-09405500',parameter_code=p,datetime='2026-08-31T17:00:00Z/2026-09-01T06:00:00Z',limit=10000)
  try:
   b=checked(R/('zion-north-fork-'+p+'.json'),'https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/items?'+urlencode(q));print('Zion',p,len(json.loads(b)['features']),flush=True)
  except Exception as e:print('Zion',p,repr(e),flush=True)
