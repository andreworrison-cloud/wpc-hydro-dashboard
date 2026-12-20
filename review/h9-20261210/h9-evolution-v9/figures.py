from pathlib import Path
import json,csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap,BoundaryNorm
from matplotlib.patches import Polygon
from matplotlib.cm import ScalarMappable
from osgeo import ogr,osr
P=Path(__file__).resolve().parent;B=P.parent;O=P/'out'
v={'__file__':str(B/'nowcast/targeted.py')};s=(B/'nowcast/targeted.py').read_text();exec(s[:s.index('res=[];cases=[]')],v)
G=v['geom'];f=json.load(open(P/'frozen.json'));C=f['prior']+f['new_events']+json.load(open(P/'controls.json'))['cases'];rows=list(csv.DictReader(open(O/'opportunities.csv')))
plt.rcParams.update({'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False,'font.size':11,'text.color':'#183640','axes.labelcolor':'#183640','xtick.color':'#4a5960','ytick.color':'#4a5960'})
rain=['#f3f6f5','#d2ecf3','#7acbdd','#329cac','#2779b5','#46a359','#f4d54e','#ee9b3d','#d94e45','#923856','#502470'];rb=[0,.01,.05,.10,.25,.5,.75,1,1.5,2,3,6];cmp=ListedColormap(rain);cmp.set_bad('#9ba2a6');norm=BoundaryNorm(rb,len(rain),clip=True)
scl=['#7f183b','#bd4547','#eaa26b','#f7f3e9','#91c7c6','#3c819e','#143e6c'];sbn=[-3,-1,-.5,-.25,.25,.5,1,3];sc=ListedColormap(scl);sc.set_bad('#9ba2a6');sn=BoundaryNorm(sbn,len(scl),clip=True)
states=ogr.Open('/vsizip/'+str(P/'raw/states.zip'));sl=states.GetLayer(0);sr=sl.GetSpatialRef().Clone();sr.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);dest=osr.SpatialReference();dest.ImportFromEPSG(4326);dest.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);tx=osr.CoordinateTransformation(sr,dest)
def draw(a,c,z,key,sid):
 w,s,e,n=c['box'];x,dx,_,y,_,dy=z['transform'];ny,nx=z['hrrr'].shape;ext=[x,x+nx*dx,y+ny*dy,y]
 a.imshow(z[key],extent=ext,cmap=sc if key=='spread'else cmp,norm=sn if key=='spread'else norm,interpolation='nearest',origin='upper')
 clip=ogr.CreateGeometryFromWkt(f'POLYGON(({w} {s},{w} {n},{e} {n},{e} {s},{w} {s}))');sl.ResetReading()
 for st in sl:
  g=st.GetGeometryRef().Clone();g.Transform(tx)
  if not g.Intersects(clip):continue
  j=json.loads(g.Intersection(clip).ExportToJson())
  for p in (j['coordinates'] if j['type']=='MultiPolygon' else [j['coordinates']] if j['type']=='Polygon' else []):
   a.add_patch(Polygon(p[0],closed=True,fill=False,edgecolor='#263a43',linewidth=.7,zorder=3))
 for s1 in c['sites']:
  g=G[c['region'],s1]
  for p in g['coordinates']if g['type']=='MultiPolygon'else[g['coordinates']]:
   a.add_patch(Polygon(p[0],closed=True,fill=False,edgecolor='#7f183b'if s1==sid else '#344750',linewidth=1.8 if s1==sid else .4,zorder=4))
 a.set_xlim(w,e);a.set_ylim(s,n);a.set_aspect(1/np.cos(np.deg2rad((n+s)/2)));a.tick_params(labelsize=7);a.grid(alpha=.08)
