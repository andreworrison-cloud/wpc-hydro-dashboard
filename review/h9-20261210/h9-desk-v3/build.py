"""V3 paired model maps. Later observations never determine forecast display support."""
from acquire import *
from compare import model as oldmodel,ffg as oldffg,observed as oldobs,sample,weights,score,read,sha,write
from email.utils import parsedate_to_datetime
from PIL import Image
from pyproj import Geod
from osgeo import ogr
import io,base64,csv,collections
OUT=P/'publish';GEOD=Geod(ellps='WGS84')
D=read(P.parent/'desk/data.json');pal=D['palette'];A_COL=['#e7e8e3','#2466ad','#db842e','#922651'];A_LABEL=['Neither above','HRRR only','RRFS only','Both above'];ledger=[];points=[];basinrows=[];riserows=[];gaps=[];clocks=[]
def save(name,rows):
 if not rows:return
 with (OUT/name).open('w') as f:
  keys=list(dict.fromkeys(k for r in rows for k in r));w=csv.DictWriter(f,keys,lineterminator='\n');w.writeheader();w.writerows(rows)
def mod(j):return parsedate_to_datetime(j['modified'])
def png(a,cut,colors):
 rgb=np.array([[int(c[i:i+2],16) for i in (1,3,5)]+[255] for c in colors],dtype='uint8');idx=np.searchsorted(cut,np.nan_to_num(a,nan=0.),side='right');out=rgb[idx];out[~np.isfinite(a)]=[0,0,0,0];b=io.BytesIO();Image.fromarray(out,'RGBA').save(b,format='PNG',optimize=True);return 'data:image/png;base64,'+base64.b64encode(b.getvalue()).decode()
def rowmean(a,w,mask=None):
 valid=np.isfinite(a)&(w>0)
 if mask is not None:valid&=mask
 cov=float(w[valid].sum());return [round(float(np.average(a[valid],weights=w[valid])),5) if cov>=.9-1e-8 else None,round(cov*100,3)]
def geodarea(g):
 total=0
 for poly in (g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]):
  for i,r in enumerate(poly):
   lon,lat=zip(*r);a,_=GEOD.polygon_area_perimeter(lon,lat);total+=abs(a)*(1 if i==0 else -1)
 return total/2589988.110336
def newmodel(c,m,X,Y):
 home=R/c['id']/m;start=utc(c['start']);init=utc(c['init']);first=int((start-init)/H);phase={};hourly={};land=None;latest=[]
 for h in range(first,first+7):
  ip=home/f'f{h:02}.idx';j=read(ip.with_suffix('.idx.json'));assert sha(ip)==j['sha256'];clock=[mod(j)];values={}
  ps=sorted(home.glob(f'f{h:02}_*.grib2'));assert len(ps)==(5 if m=='hrrr' else 2)
  for p in ps:
   j=read(p.with_suffix('.grib2.json'));assert sha(p)==j['sha256'] and all(l in ip.read_text().splitlines() for l in j['index_entries']);clock.append(mod(j));d=gdal.Open(str(p))
   for i in range(1,d.RasterCount+1):
    b=d.GetRasterBand(i);v=b.GetMetadata();key=v['GRIB_ELEMENT'];assert v['GRIB_SHORT_NAME']=='0-SFC' and int(v['GRIB_REF_TIME'])==int(init.timestamp()) and int(v['GRIB_VALID_TIME'])==int((init+h*H).timestamp());a=sample(d,b,X,Y)
    if key in ('APCP','APCP01'):
     pp=list(map(int,v['GRIB_PDS_TEMPLATE_ASSEMBLED_VALUES'].split()));assert h>first and v['GRIB_UNIT']=='[kg/(m^2)]' and int(v['GRIB_FORECAST_SECONDS'])==(h-1)*3600 and pp[23]==1 and pp[25:27]==[1,1] and np.nanmin(a)>=0 and h not in hourly;hourly[h]=a/25.4
    else:
     assert key in PHASE+['LAND'] and np.isin(a[np.isfinite(a)],[0,1]).all()
     if key=='LAND':assert h==first and land is None;land=a==1
     else:assert key not in values;values[key]=a
  assert set(values)==set(PHASE);phase[h]=(values['CRAIN']==1,~np.isfinite(values['CRAIN'])|np.logical_or.reduce([values[v]!=0 for v in PHASE[1:]]));latest.append(max(clock))
 assert set(hourly)==set(range(first+1,first+7)) and land is not None
 stack=np.stack([hourly[h] for h in range(first+1,first+7)]);good=[]
 for h in range(first+1,first+7):
  rain,bad=phase[h];prev,pbad=phase[h-1];good.append(land&np.isfinite(hourly[h])&((hourly[h]==0)|((rain|prev)&~bad&~pbad)))
 return stack,np.array(good),latest
