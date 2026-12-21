from pathlib import Path
import csv,json,math,base64,io
import numpy as np
from PIL import Image
from osgeo import ogr,osr
P=Path(__file__).resolve().parent;B=P.parent;O=P/'out'
def rows(p):return list(csv.DictReader(open(p)))
V=B/'transfer11';C=json.load(open(V/'frozen.json'))['cases']+json.load(open(P/'frozen.json'))['cases'];G=json.load(open(V/'geometry.json'))['features']+json.load(open(P/'geometry.json'))['features'];R=rows(O/'joined-basins.csv');F=rows(V/'out/flow-status.csv')+rows(O/'flow-status.csv');CL={x['case']:x for x in rows(V/'out/clocks.csv')+rows(O/'clocks.csv')};PC={x['case']:x for x in rows(O/'persistence-clocks.csv')};PG=rows(O/'pima-rain.csv')
pal=['#f3f6f5','#d2ecf3','#7acbdd','#329cac','#2779b5','#46a359','#f4d54e','#ee9b3d','#d94e45','#923856','#502470']
rain=[0,.01,.05,.10,.25,.5,.75,1,1.5,2,3,6]
defs={'blend':('Fixed radar–HRRR blend','in',rain,pal),'motion':('Radar motion','in',rain,pal),'local_blend':('Local-motion blend','in',rain,pal),'hrrr':('HRRR','in',rain,pal),'pass2':('Later MRMS Pass 2 — verification','in',rain,pal),'pw':('Precipitable water','mm',[0,20,30,40,50,60,70,100],['#f5f3d0','#d8e9a9','#9ecfbb','#5cbbb8','#2994af','#2c5f9a','#22305d']),'cape':('HRRR CAPE180','J/kg',[0,100,250,500,1000,2000,3000,8000],['#eef0f1','#e4e8d0','#d4e8a0','#efca68','#f09a49','#d75244','#903157']),'mfc':('850 hPa moisture flux convergence','10⁻⁶ s⁻¹',[-10,-2,-1,-.25,.25,1,2,10],['#7f183b','#bd4547','#eaa26b','#f7f3e9','#91c7c6','#3c819e','#143e6c']),'ascent':('700 hPa ascent (−omega)','Pa/s',[-10,-2,-1,-.25,.25,1,2,10],['#7f183b','#bd4547','#eaa26b','#f7f3e9','#91c7c6','#3c819e','#143e6c']),'cool':('Motion-corrected IR cooling','K',[-100,-15,-5,-1,1,5,15,100],['#7f183b','#bd4547','#eaa26b','#f7f3e9','#91c7c6','#3c819e','#143e6c']),'slope':('Static terrain mean slope','%',[0,1,2,3,5,8,15,100],['#f1f4dc','#dae9ac','#adc87d','#83a55f','#bc975b','#a76a45','#724335'])}
defs.update({k:(name,'in',rain,pal) for k,name in [('stationary','Stationary'),('anchored','Anchored motion'),('anchored_blend','Anchored blend'),('prior2h','Previous two hours'),('burst15','Peak 15-minute observed rain'),('burst30','Peak 30-minute observed rain'),('burst60','Peak 60-minute observed rain')]})
qpal=['#f7f6f2','#d8eff3','#a1dadd','#66bec9','#329cae','#286b9d','#6c5899','#ac477d','#d33d55']
for k,name in [('count','Wet-quarter recurrence (previous 2h)'),('longest','Longest contiguous wet run'),('latest_run','Latest contiguous wet run'),('near_count','5 km neighborhood wet recurrence')]:defs[k]=(name,'quarters',list(range(10)),qpal)
defs['anchor_weight']=('Stationary contribution','fraction',[0,.05,.1,.2,.3,.4,.5,.51],['#f7f7f2','#dadfbf','#aaccad','#65aa95','#388e91','#4c678a','#774c91'])
defs['soil']=('NWM upper-layer saturation (prior 6h)','%',[0,20,35,50,60,70,80,90,100],['#ad6338','#d6a668','#ebd6a4','#edeed4','#a5d3bd','#66b5b0','#3981a6','#264d79'])
defs['imperv']=('Retrospective impervious surface','%',[0,1,5,10,20,35,50,70,100],['#f4f0e7','#e0d9b5','#d1bf8a','#d7a963','#c47d59','#a34b60','#79385c','#402548'])
def image(a,colors,bounds):
 p=np.asarray([tuple(bytes.fromhex(c[1:]))+(255,)for c in colors],dtype=np.uint8);i=np.clip(np.searchsorted(bounds,a,side='right')-1,0,len(p)-1);z=p[i];z[~np.isfinite(a)]=[155,162,166,255];buf=io.BytesIO();Image.fromarray(z).save(buf,format='PNG',optimize=True);return 'data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()
