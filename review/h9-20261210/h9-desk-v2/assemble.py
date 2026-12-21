"""Assemble a co-registered desk prototype from three pinned research cohorts."""
from pathlib import Path
import sys,json,csv,math,hashlib,gzip,base64
from datetime import timedelta
from email.utils import parsedate_to_datetime
from collections import defaultdict
import numpy as np
from osgeo import ogr,gdal
P=Path(__file__).resolve().parent;ROOT=P.parent
sys.path.insert(0,str(ROOT/'geographic-prototype'));from build import utc,iso,avg,mins,digest
from forecast import one, png, QCUT,QCOL,SCUT,SCOL
sys.path.insert(0,str(ROOT/'atlas'));from basins import weights
def read(p):return json.loads(p.read_text())
def rows(p):return list(csv.DictReader(p.open()))
def val(x):return float(x)if x not in ('',None)else None
def put(p,v):p.write_text(json.dumps(v,separators=(',',':'),allow_nan=False)+'\n')
def meta(m):
 t=parsedate_to_datetime(m['modified'])if m['modified']else None
 return dict(valid=m['valid'],published=iso(t),sha=m['sha256'],url=m['url'])
def raster_tile(a,gt):return dict(image=png(a/25.4,QCUT,QCOL),grid=list(gt),shape=list(a.shape))
def main():
 d=read(ROOT/'geographic-prototype/data.json');small=read(ROOT/'h9-interactions/small-data.json')
 # Explicit cohort distinction (upstream nests may overlap). Select cohort at render time.
 for city,r in d['regions'].items():
  for s in r['sites']:s['cohort']='large'
  for s in small['regions'].get(city,[]):r['sites'].append(dict(**s,cohort='small'))
 # Use every archived 2024/2025/2026 case; repeat old cases, preserving IDs.
 for c in d['cases']:
  c['kind']='2025 research shift';c['group']='2025';c['offset']=1
  c['quarters']=c.pop('quarterSources')
  for m in c['quarters']:m['sha']=m.pop('hash')
  c['clock']=[m['published']for m in c['quarters']]
  cs=next((s for s in small['cases']if s['id']==c['id']),None)
  if cs:
   assert cs['availability']==c['availability']
   for sid,b in cs['basins'].items():c['basins'][sid]=dict(**b,flow=dict(status='no separately reviewed 2025 small-basin peak'))
  # All prior cases are from the existing pinned numerical archive.
  home=ROOT/('upstream'if c['city']in ('avl','tpa')else'transfer')
  with np.load(home/'raw'/(c['id']+'-radar.npz'))as a:
   mm=a['mm'];gt=a['transform'];c['pass2tile']=raster_tile(mm[24],gt)
   c['forecastGroup']=None
   if (ROOT/'surplus-windows'/(c['id']+'-sources.json')).exists():
    try:c['forecastGroup'],r=one(c,d['regions'][c['city']]['sites'],ROOT/'surplus-windows'/'cache'/c['id'],read(ROOT/'surplus-windows'/(c['id']+'-sources.json')),gt,mm[:24],mm[24]);forecastledger.extend(r)
    except Exception as e:raise RuntimeError(c['id'])from e
  c.pop('forecastSource',None);c.pop('availability',None)
 # 2026 regions, including Zion's empty cohort and independent point gauge context.
 fw=ROOT/'h9-forward'
 for city,r in read(fw/'regions.json').items():
  d['regions'][city]=dict(name=r['name'],box=r['box'],sites=[s for s in read(fw/'static.json') if s['city']==city])
 for year,folder in [('2024',ROOT/'h9-independent'),('2026',fw)]:
  summ={(r['shift'],r['site']):r for r in rows(folder/'basins.csv')}
  sens={(r['shift'],r['site']):r for r in rows(folder/'provisional-basins.csv')}if year=='2026'else{}
  for e in read(folder/'cases.json'):
   start=utc(e['start']);end=start+timedelta(hours=6);k=e['id'];city=e['city'];raw=folder/'raw'
   a=[];mt=[];gt=None
   for j in range(-11,25):
    p=raw/(k+f'-q{j:+03d}.npz')
    if not p.exists():raise ValueError(str(p))
    with np.load(p)as n:
     m=json.loads(n['meta'].item());assert utc(m['valid'])==start+timedelta(minutes=15*j);assert m['product']=='RadarOnly_QPE_15M'
     if gt is None:gt=n['transform']
     assert np.array_equal(gt,n['transform']);a.append(n['mm']);mt.append(meta(m))
   mm=np.stack(a)
   def p2(tag):
    with np.load(raw/(k+'-'+tag+'.npz'))as n:
     m=json.loads(n['meta'].item());assert np.array_equal(gt,n['transform']);return n['mm'],meta(m)
   prior,pm=p2('prior');late,lm=p2('pass2');soil=read(raw/(k+'-soil.json'));assert utc(soil['timeCreated'])<=start
   case=dict(id=k,city=city,start=iso(start),end=iso(end),group=year,kind=e['kind'],basis=e['basis'],offset=-11,quarters=mt,clock=[m['published']for m in mt],priorSource=pm,pass2Source=lm,pass2tile=raster_tile(late,gt),soilSource=dict(valid=soil['valid'],created=soil['timeCreated'],sha=soil['sha256']),basins={},forecastGroup=None)
   for s in d['regions'][city]['sites']:
    sid=s['id']
    if (k,sid)not in summ:continue
    r=summ[k,sid];w=weights(s['geometry'],gt,late.shape,80);v={}
    for dur in (1,2,4,12):v[str(dur)]=[avg(np.sum(mm[i-dur+1:i+1],axis=0),w) if i+1>=dur else [None,None] for i in range(len(mt))]
    q=dict(soil=val(r['soil']),soilCoverage=val(r['soil_cov']),values=v,prior=avg(prior,w),pass2=avg(late,w),flow=dict(status='approved-only response' if r['peak_rise60'] else 'approved-only response unavailable',rise=val(r['peak_rise60']),rise30=val(r['peak_rise30']),approved=int(r['approved']),excluded=int(r['excluded'])))
    if (k,sid)in sens:q['flow']['mixedRise']=val(sens[k,sid]['peak_rise60'])
    case['basins'][sid]=q
   # Existing summaries use separate actual site shapes; ensure all included states in that case are represented.
   assert set(case['basins'])=={s['id']for s in d['regions'][city]['sites']},(k,set(case['basins'])^{s['id']for s in d['regions'][city]['sites']})
   case['reports']=[r for r in rows(folder/'reports.csv')if r['shift']==k]
   if year=='2026'and (P/(k+'-sources.json')).exists():
    case['forecastGroup'],r=one(case,d['regions'][city]['sites'],P/'cache'/k,read(P/(k+'-sources.json')),gt,mm[12:],late);forecastledger.extend(r)
   d['cases'].append(case)
 # Later contextual USGS point matches only. No burn assignment absent a verified spatial match.
 gauges=rows(fw/'gauge-comparison.csv')
 for c in d['cases']:
  c['gauges']=[r for r in gauges if r['shift']==c['id']]
  if c['id']=='zio-20260831':
   c['zion']=[]
   for code in ('00060','00065'):
    vals=[]
    for f in read(fw/'raw'/('zion-north-fork-'+code+'.json'))['features']:
     x=f['properties']
     if x['approval_status']=='Approved'and x['value']is not None and not x['qualifier']:vals.append([x['time'],float(x['value'])])
    c['zion'].append(vals)
 # strip obsolete compatibility fields and reduce geometry size without moving station or value.
 for c in d['cases']:
  for b in c['basins'].values():b.pop('forecast',None);b.pop('cumulative',None)
 for r in d['regions'].values():
  for s in r['sites']:
   s.pop('nested_with',None) if s.get('nested_with') is None else None
   s['postfire']='Not assessed for this drainage; no unburned or recovery classification.'
 d['schema']=2;d['default']='kc-071706'
 d['palette']=dict(qcuts=QCUT,qcolors=QCOL,scuts=SCUT,scolors=SCOL)
 # Explicit study extent includes map-only region.
 d['notes']='Historical archive proxy; not original receipt. No score, warning or coverage inferred from absent polygons.'
 put(P/'data.json',d)
 with (P/'forecast-windows.csv').open('w')as f:
  w=csv.DictWriter(f,list(forecastledger[0]),lineterminator='\n');w.writeheader();w.writerows(forecastledger)
 ncases=len(d['cases']);print(ncases,'cases',len(d['regions']),'regions',sum(len(r['sites'])for r in d['regions'].values()),'sites',len(forecastledger),'forecast windows')
 print('Missing forecast:',[c['id']for c in d['cases']if c['forecastGroup']is None])
 print('Forecast clocks',sum(r['qpf_available_start']for r in forecastledger),len(forecastledger),sum(utc(r['guidance_modified'])<=utc(r['from_utc']) for r in forecastledger))
if __name__=='__main__':
 forecastledger=[];main()
