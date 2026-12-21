from pathlib import Path
import csv,json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap,BoundaryNorm
from matplotlib.patches import Polygon
from matplotlib.cm import ScalarMappable
P=Path(__file__).resolve().parent;B=P.parent;O=P/'out'
def rows(n):return list(csv.DictReader(open(O/n)))
plt.rcParams.update({'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False,'font.size':11,'text.color':'#183640','axes.labelcolor':'#183640','xtick.color':'#4a5960','ytick.color':'#4a5960'})
colors=['#f2f5f5','#d2ecf3','#7acbdd','#329cac','#2779b5','#46a359','#f4d54e','#ee9b3d','#d94e45','#923856','#502470'];bounds=[0,.01,.05,.10,.25,.5,.75,1,1.5,2,3,6];cmap=ListedColormap(colors);norm=BoundaryNorm(bounds,len(colors),clip=True)
D=json.load(open(B/'inputs/v4/phase5/publish/data.json'))
G={('bal',s['id']):s['geometry']for s in D['regions']['bal']['sites']}
G.update({(f['properties']['region'],f['properties']['id']):f['geometry'] for f in json.load(open(B/'work/out/new-geometry.json'))['features']})
rr=rows('targeted-basins.csv');cl={x['case']:x for x in rows('targeted-clocks.csv')}
def plotrow(ax,k,reg,site,title):
 z=np.load(O/(k+'-1h.npz'));gt=z['transform'];x,dx,_,y,_,dy=gt;ny,nx=z['common'].shape;ext=[x,x+nx*dx,y+ny*dy,y];q=next(a for a in rr if a['case']==k and a['horizon']=='1'and a['site']==site)
 # use full forecast support in map; observed has independent coverage. Overlay only sampled gauge basins.
 for a,key,label in zip(ax,['stationary','motion','hrrr','blend','observed'],['Stationary radar','Moving radar','HRRR t−2h','50/50 first-hour blend','Observed radar QPE']):
  a.imshow(z[key],extent=ext,cmap=cmap,norm=norm,interpolation='nearest',origin='upper')
  for (r,s),g in G.items():
   if r!=reg:continue
   for poly in g['coordinates']if g['type']=='MultiPolygon'else[g['coordinates']]:
    a.add_patch(Polygon(poly[0],closed=True,facecolor='none',edgecolor='#822831'if s==site else '#3c464a',linewidth=2 if s==site else .45,zorder=5))
  b=[p for p in G[reg,site]['coordinates'][0]] if G[reg,site]['type']=='Polygon' else G[reg,site]['coordinates'][0][0]
  xy=np.asarray(b).mean(axis=0);a.plot(*xy,marker='o',ms=3,color='#922831',zorder=6)
  box=next(c['box']for c in F['targeted']if c['id']==k);a.set_xlim(box[0],box[2]);a.set_ylim(box[1],box[3]);a.set_aspect(1/np.cos(np.deg2rad(xy[1])));a.set_title(label+'\n'+f"{float(q[key]):.2f} in in highlighted basin",fontsize=10,fontweight='bold')
  a.tick_params(labelsize=7);a.grid(alpha=.1)
 ax[0].set_ylabel(title,fontsize=10,fontweight='bold')
 return q
F=json.load(open(P/'frozen.json'))
fig,ax=plt.subplots(2,5,figsize=(18,8.3),dpi=210,layout='constrained');fig.set_facecolor('#f7f9fa');fig.get_layout_engine().set(rect=(0,.07,1,.92))
plotrow(ax[0],'bal-071418','bal','USGS-01583800','Baltimore\n14 Jul 2025\n22–23 UTC')
plotrow(ax[1],'stl-20240716','stl','USGS-07005000','St Louis\n16 Jul 2024\n16–17 UTC')
cb=fig.colorbar(ScalarMappable(norm=norm,cmap=cmap),ax=ax,orientation='horizontal',fraction=.055,pad=.035,ticks=bounds[:-1]);cb.set_label('One-hour basin rainfall field (inches); red outline = highlighted drainage')
fig.suptitle('H9 research • Where will the rainfall go in the next hour?\nBaltimore flash response and independent St Louis event date',fontsize=19,fontweight='bold')
fig.text(.015,.018,'Forecast fields as of the specified archive clocks; observed radar QPE is later verification. No operational receipt or alert. No extrapolation into missing data.',fontsize=11,color='#526872')
fig.savefig(O/'rainfall-replay.jpg',bbox_inches='tight',pad_inches=.25);plt.close(fig)
r=rows('targeted-rain-metrics.csv');b=rows('broad-metrics.csv')
fig,ax=plt.subplots(1,2,figsize=(13.8,6.2),dpi=190,layout='constrained');fig.set_facecolor('#f5f8fa');fig.get_layout_engine().set(rect=(0,.08,1,.93))
for a in ax:a.set_facecolor('#f5f8fa');a.grid(axis='y',alpha=.2);a.set_axisbelow(True)
for h,off,c in [('1',-.18,'#14858b'),('3',.18,'#c87637')]:
 ms=['stationary','motion','hrrr','blend'];v=[float(next(x['mean_abs_error_in']for x in r if x['case']=='all'and x['horizon']==h and x['method']==m))for m in ms]
 ax[0].bar(np.arange(4)+off,v,.36,color=c,label=h+'h')
 ms=['qpf','gauge','rain_gauge','rain_gauge_qpf','rain_gauge_qpf_landscape'];v=[float(next(x['mean_log_abs']for x in b if x['horizon']==h and x['model']==m))for m in ms]
 ax[1].bar(np.arange(5)+off,v,.36,color=c,label=h+'h')
ax[0].set_title('Future rainfall • 8 shifts / 89 and 81 basin-shifts',fontweight='bold');ax[0].set_ylabel('Case-balanced basin MAE (inches)');ax[0].set_xticks(range(4),['Stationary','Moving radar','HRRR t−2h','Blend']);ax[1].set_title('Hydrologic response • 12 shifts / 10 regions',fontweight='bold');ax[1].set_ylabel('Region-balanced mean absolute log error');ax[1].set_xticks(range(5),['QPF','Stream','Rain +\nstream','+ QPF','+ Landscape'])
for a in ax:a.legend(frameon=False)
fig.suptitle('H9 forecast research • Rainfall prediction and stream response are distinct tests',fontsize=16,fontweight='bold')
fig.text(.02,.018,'Lower is better. Rainfall verified against later radar QPE; discharge against approved USGS values. Small selected archived samples, not operational skill.',fontsize=10,color='#526872')
fig.savefig(O/'nowcast-benchmarks.jpg',bbox_inches='tight',pad_inches=.25);plt.close(fig)