fig,axs=plt.subplots(4,5,figsize=(17,14),dpi=200);fig.set_facecolor('#f7f9fa');fig.subplots_adjust(left=.07,right=.98,bottom=.12,top=.91,wspace=.22,hspace=.24)
selected=[('bal-071418','USGS-01583800','Baltimore · 14 Jul 2025\nLong Quarter Branch'),('stl-20240716','USGS-07005000','St Louis · 16 Jul 2024\nMaline Creek'),('hou-20240502-14','USGS-08076180','Houston · 2 May 2024\nGarners Bayou'),('tpa-20240805-02','USGS-02301750','Tampa · 5 Aug 2024\nDelaney Creek')]
for ax,(k,sid,tit) in zip(axs,selected):
 c=next(c for c in C if c['id']==k);z=np.load(O/f'{k}-1h.npz');r=next(r for r in rows if r['case']==k and r['site']==sid and r['horizon']=='1'and r['reference']=='pass2')
 for a,key,label in zip(ax,['motion','growth','hrrr','blend','pass2'],['Moving radar','Growth correction','HRRR t−2h','Fixed blend','Later multisensor QPE']):
  draw(a,c,z,key,sid);val=r[key]if key!='pass2'else r['observed'];a.set_title(label+' · '+f'{float(val):.2f} in',fontsize=10,fontweight='bold')
 ax[0].set_ylabel(tit,fontsize=10,fontweight='bold')
fig.suptitle('H9 • Where could evolving rainfall affect susceptible basins?\nOne-hour replay | Growth residual can help or harm',fontsize=19,fontweight='bold')
cb=fig.add_axes([.22,.060,.56,.014]);fig.colorbar(ScalarMappable(cmap=cmp,norm=norm),cax=cb,orientation='horizontal',ticks=rb[:-1],extend='max').set_label('Rainfall accumulation (inches) · highlighted basin outline')
fig.text(.02,.009,'Historical research only. Pass 2 is later verification. Basin means on all-candidate common support. Dark state boundaries; gray = unavailable.',fontsize=9,color='#526872')
fig.savefig(O/'evolution-maps.jpg',bbox_inches='tight',pad_inches=.19);plt.close(fig)
m=list(csv.DictReader(open(O/'metrics.csv')));d=list(csv.DictReader(open(O/'disagreement.csv')))
fig,ax=plt.subplots(1,2,figsize=(13,6),dpi=210,layout='constrained');fig.set_facecolor('#f7f9fa');fig.get_layout_engine().set(rect=(0,.10,1,.83))
meth=['stationary','motion','hrrr','blend','growth','adaptive'];x=np.arange(len(meth))
for h,off,col in [('1',-.18,'#13818a'),('3',.18,'#c97836')]:
 z=[next(v for v in m if v['reference']=='pass2'and v['horizon']==h and v['group']=='all'and v['method']==k)for k in meth];ax[0].bar(x+off,[float(r['mae_in'])for r in z],.35,label=h+' h',color=col)
ax[0].set_xticks(x,['Stationary','Moving\nradar','HRRR','Fixed\nblend','Growth','Adaptive']);ax[0].set_title('All 12 shifts · 150 / 115 basin-shifts',fontweight='bold');ax[0].set_ylabel('Case-balanced rainfall MAE (inches)');ax[0].legend(frameon=False);ax[0].grid(axis='y',alpha=.15)
z=[next(r for r in d if r['reference']=='pass2'and r['group']=='all'and r['high']==h)for h in ['False','True']]
ax[1].bar([0,1],[float(r['mean_blend_abs'])for r in z],color=['#65a3a1','#cf8240'],width=.55)
ax[1].set_xticks([0,1],['Spread <0.25 in\n98 basin-shifts','Spread ≥0.25 in\n52 basin-shifts']);ax[1].set_ylabel('Mean absolute blend error (inches)');ax[1].set_title('1-hour forecast disagreement',fontweight='bold');ax[1].grid(axis='y',alpha=.15)
for i,r in enumerate(z):ax[1].text(i,float(r['mean_blend_abs'])+.013,f"{float(r['mean_blend_abs']):.3f}",ha='center',fontweight='bold',fontsize=12)
ax[1].set_ylim(0,.36)
fig.suptitle('H9 • Retrospective comparison against multisensor Pass 2',fontsize=18,fontweight='bold')
fig.text(.02,.02,'Growth underperforms the fixed blend in aggregate. High disagreement is associated with larger absolute error; low disagreement does not guarantee accuracy. No probability or alert skill.',fontsize=9,color='#526872')
fig.savefig(O/'evolution-benchmarks.jpg',bbox_inches='tight',pad_inches=.22);plt.close(fig)
