from pathlib import Path
import csv,json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm,ListedColormap
from matplotlib.collections import PatchCollection
from matplotlib.patches import Polygon
from datetime import datetime
P=Path(__file__).resolve().parent; B=P.parent; O=P/'out'
r=list(csv.DictReader(open(O/'metrics.csv')));pr=list(csv.DictReader(open(O/'predictions.csv')))
def metric(e,h,m):return float(next(x for x in r if x['experiment']==e and x['horizon']==str(h)and x['model']==m)['mean_log_abs'])
plt.rcParams.update({'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False,'font.size':11,'text.color':'#193640','axes.labelcolor':'#193640','xtick.color':'#374e59','ytick.color':'#374e59'})
fig,ax=plt.subplots(1,2,figsize=(14,6.4),dpi=180,layout='constrained'); fig.set_facecolor('#f5f8fa')
for a in ax:a.set_facecolor('#f5f8fa');a.grid(axis='y',alpha=.17);a.set_axisbelow(True)
for a,typ,title,ms,labels in [(ax[0],'radar','Observed rainfall + prior stream response',['rain15','rain30','rain60','rain180','persistence','rain_persist','rain_persist_landscape'],['15m','30m','60m','3h','Stream\nonly','All rain\n+ stream','+ landscape']), (ax[1],'nominal','Forecast / nominal FFG (late archive)',['qpf','nominal_ffg_ratio','nominal_ratio_area','nominal_ratio_landscape','nominal_ratio_persist','nominal_ratio_persist_landscape'],['QPF','QPF/FFG','+ area','+ landscape','Ratio +\nstream','+ landscape'])]:
 x=np.arange(len(ms)); width=.36
 for h,offset,c in [(1,-width/2,'#14858b'),(3,width/2,'#c87637')]:
  a.bar(x+offset,[metric(typ,h,m) for m in ms],width,color=c,label=f'{h}h response')
 a.set_xticks(x,labels,fontsize=9);a.set_ylabel('Region-balanced mean absolute log error (lower is better)');a.set_title(title,fontsize=13,fontweight='bold',pad=15);a.legend(frameon=False)
 a.set_ylim(0,1.85)
fig.suptitle('H9 research • Does landscape information improve response estimates?\nWhole-region holdouts  |  Radar: 39 shifts / 12 regions   •   Nominal forecast: 14 shifts / 10 regions',fontsize=16,fontweight='bold')
fig.get_layout_engine().set(rect=(0,.065,1,.935));fig.text(.02,.018,'Approved discharge at retrieval; archive clocks are not receipts. No flood probabilities or prospective skill. FFG archival modification is later than every nominal decision.',fontsize=10,color='#526872')
fig.savefig(O/'benchmark.jpg',bbox_inches='tight',pad_inches=.25);plt.close(fig)
# Two fixed named example regions; show all eligible gauge basins within chosen decision, no interpolated field.
D=json.load(open(B/'inputs/v4/phase5/publish/data.json')); G=json.load(open(B/'work/out/new-geometry.json'))['features']
geom={('bal',s['id']):s['geometry']for s in D['regions']['bal']['sites']}
geom.update({(f['properties']['region'],f['properties']['id']):f['geometry']for f in G})
cols=['#e7eceb','#76c7be','#168b88','#f1b550','#d45b43','#89294c'];bounds=[0,.01,1,10,30,100,1000]
cm=ListedColormap(cols); norm=BoundaryNorm(bounds,len(cols))
from matplotlib.cm import ScalarMappable
fig,ax=plt.subplots(2,2,figsize=(12.3,9.3),dpi=190,layout='constrained');fig.set_facecolor('#f5f8fa')
for i,(case,decision,rg,title,highlight) in enumerate([('bal-071418','2025-07-14T22:00:00Z','bal','Baltimore • 14 Jul 2025, 22Z','USGS-01583800'),('stl-20220726','2022-07-26T10:00:00Z','stl','St Louis • 26 Jul 2022, 10Z','USGS-07005000')]):
 a=[x for x in pr if x['case']==case and x['decision']==decision and x['experiment']=='radar'and x['horizon']=='1'];a=sorted(a,key=lambda r:float(r['area']),reverse=True)
 for j,(key,lab) in enumerate([('rain_persist_landscape','Research estimate (held-out region)'),('rise','Approved subsequent 1h rise')]):
  p=ax[i,j];p.set_facecolor('#e8eff2')
  for x in a:
   g=geom[rg,x['site']]
   for poly in g['coordinates'] if g['type']=='MultiPolygon'else[g['coordinates']]:
    p.add_patch(Polygon(poly[0],closed=True,facecolor=cm(norm(float(x[key]))),edgecolor='#ad223d'if x['site']==highlight else '#354b59',linewidth=2.5 if x['site']==highlight else .55,zorder=3 if x['site']==highlight else 2))
  z=next(x for x in a if x['site']==highlight);g=geom[rg,highlight];xy=np.array(g['coordinates'][0]if g['type']=='Polygon'else g['coordinates'][0][0]);pt=xy.mean(axis=0)
  p.annotate(f"{float(z[key]):.1f}",pt,xytext=(8,15),textcoords='offset points',fontsize=10,fontweight='bold',arrowprops={'arrowstyle':'-','color':'#102f35'},bbox={'boxstyle':'round,pad=.2','fc':'white','ec':'#ad223d'},zorder=5)
  p.autoscale_view();p.set_aspect(1/np.cos(np.deg2rad(pt[1])));p.set_title(title+'\n'+lab,fontsize=11.5,fontweight='bold');p.set_xlabel('Longitude');p.set_ylabel('Latitude');p.tick_params(labelsize=8)
  p.grid(alpha=.18)
cb=fig.colorbar(ScalarMappable(norm=norm,cmap=cm),ax=ax,orientation='horizontal',fraction=.055,pad=.04,ticks=[.005,.5,5.5,20,65,550]);cb.ax.set_xticklabels(['<0.01','0.01–1','1–10','10–30','30–100','100+']);cb.set_label('Positive discharge rise (cfs / mi²); selected gauge basins only; overlaps shown smallest on top')
fig.suptitle('H9 • Why a research estimate is not an alert\nSame basin coverage, two historical decision times',fontweight='bold',fontsize=17)
fig.get_layout_engine().set(rect=(0,.055,1,.945));fig.text(.015,.015,'Red outline = Long Quarter Branch (Baltimore) / Maline Creek (St Louis). Only approved 15-min-chain outcomes. Blank space is unassessed; no operational lead or receipt.',fontsize=9,color='#526872')
fig.savefig(O/'response-examples.jpg',bbox_inches='tight',pad_inches=.28);plt.close(fig)
