"""Self-contained geographic research display with no live fetches or deployment."""
from pathlib import Path
import json,csv,base64,io,math,hashlib
import numpy as np
from PIL import Image
from osgeo import ogr,osr
P=Path(__file__).resolve().parent;B=P.parent;O=P/'out'
v={'__file__':str(B/'nowcast/targeted.py')};s=(B/'nowcast/targeted.py').read_text();exec(s[:s.index('res=[];cases=[]')],v)
G=v['geom'];weights=v['weights'];f=json.load(open(P/'frozen.json'));C=f['prior']+f['new_events']+json.load(open(P/'controls.json'))['cases'];r=list(csv.DictReader(open(O/'opportunities.csv')));cl={a['case']:a for a in csv.DictReader(open(O/'clocks.csv'))}
rain_colors=['#f3f6f5','#d2ecf3','#7acbdd','#329cac','#2779b5','#46a359','#f4d54e','#ee9b3d','#d94e45','#923856','#502470']
rain_bounds=[0,.01,.05,.10,.25,.5,.75,1,1.5,2,3,6]
spread_colors=['#7f183b','#bd4547','#eaa26b','#f7f3e9','#91c7c6','#3c819e','#143e6c'];spread_bounds=[-10,-1,-.5,-.25,.25,.5,1,10]
growth_colors=spread_colors;growth_bounds=[-10,-.15,-.075,-.025,.025,.075,.15,10]
NODATA=(155,162,166,255)
def image(a,colors,bounds):
 pal=np.asarray([tuple(int(c[i:i+2],16)for i in (1,3,5))+(255,)for c in colors],dtype=np.uint8)
 ix=np.clip(np.searchsorted(bounds,a,side='right')-1,0,len(colors)-1);z=pal[ix];z[~np.isfinite(a)]=NODATA
 im=Image.fromarray(z,'RGBA');buf=io.BytesIO();im.save(buf,format='PNG',optimize=True);return 'data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()
def basin(a,w):
 ok=np.isfinite(a)&(w>0);cov=float(w[ok].sum()*100)
 return [round(float(np.average(a[ok],weights=w[ok])),4)if cov>=99 else None,round(cov,2)]
states=ogr.Open('/vsizip/'+str(P/'raw/states.zip'));assert states
sl=states.GetLayer(0);sr=sl.GetSpatialRef().Clone();sr.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);dest=osr.SpatialReference();dest.ImportFromEPSG(4326);dest.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);tx=osr.CoordinateTransformation(sr,dest)
def geo(g):return ogr.CreateGeometryFromJson(json.dumps(g))
def path(g,box):
 # SVG unit = degrees, transform to plot 1000x proportional north-up.
 w,s,e,n=box;scale=1000/(e-w);sy=scale/math.cos(math.radians((s+n)/2))
 def ring(a):return 'M'+' L'.join(f'{(x-w)*scale:.2f},{(n-y)*sy:.2f}'for x,y,*_ in a)+' Z'
 def parts(obj):
  if obj['type']=='Polygon':return ' '.join(ring(a)for a in obj['coordinates'])
  if obj['type']=='MultiPolygon':return ' '.join(ring(a)for p in obj['coordinates']for a in p)
  if obj['type']=='GeometryCollection':return ' '.join(parts(a)for a in obj['geometries'])
  return ''
 return parts(json.loads(g.ExportToJson()))
data=[]
for c in C:
 k=c['id'];box=c['box'];w,s,e,n=box;scale=1000/(e-w);sy=scale/math.cos(math.radians((s+n)/2));height=(n-s)*sy
 clip=geo(dict(type='Polygon',coordinates=[[[w,s],[e,s],[e,n],[w,n],[w,s]]]))
 st=[];sl.ResetReading()
 for a in sl:
  g=a.GetGeometryRef().Clone();g.Transform(tx)
  if not g.Intersects(clip):continue
  g=g.Intersection(clip)
  if not g.IsEmpty():st.append(path(g,box))
 row=dict(id=k,region=c['region'],role=c['role'],decision=c['decision'],box=box,height=height,states=st,clocks=cl[k],basins=[],layers={})
 for h in [1,3]:
  z=np.load(O/f'{k}-{h}h.npz');gt=z['transform'];x,dx,_,y,_,dy=gt;ny,nx=z['hrrr'].shape;rect=[(x-w)*scale,(n-y)*sy,nx*dx*scale,ny*-dy*sy]
  # crop to viewport plus pixel edge in source coordinate space, preserve exact pixel positions
  ix=max(0,int(math.floor((w-x)/dx)));jx=min(nx,int(math.ceil((e-x)/dx)));iy=max(0,int(math.floor((n-y)/dy)));jy=min(ny,int(math.ceil((s-y)/dy)));rect=[(x+ix*dx-w)*scale,(n-(y+iy*dy))*sy,(jx-ix)*dx*scale,(jy-iy)*-dy*sy]
  layers={}
  for key in ['stationary','motion','hrrr','blend','growth','adaptive','observed','pass2','spread','residual']:
   if key not in z:continue
   colors,bounds=(spread_colors,spread_bounds)if key=='spread'else (growth_colors,growth_bounds)if key=='residual'else (rain_colors,rain_bounds)
   layers[key]=image(z[key][iy:jy,ix:jx],colors,bounds)
  row['layers'][str(h)]=dict(rect=rect,images=layers)
  for sid in c['sites']:
   g=geo(G[c['region'],sid]);wt=weights(G[c['region'],sid],gt,z['hrrr'].shape,80);m=next(a for a in r if a['case']==k and a['site']==sid and a['horizon']==str(h)and a['reference']=='pass2')
   if h==1:
    obj=dict(id=sid,name=m['name'],path=path(g.SimplifyPreserveTopology(.00025).Intersection(clip),box),area=float(m['area']),imperv=float(m['imperv'])if m['imperv'] else None,slope=float(m['slope'])if m['slope'] else None,soil=float(m['soil'])if m['soil'] else None,soil_valid=m['soil_valid'],soil_created=m['soil_created'],quiet=m['quiet_both_horizons']=='True',horizons={});row['basins'].append(obj)
   else:obj=next(a for a in row['basins']if a['id']==sid)
   val={a:basin(z[a],wt)for a in ['hrrr','growth','adaptive','motion','blend','stationary','observed','pass2','spread']if a in z}
   obj['horizons'][str(h)]=dict(rain=val,matched=m['eligible']=='True',matched_cov=float(m['common_cov']),q0=float(m['q0'])if m['q0'] else None,prior_rise=float(m['prior_rise'])if m['prior_rise']else None,rise=float(m['rise'])if m['rise']else None,peak=m['peak_utc'])
 row['basins'].sort(key=lambda x:-x['area']);data.append(row)
template=(P/'desk-template.html').read_text();payload=json.dumps(dict(cases=data,rain_colors=rain_colors,rain_bounds=rain_bounds,spread_colors=spread_colors,spread_bounds=spread_bounds,growth_colors=growth_colors,growth_bounds=growth_bounds),separators=(',',':'),allow_nan=False).replace('</','<\\/')
(O/'H9-MetWatch-Nowcast-Desk.html').write_text(template.replace('/*PAYLOAD*/',payload))
print('desk bytes', (O/'H9-MetWatch-Nowcast-Desk.html').stat().st_size)