def newffg(c,X,Y):
 home=R/c['id'];atl=c['id'].startswith('atl');p=home/('ffg16.grib2' if atl else 'ffg.grib2');j=read(p.with_suffix('.grib2.json'));assert sha(p)==j['sha256'];d=gdal.Open(str(p));ans={};refs={}
 for i in range(1,d.RasterCount+1):
  b=d.GetRasterBand(i);m=b.GetMetadata();pp=list(map(int,m['GRIB_PDS_TEMPLATE_ASSEMBLED_VALUES'].split()));n=pp[26]
  if n not in (1,3,6):continue
  assert n not in ans and m['GRIB_ELEMENT']=='FFLDG' and m['GRIB_UNIT']=='[kg/(m^2)]' and pp[21]==pp[25]==1
  t=datetime.fromtimestamp(int(m['GRIB_REF_TIME']),timezone.utc);assert t<utc(c['start']) and int(m['GRIB_VALID_TIME'])==int((t+n*H).timestamp());a=sample(d,b,X,Y)/25.4;a[(a<=0)|(a>50)]=np.nan;ans[n]=a;refs[n]=iso(t)
 assert set(ans)=={1,3,6}
 if atl:
  frozen=read(OUT/'atlanta-guidance-correction.json');assert sha(p)==frozen['original_grib']['sha256'];clock=frozen['original_http_modified'];receipt=frozen['historical_retrieved_at'];assert utc(receipt)<=utc(c['start'])
 else:clock=iso(mod(j));receipt=None
 return ans,refs,clock,receipt
def loadobs(c):
 home=R/c['id'];obs=[];meta=[];gt=None
 for name in [f'q{j:02}' for j in range(1,25)]+['pass2']:
  with np.load(home/(name+'.npz')) as d:
   m=json.loads(d['meta'].item());assert m['sha256']==sha(home/(name+'.gz'));assert (m['product']=='MultiSensor_QPE_06H_Pass2' and m['valid']==c['end']) if name=='pass2' else (m['product']=='RadarOnly_QPE_15M' and utc(m['valid'])==utc(c['start'])+int(name[1:])*H/4)
   if gt is None:gt=d['transform']
   assert np.array_equal(gt,d['transform']);obs.append(d['mm']/25.4);meta.append(m)
 return np.stack(obs[:-1]),obs[-1],gt,meta

