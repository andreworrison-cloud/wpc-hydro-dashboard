from pathlib import Path
import numpy as np,csv,json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap,BoundaryNorm
from matplotlib.lines import Line2D
P=Path(__file__).parent;D=json.load(open(P/'data.json'));p=D['palette'];fig,axs=plt.subplots(2,4,figsize=(15.8,9),facecolor='#f3f6f7');cols=p['qcolors'];norm=BoundaryNorm([-0.001]+p['qcuts']+[100],len(cols));cmap=ListedColormap(cols);cmap.set_bad('#d6dde2');ag=ListedColormap(['#e7e8e3','#2466ad','#db842e','#922651']);ag.set_bad('#aebbc7');an=BoundaryNorm([-.5,.5,1.5,2.5,3.5],4)
for row,k in enumerate(['la-20261201','atl-20261204']):
 c=next(c for c in D['cases'] if c['id']==k);z=np.load(P/(k+'-comparison.npz'));x,dx,_,y,_,dy=z['transform'];h,w=z['common'].shape;ext=[x,x+dx*w,y+dy*h,y];
 for j,(field,title) in enumerate([('hrrr','HRRR'),('rrfs','RRFS'),('observed','MRMS Pass 2'),('categories','Guidance comparison')]):
  ax=axs[row,j];a=z[field];a=np.where(z['common'],a,np.nan);im=ax.imshow(a,extent=ext,origin='upper',cmap=ag if j==3 else cmap,norm=an if j==3 else norm,interpolation='nearest');ax.set_aspect(1/np.cos(np.deg2rad((ext[2]+ext[3])/2)));ax.set_title(title,loc='left',fontsize=12,fontweight='bold',color='#173b4c');ax.tick_params(labelsize=8);ax.set_xlabel('Longitude' if row==1 else '',fontsize=8);ax.set_ylabel('Latitude' if j==0 else '',fontsize=8)
  for s in D['regions'][c['city']]['sites']:
   g=s['geometry'];polys=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
   for poly in polys:
    for ring in poly:ax.plot(*zip(*ring),color='#192c3e',lw=.55,alpha=.85)
  for r in c['reports']:
   if r['phase']=='evaluation':ax.scatter(float(r['lon']),float(r['lat']),s=21 if r['type']=='DEBRIS FLOW' else 11,marker='^' if r['type']=='DEBRIS FLOW' else 'o',color='#fbd153',edgecolor='#402916',linewidth=.5,zorder=5)
  ax.set_xlim(ext[:2]);ax.set_ylim(ext[2:]);
fig.subplots_adjust(left=.075,right=.98,top=.80,bottom=.20,wspace=.22,hspace=.48)
fig.text(.075,.86,'LOS ANGELES / VENTURA  ·  01 DEC 2026  ·  12–18Z',fontsize=12,fontweight='bold',color='#173b4c')
fig.text(.075,.476,'ATLANTA  ·  04 DEC 2026  ·  17–23Z',fontsize=12,fontweight='bold',color='#173b4c')
cax=fig.add_axes([.08,.105,.63,.023]);cb=fig.colorbar(plt.cm.ScalarMappable(norm=norm,cmap=cmap),cax=cax,orientation='horizontal',ticks=[.1,.25,.5,1,2,3,4,6]);cb.set_label('Six-hour accumulation (inches) · common model, guidance & later observed support',fontsize=10)
cax2=fig.add_axes([.76,.105,.21,.023]);cb2=fig.colorbar(plt.cm.ScalarMappable(norm=an,cmap=ag),cax=cax2,orientation='horizontal',ticks=[0,1,2,3]);cb2.ax.set_xticklabels(['Neither','HRRR','RRFS','Both'],fontsize=8);cb2.set_label('Model QPF above nominal FFG',fontsize=9)
fig.suptitle('H9 research | Two December RRFS-era flood cases\nSame model initialization within each case · later verification, not alert guidance',y=.985,fontsize=19,fontweight='bold',color='#173b4c');fig.text(.5,.025,'Gray: no common eligible support. Gold circle: later flood report; triangle: debris flow report. Dark lines: reviewed monitored drainages. Report locations are not verified source basins.',ha='center',fontsize=9,color='#536c77');fig.savefig(P/'publish/december-comparison.jpg',dpi=200,pad_inches=.2)