st=ogr.Open('/vsizip/'+str(B/'evolution/raw/states.zip'));sl=st.GetLayer(0);sr=sl.GetSpatialRef().Clone();sr.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);wgs=osr.SpatialReference();wgs.ImportFromEPSG(4326);wgs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);tx=osr.CoordinateTransformation(sr,wgs)
def path(g,w,n,sc,sy):
 def ring(a):return 'M'+' L'.join(f'{(x-w)*sc:.2f},{(n-y)*sy:.2f}'for x,y,*_ in a)+' Z'
 def walk(j):
  if j['type']=='Polygon':return ' '.join(ring(a)for a in j['coordinates'])
  if j['type']=='MultiPolygon':return ' '.join(ring(a)for p in j['coordinates']for a in p)
  if j['type']=='GeometryCollection':return ' '.join(walk(a)for a in j['geometries'])
  return ''
 return walk(json.loads(g.ExportToJson()))
def info(r):return {k:(None if v=='' else v)for k,v in r.items()}
data=[]
for c in C:
 k=c['id'];w,s,e,n=c['box'];sc=1000/(e-w);sy=sc/math.cos(math.radians((s+n)/2));height=(n-s)*sy;clip=ogr.CreateGeometryFromWkt(f'POLYGON(({w} {s},{w} {n},{e} {n},{e} {s},{w} {s}))');states=[];sl.ResetReading()
 for f in sl:
  g=f.GetGeometryRef().Clone();g.Transform(tx)
  if g.Intersects(clip):states.append(path(g.Intersection(clip),w,n,sc,sy))
 base=V if k in {x['id'] for x in json.load(open(V/'frozen.json'))['cases']} else P; a=dict(id=k,role=c['role'],mode=c['mode'],decision=c['decision'],height=height,states=states,clocks=dict(CL[k],**{'history_last':PC[k]['last_radar'],'history_quarters':PC[k]['hist_quarters']}),layers={},basins=[],glmpoints={},gaugepoints={})
 for h in [1,3]:
  with np.load(base/'out'/f'{k}-{h}h.npz')as z:
   x,dx,_,y,_,dy=z['transform'];ny,nx=z['hrrr'].shape;ix=max(0,math.floor((w-x)/dx));jx=min(nx,math.ceil((e-x)/dx));iy=max(0,math.floor((n-y)/dy));jy=min(ny,math.ceil((s-y)/dy));rect=[(x+ix*dx-w)*sc,(n-y-iy*dy)*sy,(jx-ix)*dx*sc,(jy-iy)*-dy*sy]
   a['layers'][str(h)]={v:dict(rect=rect,image=image(z[v][iy:jy,ix:jx],defs[v][3],defs[v][2]))for v in defs if v in z}
   if h==1:
    for tag in ['glm_previous','glm_latest']:
     if tag in z:a['glmpoints'][tag]=[[round((lon-w)*sc,2),round((n-lat)*sy,2)]for lon,lat in z[tag]if w<=lon<=e and s<=lat<=n]
  for fpath in [O/f'{k}-persistence.npz',O/f'{k}-{h}h-anchored.npz',O/f'{k}-landscape.npz']:
   if fpath.exists():
    with np.load(fpath)as z:
     for key in defs:
      if key in z and key not in a['layers'][str(h)]:a['layers'][str(h)][key]=dict(rect=rect,image=image(z[key][iy:jy,ix:jx],defs[key][3],defs[key][2]))
  a['gaugepoints'][str(h)]=[dict(x=(float(r['lon'])-w)*sc,y=(n-float(r['lat']))*sy,name=r['name'],rain=float(r['gauge_in']))for r in PG if r['case']==k and r['horizon']==str(h)and r['gauge_in']]
  with np.load(base/'raw'/(c['region']+'-slope.npz'))as z:
   x,dx,_,y,_,dy=z['transform'];ny,nx=z['data'].shape;v=z['data']*100;v=np.where(v>=0,v,np.nan);a['layers'][str(h)]['slope']=dict(rect=[(x-w)*sc,(n-y)*sy,nx*dx*sc,ny*-dy*sy],image=image(v,defs['slope'][3],defs['slope'][2]))
 for f in G:
  p=f['properties']
  if p['region']!=c['region']:continue
  sid=p['id'];g=ogr.CreateGeometryFromJson(json.dumps(f['geometry']));b=dict(id=sid,name=p['name'],path=path(g.SimplifyPreserveTopology(.00015),w,n,sc,sy),horizons={})
  for h in [1,3]:
   r=next(x for x in R if x['case']==k and x['site']==sid and x['horizon']==str(h));fl=next(x for x in F if x['case']==k and x['site']==sid and x['horizon']==str(h));b['horizons'][str(h)]=dict(info(r),flow_status=fl['status'])
  a['basins'].append(b)
 data.append(a)
payload=json.dumps(dict(cases=data,defs=defs),separators=(',',':'),allow_nan=False).replace('</','<\\/')
(O/'H9-MetWatch-Persistence-Desk.html').write_text((P/'desk-template.html').read_text().replace('/*PAYLOAD*/',payload))
print('wrote',len(data),'cases',sum(len(x['basins'])for x in data),'basin-shifts')
