from acquire import *
if __name__=='__main__':
 c=cases[0];h=R/c['id'];start=utc(c['start']);box=','.join(map(str,c['box']));root='https://api.waterdata.usgs.gov/ogcapi/v1/collections/'
 def job(tag,collection,params):
  try:whole(h/(tag+'.json'),root+collection+'/items?'+urlencode(dict(f='json',bbox=box,limit=10000,**params)));print(tag,'ok',flush=True)
  except Exception as e:print(tag,repr(e),flush=True)
 with ThreadPoolExecutor(3) as e:
  for code in ['00045','00060']:e.submit(job,'usgs-'+code,'continuous',dict(parameter_code=code,datetime=iso(start-H)+'/'+iso(start+12*H)))
  e.submit(job,'usgs-sites','monitoring-locations',{})
