"""Plot common-support 6h fields: observed retrospective reports shown for orientation only."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm,ListedColormap
from matplotlib.lines import Line2D
import numpy as np,json
P=Path(__file__).resolve().parent
d=json.load(open(P.parent/'desk/data.json'))
colors=['#f6f1e5','#d8efe7','#a1dbc3','#51b898','#177eaa','#2b5ba7','#7952a3','#ad4389','#6e1e4f']
cuts=[0,.1,.25,.5,.75,1,1.5,2,3,4]
cmap=ListedColormap(colors);cmap.set_bad('#b5bdc4')
norm=BoundaryNorm(cuts,cmap.N,clip=True)
fig,axs=plt.subplots(2,3,figsize=(13.8,8.65),dpi=150)
fig.patch.set_facecolor('#fff')
navy='#18394d';slate='#496777';ink='#b62f20'
fig.subplots_adjust(left=.075,right=.972,top=.815,bottom=.19,wspace=.11,hspace=.24)
fig.text(.075,.955,'H9  /  FORECAST RAINFALL FORCING     •     FROZEN 2026 FLASH-FLOOD CASES',weight='bold',color='#087c83',fontsize=12)
fig.text(.075,.905,'RRFS adds signal at Zion — with a much broader wet footprint',weight='bold',color=navy,fontsize=20)
fig.text(.075,.865,'Six-hour precipitation on common MRMS grid cells; contours mark amounts above the same nominal RFC guidance.',color=slate,fontsize=11)
def rings(g):
 if g['type']=='Polygon':return g['coordinates']
 if g['type']=='MultiPolygon':return [r for p in g['coordinates'] for r in p]
 return []
for i,(k,city,subtitle) in enumerate([('pit-20260904','Pittsburgh','4 Sep • 00–06Z'),('zio-20260831','Zion / Springdale','31 Aug • 18–00Z')]):
 c=next(c for c in d['cases'] if c['id']==k)
 with np.load(P/(k+'-six-hour.npz')) as z:
  g=z['guidance'];x,dx,_,y,_,dy=z['transform'];ny,nx=g.shape;X=x+(np.arange(nx)+.5)*dx;Y=y+(np.arange(ny)+.5)*dy
  ext=(x,x+nx*dx,y+ny*dy,y)
  for j,(v,title) in enumerate([('hrrr','HRRR'),('rrfs','RRFS'),('observed','MRMS Pass 2')]):
   ax=axs[i,j];a=z[v];m=z['common'];im=ax.imshow(a,extent=ext,origin='upper',cmap=cmap,norm=norm,interpolation='nearest',aspect=1/np.cos(np.deg2rad(Y.mean())))
   pos=np.where(m,(a>g).astype(float),np.nan)
   if np.nanmax(pos)>0 and np.nanmin(pos)<1:ax.contour(X,Y,pos,levels=[.5],colors=[ink],linewidths=.85)
   for st in d['states']:
    for r in rings(st['geometry']):
     ar=np.array(r)
     if ar[:,0].max()<ext[0] or ar[:,0].min()>ext[1] or ar[:,1].max()<ext[2] or ar[:,1].min()>ext[3]:continue
     ax.plot(ar[:,0],ar[:,1],color='#304959',lw=.65,alpha=.9)
   for st in d['regions'][c['city']]['sites']:
    for r in rings(st['geometry']):
     ar=np.array(r);ax.plot(ar[:,0],ar[:,1],color='#223c51',alpha=.7,lw=.5)
   pts=sorted(set((float(r['lon']),float(r['lat'])) for r in c['reports'] if r['phase']=='evaluation'))
   if pts:ax.scatter(*np.array(pts).T,marker='x',s=31,lw=1.5,color='#162d41',zorder=5)
   ax.set(xlim=ext[:2],ylim=ext[2:],title=title if i==0 else '')
   ax.set_xticks(np.round(np.linspace(ext[0]+.13,ext[1]-.13,3),1));ax.set_yticks(np.round(np.linspace(ext[2]+.1,ext[3]-.1,3),1))
   ax.tick_params(length=0,labelsize=8,colors=slate)
   if j:ax.set_yticklabels([])
   for sp in ax.spines.values():sp.set_color('#b6c3cc')
   ax.text(.02,.98,f'{int(np.nansum(pos)):,} positive cells',transform=ax.transAxes,ha='left',va='top',fontsize=9,weight='bold',color=navy,bbox={'boxstyle':'round,pad=.3','facecolor':'white','edgecolor':'none','alpha':.9})
 axs[i,0].set_ylabel(city+'\n'+subtitle,color=navy,weight='bold',fontsize=10)
cax=fig.add_axes([.29,.117,.46,.024]);cb=fig.colorbar(im,cax=cax,orientation='horizontal',ticks=cuts);cb.ax.tick_params(labelsize=9,length=0);cb.outline.set_visible(False);cb.set_label('Six-hour precipitation (inches)',fontsize=10,color=navy)
fig.legend(handles=[Line2D([],[],color=ink,lw=1.5,label='Positive signed surplus'),Line2D([],[],color='#162d41',marker='x',lw=0,markersize=7,label='Later report location'),Line2D([],[],color='#b5bdc4',lw=5,label='Excluded / unknown')],loc='lower center',bbox_to_anchor=(.5,.007),ncol=3,frameon=False,labelcolor=slate,fontsize=10)
fig.text(.075,.048,'Reports are hindsight locations. FFG archive was modified after both events; no original desk receipt inferred.',fontsize=9,color=slate)
fig.savefig(P/'forecast-comparison.jpg',pil_kwargs={'quality':92,'optimize':True})
