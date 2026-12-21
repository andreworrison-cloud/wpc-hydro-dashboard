"""Build offline desk replay from the archived package in this directory; requires NumPy, Pillow, pyproj."""
import json,csv,io,base64
from pathlib import Path
from datetime import datetime,timezone
import numpy as np
from PIL import Image
from pyproj import Transformer
P=Path(__file__).resolve().parent
def j(path):return json.loads((P/path).read_text())
def rows(path):return list(csv.DictReader((P/path).open()))
def png(a):
 f=io.BytesIO();Image.fromarray(a.astype('uint8')).save(f,format='PNG',optimize=True);return 'data:image/png;base64,'+base64.b64encode(f.getvalue()).decode()
# Colors correspond to the legend intervals in the viewer; transparent = missing.
COL={'rain':['#f3f4f1','#d4ece0','#83c6b0','#398e91','#386ea1','#b06e27','#a33445'],'forecast':['#46617e','#829cb3','#c5d4df','#e9edf1','#ffe199','#f2a24c','#b84043']}
def rgba(a,bins,which):
 out=np.zeros((*a.shape,4),np.uint8); ix=np.digitize(a,bins)
 for i,c in enumerate(COL[which]):
  m=(ix==i)&np.isfinite(a);out[m]=[int(c[k:k+2],16) for k in (1,3,5)]+[255]
 return out
def clock(t):
 if not t:return ''
 return t[11:19]
def freeze():
 a=np.load(P/'rain/derived/rainfall-native-crops.npz')
 bounds=[-84.71,33.54,-84.04,34.23] # fixed Atlas viewport (indices are native for MRMS)
 W,S,E,N=bounds
 jj=(a['lon']>W)&(a['lon']<E);ii=(a['lat']>S)&(a['lat']<N)
 assert np.allclose([a['lon'][jj][0]-.005,a['lat'][ii][-1]-.005,a['lon'][jj][-1]+.005,a['lat'][ii][0]+.005],bounds)
 # Native HRRR Lambert cell containing each display pixel; no bilinear smoothing.
 # Recover native affine from projected center spacings; enforce near-regular projected lattice.
 xx=np.linspace(W,E,135)[:-1]+(E-W)/(134*2);yy=np.linspace(N,S,139)[:-1]+(S-N)/(138*2)
 lx,ly=np.meshgrid(xx,yy);ff={}
 meta=j('forecast/forecast_sources.json')
 for h in ('12','15'):
  z=np.load(P/f'forecast/fields_{h}z.npz');tr=Transformer.from_crs(4326,meta[h]['original_gdal_dataset_wkt'],always_xy=True)
  X,Y=tr.transform(z['lon'],z['lat']);x,y=tr.transform(lx,ly)
  dx=np.median(np.diff(X,axis=1));dy=np.median(np.diff(Y,axis=0))
  assert abs(dx-3000)<1 and abs(dy+3000)<1 and np.abs(Y-Y[:,0:1]).max()<2 and np.abs(X-X[0:1,:]).max()<2
  col=np.floor((x-X[0,0])/dx+.5).astype(int);row=np.floor((y-Y[0,0])/dy+.5).astype(int)
  assert col.min()>=0 and row.min()>=0 and col.max()<X.shape[1] and row.max()<X.shape[0]
  fld=z['17_20_surplus'][row,col];ff[h]={'img':png(rgba(fld,[-3,-2,-1,0,.5,1],'forecast')),'cutoff':clock(meta[h]['decision_utc']),'snapshot':clock(meta[h]['ffg_snapshot'])}
 rain=[]
 key='RadarOnly_QPE_15M'
 for f,v,p in zip(a[key],a[key+'_valid'],a[key+'_archive']):
  if p:
   if not rain: last=np.full(f[ii][:,jj].shape,np.nan)
   valid_minutes=int(v[11:13])*60+int(v[14:16]); crop=f[ii][:,jj]
   # Every qualifying quarter-hour in this archive is present before the next one posts.
   if rain: assert p>rain[-1]['absolute_post'] and v>rain[-1]['absolute_valid']
   last[np.isfinite(crop)&(crop>=6.35)]=valid_minutes
   since=valid_minutes-last; hits=np.isfinite(since)
   ages=np.digitize(np.nan_to_num(since,nan=1e6),[15,30,60,90])
   colors=['#016a74','#30979b','#76bab0','#bcdbca','#eff1e9'];pic=np.zeros((*crop.shape,4),np.uint8)
   for idx,c in enumerate(colors):
    pic[(ages==idx)&hits]=[int(c[k:k+2],16) for k in (1,3,5)]+[255]
   pic[~hits&np.isfinite(crop)]=[239,241,233,255]
   rain.append({'history':png(pic),'absolute_post':str(p),'absolute_valid':str(v),'img':png(rgba(f[ii][:,jj]/25.4,[.01,.10,.25,.50,.75,1.0],'rain')),'v':clock(v),'p':clock(p)})
 g=[{'id':r['site'],'nm':r['name'],'v':clock(r['valid_utc']),'p':clock(r['last_modified_utc']),'day':r['last_modified_utc'][:10],'val':float(r['stage_ft'])} for r in rows('impact/gauge_stage.csv') if r['valid_utc'].startswith('2026-12-04')]
 reports=rows('impact/reports.csv'); warnings=j('impact/warning_polygons.geojson')['features']
 return dict(bounds=bounds,fore=ff,rain=rain,basins=j('ground/huc12_basins.geojson')['features'],gauges=j('impact/gauge_summary.json'),stages=g,reports=[{'nm':r['location'],'lon':float(r['lon']),'lat':float(r['lat']),'v':clock(r['impact_valid_utc']),'p':r['bulletin_issue_utc']} for r in reports],
   warnings=[dict(geom=r['geometry'],v=clock(r['properties']['issued_utc']),n=r['properties']['event']) for r in warnings])
if __name__=='__main__':
 raw=(P/'replay-template.html').read_text(); data=freeze()
 (P/'atlanta-desk-replay.html').write_text(raw.replace('/*DATA*/null',json.dumps(data,separators=(',',':')).replace('</','<\\/')))