def cgroup(c,sites,gt,obs,p2,h,r,g,refs,fclock,receipt,init,which):
 ny,nx=p2.shape;start=utc(c['start']);w={s['id']:weights(s['geometry'],gt,(ny,nx),80) for s in sites};groups={m:dict(grid=list(gt),shape=[ny,nx],windows={}) for m in ('hrrr','rrfs','paired')};clocks.append(dict(case=c['id'],init=iso(init),hrrr_latest=iso(max(h[2])),rrfs_latest=iso(max(r[2])),guidance_ref=refs[6],guidance_archive_modified=fclock,original_receipt=receipt))
 for n in (1,3,6):
  for end in range(n,7):
   off=end-n;key=f'{n}-{end}';a=h[0][off:end].sum(axis=0);b=r[0][off:end].sum(axis=0);m1=h[1][off:end].all(axis=0);m2=r[1][off:end].all(axis=0);ff=g[n];nom=m1&m2&np.isfinite(ff);ob=obs[off*4:end*4].sum(axis=0);t=dict(case=c['id'],duration=n,end_hour=end,from_utc=iso(start+off*H),to_utc=iso(start+end*H))
   for model,q,ok,clk in [('hrrr',a,m1,h[2]),('rrfs',b,m2,r[2])]:
    q=np.where(ok,q,np.nan);share=ok&np.isfinite(ff);sur=np.where(share,q-ff,np.nan);pub=iso(max([clk[0]]+clk[off:end+1]));common=share&np.isfinite(ob);bas={}
    for k,wg in w.items():
     qmean,qcov=rowmean(q,wg);smean,scov=rowmean(sur,wg);fmean,_=rowmean(ff,wg,share);qpaired,_=rowmean(q,wg,share);frac,_=rowmean((sur>0).astype(float),wg,share);orain,ocov=rowmean(ob,wg,common);of,_=rowmean(ff,wg,common)
     if smean is not None:assert abs(qpaired-fmean-smean)<.000025
     bas[k]=dict(qpf=qmean,qcoverage=qcov,qpaired=qpaired,ffg=fmean,surplus=smean,scoverage=scov,fraction_positive=frac,radar_review=orain,radar_review_coverage=ocov,radar_ref=of)
    groups[model]['windows'][key]=dict(**t,model_init=iso(init),archive_modified=pub,guidance_ref=refs[n],guidance_modified=fclock,guidance_receipt=receipt,qpf_cells=int(ok.sum()),nominal_cells=int(share.sum()),basins=bas,qimage=png(q,pal['qcuts'],pal['qcolors']),simage=png(sur,pal['scuts'],pal['scolors']))
   cats=np.where(nom,(a>ff).astype(int)+2*(b>ff).astype(int),np.nan);delta=np.where(m1&m2,b-a,np.nan);pairclk=max(groups[m]['windows'][key]['archive_modified'] for m in ('hrrr','rrfs'));pbas={}
   for k,wg in w.items():
    aa,cov=rowmean(a,wg,m1&m2);bb,_=rowmean(b,wg,m1&m2);dd,_=rowmean(delta,wg);_,sc=rowmean(ff,wg,nom);cc=[rowmean((cats==i).astype(float),wg,nom)[0] for i in range(4)];pbas[k]=dict(hrrr=aa,rrfs=bb,delta=dd,coverage=cov,nominal_coverage=sc,fractions=cc)
   groups['paired']['windows'][key]=dict(**t,model_init=iso(init),archive_modified=pairclk,guidance_ref=refs[n],guidance_modified=fclock,guidance_receipt=receipt,basins=pbas,common_forecast=int((m1&m2).sum()),common_ffg=int(nom.sum()),dimage=png(delta,pal['scuts'],pal['scolors']),aimage=png(cats,[.5,1.5,2.5],A_COL))
   for typ,o in [('radar',ob)]+([('pass2',p2)] if n==6 else []):
    mask=nom&np.isfinite(o)
    if mask.any():ledger.append(dict(**t,reference=typ,hrrr_support=int(m1.sum()),rrfs_support=int(m2.sum()),both_nominal=int(nom.sum()),**score(mask,a,b,o,ff)))
    for k,wg in w.items():
     v,cv=rowmean(o,wg,mask);hr,_=rowmean(a,wg,mask);rr,_=rowmean(b,wg,mask);fg,_=rowmean(ff,wg,mask);basinrows.append(dict(**t,reference=typ,site=k,coverage=cv,hrrr_in=hr,rrfs_in=rr,obs_in=v,ffg_in=fg))
    if which=='new':
     x,dx,_,y,_,dy=gt
     for report in c['reports']:
      if not start+off*H<utc(report['valid'])<=start+end*H:continue
      iy=int(np.floor((float(report['lat'])-y)/dy));ix=int(np.floor((float(report['lon'])-x)/dx));inside=0<=ix<nx and 0<=iy<ny and bool(mask[iy,ix]);points.append(dict(**t,reference=typ,report=report['valid'],type=report['type'],city=report['city'],lat=report['lat'],lon=report['lon'],product=report['product'],common=int(inside),**{k:round(float(z[iy,ix]),5) if inside else None for k,z in zip(['hrrr_in','rrfs_in','obs_in','ffg_in'],[a,b,o,ff])}))
    if n==6 and typ=='pass2':np.savez_compressed(P/(c['id']+'-comparison.npz'),hrrr=np.where(mask,a,np.nan),rrfs=np.where(mask,b,np.nan),observed=np.where(mask,o,np.nan),guidance=np.where(mask,ff,np.nan),transform=gt,common=mask,delta=delta,categories=cats)
 return groups

