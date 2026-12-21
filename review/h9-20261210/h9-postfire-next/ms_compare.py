from acquire import *
sys.path.insert(0,str(P.parent/'next'))
import build as b
import collections
from osgeo import ogr
R=P/'raw';OUT=P/'publish';read=b.read
inv=read(OUT/'ms-basin-inventory.json');sites=[];gaps=[];reports=[];rises=[];gauge=[]
for c in cases:
 k=c['id'];o,p2,gt,meta=b.loadobs(c);ny,nx=p2.shape;x,dx,_,y,_,dy=gt;X,Y=np.meshgrid(x+(np.arange(nx)+.5)*dx,y+(np.arange(ny)+.5)*dy);h=b.newmodel(c,'hrrr',X,Y);r=b.newmodel(c,'rrfs',X,Y);g,refs,fc,receipt=b.newffg(c,X,Y);start=utc(c['start']);end=utc(c['end']);home=R/k
 ss=[]
 for s0 in inv:
  s=dict(s0);f=R/('basin-'+s['id'])
  if not f.exists():gaps.append(dict(case=k,site=s['id'],reason='basin unavailable'));continue
  assert b.sha(f)==read(R/(f.name+'.json'))['sha256'];geom=read(f)['features'][0]['geometry'];gg=ogr.CreateGeometryFromJson(json.dumps(geom));w,e,so,no=gg.GetEnvelope();area=b.geodarea(geom)
  if abs(area/s['area']-1)>.15 or not(x<=w<e<=x+dx*nx and y+dy*ny<=so<no<=y):gaps.append(dict(case=k,site=s['id'],reason='area mismatch or extends outside box',geometry_area=area,metadata_area=s['area']));continue
  s.update(geometry=geom);ss.append(s)
  weights=b.weights(geom,gt,p2.shape,80);p=b.rowmean(p2,weights)
  pp=R/(k+'-00060');assert b.sha(pp)==read(R/(pp.name+'.json'))['sha256'];flow=[f['properties'] for f in read(pp)['features'] if f['properties']['monitoring_location_id']==s['id']];ser={}
  for f in flow:
   assert f['unit_of_measure']=='ft^3/s';t=utc(f['time']);v=float(f['value']);ser.setdefault(t,[]).append((v,f['approval_status'],tuple(f['qualifier'] or [])))
  clean={t:v[0] for t,v in ser.items() if len(set(v))==1 and v[0][0]>=0 and not v[0][2]};a=dict(case=k,site=s['id'],name=s['name'],area_mi2=s['area'],pass2_in=p[0],pass2_cov=p[1],records=len(clean),all_status=';'.join(sorted({v['approval_status'] for v in flow})),excluded=len(ser)-len(clean),baseline_cfs=clean.get(start,(None,))[0])
  for label,lo,hi in [('shift',start,end),('next6',end,end+6*H)]:
   v=[(q[0],t) for t,q in clean.items() if lo<t<=hi];peak=max(v,default=(None,None));a[label+'_peak_cfs']=peak[0];a[label+'_peak_utc']=iso(peak[1])if peak[1]else None;a[label+'_n']=len(v)
  for n in (1,2,4,12):
   vals=[(b.rowmean(o[j-n+1:j+1].sum(axis=0),weights)[0],j)for j in range(n-1,24)];v=max((v for v in vals if v[0] is not None),default=(None,None));a[f'radar_peak_{15*n}m_in']=v[0];a[f'radar_peak_{15*n}m_end']=iso(start+(v[1]+1)*H/4)if v[1] is not None else None
  for n in (30,60):
   pairs=[(v[0]-clean[t-timedelta(minutes=n)][0],t)for t,v in clean.items()if start+timedelta(minutes=n)<=t<=end and all(t-timedelta(minutes=i) in clean and clean[t-timedelta(minutes=i)][1]==v[1] for i in range(0,n+1,15))];v=max(pairs,default=(None,None));a[f'peak_{n}m_rise_cfs_mi2']=round(v[0]/s['area'],5)if v[0] is not None else None;a[f'peak_{n}m_rise_end']=iso(v[1])if v[1] else None;a[f'valid_{n}m_pairs']=len(pairs)
  rises.append(a)
 for f in read(home/'reports.json')['features']:
  p=f['properties'];t=utc(p['valid'])
  if p['typetext'] in ['FLASH FLOOD','FLOOD','DEBRIS FLOW'] and c['box'][0]<=p['lon']<=c['box'][2] and c['box'][1]<=p['lat']<=c['box'][3]:
   reports.append(dict(case=k,valid=iso(t),phase='evaluation' if start<t<=end else 'context',type=p['typetext'],lat=p['lat'],lon=p['lon'],city=p['city'],product=p['product_id'],source=p['source'],remark=p['remark']))
 c['reports']=[z for z in reports if z['case']==k];b.cgroup(c,ss,gt,o,p2,h,r,g,refs,fc,receipt,utc(c['init']),'new');sites=ss
for name,rows in [('ms-comparison.csv',b.ledger),('ms-basin-comparison.csv',b.basinrows),('ms-report-points.csv',b.points),('ms-clocks.csv',b.clocks),('ms-rises.csv',rises),('ms-basin-exclusions.csv',gaps),('ms-reports.csv',reports)]:b.save(name,rows)
(OUT/'ms-basins.geojson').write_text(json.dumps(dict(type='FeatureCollection',features=[dict(type='Feature',geometry=s['geometry'],properties={k:v for k,v in s.items()if k!='geometry'})for s in sites]),separators=(',',':'))+'\n')
print('sites',len(sites),'reports',[(k,sum(z['case']==k and z['phase']=='evaluation' for z in reports)) for k in [c['id']for c in cases]])
