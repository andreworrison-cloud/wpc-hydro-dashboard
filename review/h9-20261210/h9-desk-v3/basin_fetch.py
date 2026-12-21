from acquire import *
if __name__=='__main__':
 h=R/'la-20261201';sites=json.loads((h/'usgs-sites.json').read_text())['features'];ids={f['properties']['monitoring_location_id'] for f in json.loads((h/'usgs-00060.json').read_text())['features']}
 # All active discharge sites <=200 mi², with outcome-independent area screen. Dam sites recorded but never interpreted as unregulated.
 select=[f for f in sites if f['id'] in ids and 0.5<=float(f['properties']['drainage_area'] or 0)<=200];(P/'publish/la-basin-inventory.json').write_text(json.dumps([{'id':f['id'],'name':f['properties']['monitoring_location_name'],'area':f['properties']['drainage_area'],'point':f['geometry']['coordinates']} for f in select],indent=2)+'\n')
 def one(f):
  k=f['id'];u='https://api.water.usgs.gov/nldi/linked-data/nwissite/'+k+'/basin?simplified=false'
  try:whole(h/(k+'.geojson'),u);print(k,'ok',flush=True)
  except Exception as e:print(k,repr(e),flush=True)
 with ThreadPoolExecutor(5) as e:list(e.map(one,select))
