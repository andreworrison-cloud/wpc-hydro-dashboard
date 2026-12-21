from pathlib import Path
import json,hashlib,concurrent.futures
from pyproj import Geod
from osgeo import ogr,osr
from urllib.parse import urlencode
P=Path(__file__).resolve().parent;R=P/'raw';B=P.parent
a={'__file__':str(P/'acquire.py'),'__name__':'imported'};exec((P/'acquire.py').read_text().rsplit("if __name__=='__main__':",1)[0],a)
whole=a['whole'];C=a['C'];g=Geod(ellps='WGS84')
def read(p):
 m=json.load(open(p.with_suffix(p.suffix+'.json')));assert hashlib.sha256(p.read_bytes()).hexdigest()==m['sha256'];return json.load(open(p))
jobs=[];exclusions=[];candidates=[]
for i,c in enumerate(C[::2]):
 k=c['region'];ids=set()
 for c2 in C[2*i:2*i+2]:
  d=read(R/c2['id']/'00060.json');assert not any(x['rel']=='next'for x in d['links']);ids|={f['properties']['monitoring_location_id']for f in d['features']}
 d=read(R/(k+'-sites.json'));sites=d['features'];page=0
 while any(x['rel']=='next'for x in d['links']):
  page+=1;assert page<=5;u=next(x['href']for x in d['links']if x['rel']=='next');p=R/f'{k}-sites-p{page}.json';whole(p,u,40<<20);d=read(p);sites.extend(d['features'])
 s=[]
 for f in sites:
  p=f['properties'];area=float(p.get('drainage_area')or 0)
  if f['id'] in ids and .5<=area<=250:s.append(dict(id=f['id'],name=p['monitoring_location_name'],area=area,point=f['geometry']['coordinates'],revision_modified=p['revision_modified']))
 s.sort(key=lambda x:x['id']);assert len({v['id']for v in s})==len(s);candidates.extend(dict(region=k,**v)for v in s);jobs.extend((k,c['box'],v)for v in s[:18]);exclusions.extend(dict(region=k,site=v['id'],reason='lexical cap')for v in s[18:])
print('candidates',len(candidates),'jobs',len(jobs),flush=True)
(P/'inventory.json').write_text(json.dumps(dict(candidates=candidates,exclusions=exclusions),indent=2)+'\n')
def job(x):
 r,box,s=x;sid=s['id'];p=R/('basin-'+sid+'.json')
 try:
  whole(p,'https://api.water.usgs.gov/nldi/linked-data/nwissite/'+sid+'/basin?simplified=false',20<<20);f=read(p)['features'][0];geo=f['geometry'];gg=ogr.CreateGeometryFromJson(json.dumps(geo));assert gg.IsValid();W,E,S,N=gg.GetEnvelope()
  if not(box[0]<=W<E<=box[2]and box[1]<=S<N<=box[3]):return dict(region=r,site=sid,status='extent excluded')
  area=0
  for poly in [geo['coordinates']]if geo['type']=='Polygon'else geo['coordinates']:
   for i,ring in enumerate(poly):
    lon,lat=zip(*ring);v,_=g.polygon_area_perimeter(lon,lat);area+=(1 if i==0 else -1)*abs(v)
  area/=2589988.110336
  if abs(area/s['area']-1)>.15:return dict(region=r,site=sid,status='area excluded',geometry_area=area)
  return dict(region=r,site=sid,status='eligible',geometry_area=area,feature=dict(type='Feature',geometry=geo,properties=dict(region=r,**s)))
 except Exception as e:return dict(region=r,site=sid,status='gap',error=repr(e))
with concurrent.futures.ThreadPoolExecutor(8)as e:
 out=[]
 for f in concurrent.futures.as_completed([e.submit(job,x)for x in jobs]):
  z=f.result();out.append(z);print({k:v for k,v in z.items()if k!='feature'},flush=True)
(P/'basin-status.json').write_text(json.dumps(out,indent=2)+'\n')
(P/'geometry.json').write_text(json.dumps(dict(type='FeatureCollection',features=[x['feature']for x in out if x['status']=='eligible']),separators=(',',':'))+'\n')
