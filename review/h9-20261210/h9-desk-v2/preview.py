"""Static, actual-data review figures for the synchronized HTML maps."""
from pathlib import Path
import json,base64,io,math
from datetime import datetime,timedelta
from matplotlib import pyplot as plt,colors,patches
from matplotlib.path import Path as MP
from matplotlib.patches import PathPatch
from PIL import Image
import numpy as np
P=Path(__file__).parent;D=json.loads((P/'data.json').read_text())
ink='#173647';teal='#087880';muted='#536c77';gold='#a95910'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'text.color':ink,'axes.labelcolor':ink,'xtick.color':muted,'ytick.color':muted,'axes.edgecolor':'#92a7af'})
def pg(g,**kw):
 v=[];c=[]
 for poly in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates']):
  for r in poly:v+=r;c+=[MP.MOVETO]+[MP.LINETO]*(len(r)-2)+[MP.CLOSEPOLY]
 return PathPatch(MP(np.array(v),c),**kw)
def t(s):return datetime.fromisoformat(s.replace('Z','+00:00'))
def rain(c,b,n,minute):
 now=t(c['start'])+timedelta(minutes=minute);j=max((i for i,q in enumerate(c['quarters']) if q['published'] and t(q['published'])<=now and t(q['valid'])<=now),default=-1)
 if j+1<n or (now-t(c['quarters'][j]['valid'])).total_seconds()>1800:return None
 if any(not q['published'] or t(q['published'])>now for q in c['quarters'][j-n+1:j+1]):return None
 return b['values'][str(n)][j][0]
soilcols=['#f5f1d8','#d9ead0','#9dd7b4','#53b9a3','#187e8e','#225479'];soilcuts=[40,60,75,85,95]
def tile(ax,im,gt,shape):
 a=np.asarray(Image.open(io.BytesIO(base64.b64decode(im.split(',',1)[1]))).convert('RGBA'))
 x,dx,_,y,_,dy=gt;ny,nx=shape
 ax.imshow(a,extent=[x,x+nx*dx,y+ny*dy,y],interpolation='nearest',zorder=0)
def map_(ax,c,field,minute=120,sid=None):
 r=D['regions'][c['city']];w,s,e,n=r['box'];ss=[x for x in r['sites']if x['cohort']=='large'];ax.set_facecolor('#e9eff2')
 f=c['forecastGroup'];win=f['windows']['6-6']
 if field=='qpf':tile(ax,win['qimage'],f['grid'],f['shape'])
 if field=='surplus':tile(ax,win['simage'],f['grid'],f['shape'])
 if field=='pass2':p=c['pass2tile'];tile(ax,p['image'],p['grid'],p['shape'])
 for st in D['states']:ax.add_patch(pg(st['geometry'],fc='none',ec='#657d89',lw=.7,zorder=1))
 for st in ss:
  b=c['basins'][st['id']];v=b['soil'];sel=st['id']==sid
  ax.add_patch(pg(st['geometry'],fc=soilcols[np.searchsorted(soilcuts,v,side='right')]if field=='ground'and v is not None else '#d3dfe2'if field=='ground'else'none',ec=gold if sel else '#284f5c',lw=2 if sel else .85,zorder=2))
  if field=='ground':
   rv=rain(c,b,1,minute);size=20 if rv is None else [15,35,65,110,170][np.searchsorted([.01,.1,.25,.5],rv,side='right')]
   ax.scatter(*st['point'],s=size,fc='#fff8ed'if rv is not None else '#a8b6bc',ec='#ad5128'if rv is not None else '#718391',lw=1.5,zorder=4)
  elif sel:ax.scatter(*st['point'],s=30,fc=gold,ec='white',lw=.6,zorder=4)
 if field=='pass2':
  for r in c.get('reports',[]):
   if r['phase']=='evaluation':ax.scatter(float(r['lon']),float(r['lat']),marker='*',s=60,fc='#ffd354',ec='#79471b',lw=.6,zorder=5)
 ax.set(xlim=(w,e),ylim=(s,n),aspect=1/math.cos(math.radians((s+n)/2)));ax.tick_params(labelsize=8)
 name={'ground':'Ground + 15-minute radar burst','qpf':'Frozen HRRR six-hour rainfall','surplus':'Signed QPF − FFG (later review)','pass2':'Later six-hour MRMS Pass 2'}[field]
 ax.set_title(name,loc='left',weight='bold',fontsize=11)
def lb(f,ax,cols,lab):
 ax.set_axis_off()
 for i,(co,l)in enumerate(zip(cols,lab)):
  x=i/len(cols);ax.add_patch(patches.Rectangle((x,.48),1/len(cols),.38,transform=ax.transAxes,fc=co,ec='white',lw=.6));ax.text(x+.5/len(cols),.44,l,transform=ax.transAxes,ha='center',va='top',fontsize=8)
def figure():
 f,axs=plt.subplots(2,4,figsize=(19,10.4),facecolor='#f1f5f7');f.subplots_adjust(left=.055,right=.985,bottom=.205,top=.79,hspace=.39,wspace=.20)
 f.text(.055,.95,'WPC  /  H9 EXPERIMENTAL RESEARCH   ·   TWO-PART DESK VIEW',fontsize=13,weight='bold',color=teal)
 f.text(.055,.898,'Landscape conditions remain visible through forecast misses',fontsize=24,weight='bold')
 f.text(.055,.855,'Same geographic extent and watershed outlines across each row  •  Historical archive clocks, not operational receipts',fontsize=12,color=muted)
 for i,(key,minute,sid,label)in enumerate([('kc-071706',180,'USGS-06914990','Kansas City · July 17, 2025 · 06–12Z'),('cin-20260717',240,'USGS-03255349','Cincinnati · July 17, 2026 · 18–00Z')]):
  c=next(c for c in D['cases']if c['id']==key)
  for ax,field in zip(axs[i],['ground','qpf','surplus','pass2']):map_(ax,c,field,minute,sid)
  f.text(.055,.817 if i==0 else .474,label+'  |  ground clock '+(t(c['start'])+timedelta(minutes=minute)).strftime('%H:%MZ'),fontsize=11,weight='bold',color=teal)
 # custom compact legends aligned to their panels
 y=.087
 for ax,col,lab,title in [(axs[1,0],soilcols,['<40','40–60','60–75','75–85','85–95','≥95'],'Soil saturation (%)'),(axs[1,1],D['palette']['qcolors'],['<.001','.001','.1','.25','.5','1','2','3','4','≥6'],'Forecast rain (in)'),(axs[1,2],D['palette']['scolors'],['<−4','−4','−2','−1','−.5','~0','.01','.5','1','2','≥4'],'Signed surplus (in)'),(axs[1,3],D['palette']['qcolors'],['<.001','.001','.1','.25','.5','1','2','3','4','≥6'],'Observed rain (in)')]:
  pos=ax.get_position();a=f.add_axes([pos.x0,y,pos.width,.055]);a.set_title(title,loc='left',fontsize=10,weight='bold',pad=0);lb(f,a,col,lab)
 f.text(.055,.052,'Gold watershed = selected drainage. Orange circles = recent basin-average rain (size increases with depth). Yellow stars = later reported flood locations.',fontsize=10,color=muted)
 f.text(.055,.026,'Nominal FFG archived after both shifts; surplus is later review only. Blank areas have no eligible coverage. No susceptibility weights, probability, or alert threshold.',fontsize=10,color=muted)
 f.savefig(P/'desk-preview.jpg',dpi=155,pil_kwargs={'quality':92});plt.close(f)
if __name__=='__main__':figure()