def new_case(c):
 k=c['id'];o,p2,gt,meta=loadobs(c);ny,nx=p2.shape;x,dx,_,y,_,dy=gt;X,Y=np.meshgrid(x+(np.arange(nx)+.5)*dx,y+(np.arange(ny)+.5)*dy);h=newmodel(c,'hrrr',X,Y);r=newmodel(c,'rrfs',X,Y);g,refs,fc,receipt=newffg(c,X,Y);home=R/k;region='la' if k.startswith('la') else 'atl';sites=[];bas={}
 if region=='la':
  inv=read(OUT/'la-basin-inventory.json');flows=read(home/'usgs-00060.json')['features']
  for s in inv:
   geom=read(home/(s['id']+'.geojson'))['features'][0]['geometry'];v=ogr.CreateGeometryFromJson(json.dumps(geom));w,e,ss,nn=v.GetEnvelope();area=geodarea(geom);reason=None
   if abs(area/s['area']-1)>.15:reason='geometry area mismatch >15%'
   if not (x<=w<e<=x+dx*nx and y+dy*ny<=ss<nn<=y):reason=(reason+'; ' if reason else '')+'extent outside frozen box'
   if reason:gaps.append(dict(case=k,site=s['id'],reason=reason,metadata_area=s['area'],geometry_area=area));continue
   s.update(geometry=geom,cohort='large' if s['area']>=5 else 'small',imperv=None,impervCoverage=0,slope=None,slopeCoverage=0,postfire='No verified burn-basin join; dam regulation, where present, is a confounder.');
   if (home/'slope.npz').exists():
    with np.load(home/'slope.npz') as zz:
     a=zz['data'].astype(float);sw=weights(geom,zz['transform'],a.shape,80);s['slope'],s['slopeCoverage']=rowmean(np.where(a>=0,a*100,np.nan),sw)
   sites.append(s)
 else:
  for f in read(P/'atlanta-basins.geojson')['features']:
   p=f['properties'];geom=f['geometry'];pnt=[-84.4076389,33.8203056] if p['id']=='02336300' else [-84.3788889,33.8691667];sites.append(dict(id='USGS-'+p['id'],name=p['name'],area=geodarea(geom),geometry=geom,point=pnt,cohort='large',imperv=p['imperv_pct'],impervCoverage=p['imperv_cov'],slope=None,slopeCoverage=0,postfire='No verified burn-basin join.'));bas[sites[-1]['id']]=dict(soil=None,soilCoverage=0)
 for s in sites:
  ksid=s['id'];wg=weights(s['geometry'],gt,(ny,nx),80);vals={str(n):[[None,0] if j<n-1 else rowmean(o[j-n+1:j+1].sum(axis=0),wg) for j in range(24)] for n in (1,2,4,12)};pb=rowmean(p2,wg);d=bas.setdefault(ksid,dict(soil=None,soilCoverage=0));d.update(values=vals,prior=[None,0],pass2=pb,flow={})
  if region=='la':
   ff=[f['properties'] for f in flows if f['properties']['monitoring_location_id']==ksid];series={}
   for p in ff:
    assert p['unit_of_measure']=='ft^3/s' and p['parameter_code']=='00060';t=utc(p['time']);v=float(p['value']);j=series.setdefault(t,[]);j.append((v,p['approval_status'],tuple(p['qualifier']) if isinstance(p['qualifier'],list) else p['qualifier']))
   series={t:a[0] for t,a in series.items() if len(set(a))==1 and a[0][0]>=0 and a[0][2] in (None,'',())};start=utc(c['start']);end=utc(c['end']);rise={}
   for n in (30,60):
    pairs=[(v[0]-series[t-timedelta(minutes=n)][0],t) for t,v in series.items() if start+timedelta(minutes=n)<=t<=end and t-timedelta(minutes=n) in series and v[1]==series[t-timedelta(minutes=n)][1] and all(t-timedelta(minutes=j) in series and series[t-timedelta(minutes=j)][1]==v[1] for j in range(0,n+1,15))];rise[n]=max(pairs,default=(None,None));
   six=[(v[0],t,v[1]) for t,v in series.items() if start<t<=end];following=[(v[0],t,v[1]) for t,v in series.items() if end<t<=end+6*H];pk=max(six,default=(None,None,None));pk2=max(following,default=(None,None,None));row=dict(site=ksid,name=s['name'],area_mi2=s['area'],drainage_geometry_mi2=geodarea(s['geometry']),mean_merit_slope_pct=s['slope'],slope_coverage=s['slopeCoverage'],status=';'.join(sorted({a[1] for a in series.values()})),records=len(series),baseline_cfs=series.get(start,(None,))[0],peak_cfs=pk[0],peak_utc=iso(pk[1]) if pk[1] else None,next6h_peak_cfs=pk2[0],next6h_peak_utc=iso(pk2[1])if pk2[1]else None,pass2_basin_in=pb[0],pass2_coverage=pb[1]);
   for n in (1,2,4,12):
    v=[(a[0],j) for j,a in enumerate(vals[str(n)]) if a[0] is not None];mx=max(v,default=(None,None));row[f'radar_{n*15}m_peak_in']=mx[0];row[f'radar_{n*15}m_peak_end']=iso(start+(mx[1]+1)*H/4) if mx[1] is not None else None
   for n,(v,t) in rise.items():row[f'rise{n}_cfs_mi2']=v/s['area'] if v is not None else None;row[f'rise{n}_end_utc']=iso(t)if t else None
   riserows.append(row);d['flow']={'provisionalRise':row['rise60_cfs_mi2'],'provisionalRise30':row['rise30_cfs_mi2'],'status':'provisional'}
 reports=[]
 for f in read(home/'reports.json')['features']:
  p=f['properties'];t=utc(p['valid']);
  if p['typetext'] not in ['FLASH FLOOD','FLOOD','DEBRIS FLOW']:continue
  if not (c['box'][0]<=p['lon']<=c['box'][2] and c['box'][1]<=p['lat']<=c['box'][3]):continue
  reports.append(dict(valid=iso(t),phase='evaluation' if utc(c['start'])<t<=utc(c['end']) else 'context',type=p['typetext'],lat=p['lat'],lon=p['lon'],city=p['city'],product=p['product_id'],source=p['source'],remark=p['remark']))
 c2=dict(id=c['id'],city=region,start=c['start'],end=c['end'],kind='December documented flooding',group='operational-era research',basis=c['basis'],offset=1,quarters=[dict(valid=j['valid'],published=iso(parsedate_to_datetime(j['modified'])),sha=j['sha256'],url=j['url']) for j in meta[:-1]],priorSource={'valid':None,'published':None},soilSource={'valid':None,'created':None},pass2Source={'valid':meta[-1]['valid'],'published':iso(parsedate_to_datetime(meta[-1]['modified']))},pass2tile=dict(grid=list(gt),shape=[ny,nx],image=png(p2,pal['qcuts'],pal['qcolors'])),basins=bas,reports=reports,gauges=[])
 groups=cgroup(c2,sites,gt,o,p2,h,r,g,refs,fc,receipt,utc(c['init']),'new');c2.update(forecastGroup=groups['hrrr'],rrfsGroup=groups['rrfs'],pairedGroup=groups['paired']);D['cases'].append(c2);D['regions'][region]=dict(name='Los Angeles / Ventura' if region=='la' else 'Atlanta',box=c['box'],sites=sites);return c2
