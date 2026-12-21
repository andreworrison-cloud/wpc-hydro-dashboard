from pathlib import Path
import csv,json, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm,ListedColormap
from matplotlib.collections import LineCollection
P=Path(__file__).resolve().parent;O=P/'out';C=json.load(open(P/'frozen.json'))['cases'];G=json.load(open(P/'geometry.json'))['features']
colors=['#f3f6f5','#d2ecf3','#7acbdd','#329cac','#2779b5','#46a359','#f4d54e','#ee9b3d','#d94e45','#923856','#502470']; bounds=[0,.01,.05,.10,.25,.5,.75,1,1.5,2,3,6]; cmap=ListedColormap(colors);cmap.set_bad('#a0a8ab'); norm=BoundaryNorm(bounds,len(colors),clip=True)
fig,axs=plt.subplots(3,3,figsize=(12.5,10.5),layout='constrained');fig.patch.set_facecolor('#f4f7fa');fig.suptitle('H9 | Regional transfer · 1-hour rainfall and lightning context',fontsize=19,fontweight='bold',color='#173542');
def rings(g):
 if g['type']=='Polygon':return g['coordinates']
 if g['type']=='MultiPolygon':return [r for p in g['coordinates'] for r in p]
 return []
for i,c in enumerate(C[::2]):
 k=c['id'];w,s,e,n=c['box'];z=np.load(O/f'{k}-1h.npz');x,dx,_,y,_,dy=z['transform'];ny,nx=z['blend'].shape
 for j,(key,title) in enumerate([('motion','Radar motion'),('blend','Fixed radar–HRRR blend'),('pass2','Later MRMS Pass 2')]):
  ax=axs[i,j];im=ax.imshow(z[key],extent=[x,x+nx*dx,y+ny*dy,y],origin='upper',cmap=cmap,norm=norm,interpolation='nearest');ax.set(xlim=(w,e),ylim=(s,n),aspect=1/np.cos(np.deg2rad((s+n)/2)));ax.set_title(title if i==0 else '',fontsize=11,fontweight='bold');ax.tick_params(labelsize=7)
  ax.add_collection(LineCollection([r for f in G if f['properties']['region']==c['region'] for r in rings(f['geometry'])],colors='#173542',lw=.7))
  if j<2:
   for tag,color in [('glm_previous','#e59a20'),('glm_latest','#9a39b1')]:
    a=z[tag];ax.scatter(a[:,0],a[:,1],s=7,c=color,edgecolors='white',linewidths=.2,alpha=.8,clip_on=True)
  if j==0:ax.set_ylabel(['Connecticut · Aug 18 2024 18Z','Vermont · Jul 30 2024 06Z','Phoenix · Aug 26 2025 00Z\nmap-only'][i],fontsize=10,fontweight='bold')
  if j==2:ax.text(.98,.02,'VERIFICATION',transform=ax.transAxes,ha='right',va='bottom',fontsize=7,color='white',bbox={'facecolor':'#183b4b','pad':3,'edgecolor':'none'})
cb=fig.colorbar(im,ax=axs,orientation='horizontal',fraction=.055,pad=.025,spacing='uniform',ticks=bounds);cb.set_label('1-hour rainfall (inches) · GLM flash centroids: amber earlier 10 min, purple latest 10 min · gray unavailable',fontsize=10);fig.savefig(O/'H9-Transfer-Maps.png',dpi=200);plt.close(fig)
r=list(csv.DictReader(open(O/'metrics.csv')));fig,ax=plt.subplots(1,2,figsize=(10.5,4.8),layout='constrained');fig.patch.set_facecolor('#f4f7fa');fig.suptitle('H9 | Event-only basin rainfall error',fontsize=17,fontweight='bold',color='#173542');names=['Stationary','Radar motion','HRRR','Fixed blend','Local motion','Local blend'];cc=['#6e8490','#258e9e','#8b929b','#c27946','#4e9d75','#9275b1'];
for a,h in zip(ax,['1','3']):
 sub=[x for x in r if x['horizon']==h and x['group']=='event'];vals=[float(x['mae']) for x in sub];a.barh(names,vals,color=cc);a.invert_yaxis();a.set_xlim(0,1.2);a.set_xlabel('Mean absolute error (inches)');a.set_title(f'{h} h · {sub[0]["n"]} basin-windows, 2 events');a.grid(axis='x',alpha=.2);a.set_axisbelow(True)
 for i,v in enumerate(vals):a.text(v+.02,i,f'{v:.2f}',va='center',fontsize=9)
fig.savefig(O/'H9-Transfer-Errors.png',dpi=180);plt.close(fig)