if __name__=='__main__':
 for k in ['pit-20260904','zio-20260831']:
  c=next(c for c in D['cases'] if c['id']==k);s=utc(c['start']);o,p2,gt=oldobs(k,s);ny,nx=p2.shape;x,dx,_,y,_,dy=gt;X,Y=np.meshgrid(x+(np.arange(nx)+.5)*dx,y+(np.arange(ny)+.5)*dy);h=oldmodel(k,s-3*H,'hrrr',X,Y);r=oldmodel(k,s-3*H,'rrfs',X,Y);g,refs,clock=oldffg(k,s,X,Y);groups=cgroup(c,D['regions'][c['city']]['sites'],gt,o,p2,h,r,g,refs,clock,None,s-3*H,'old');c.update(rrfsGroup=groups['rrfs'],pairedGroup=groups['paired'])
 for c in cases:new_case(c)
 D['default']='la-20261201';D['schema']='h9-desk-v3';(P/'data.json').write_text(json.dumps(D,separators=(',',':'),allow_nan=False));save('comparison.csv',ledger);save('basin-comparison.csv',basinrows);save('report-points.csv',points);save('la-rises.csv',riserows);save('la-basin-exclusions.csv',gaps);save('clocks.csv',clocks);print('cases',len(D['cases']),'regions',len(D['regions']),'sites',sum(len(r['sites']) for r in D['regions'].values()),flush=True)
