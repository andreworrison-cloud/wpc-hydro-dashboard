from pathlib import Path
import json,io,base64,collections
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm, LogNorm
from matplotlib.patches import Polygon,Patch
from matplotlib.collections import PatchCollection
from PIL import Image
from osgeo import gdal
P=Path(__file__).resolve().parent;O=P/'publish';D=json.loads((O/'data.json').read_text());pal=D['palette']
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.titlesize':13,'axes.titleweight':'bold','text.color':'#183542','axes.labelcolor':'#183542','axes.edgecolor':'#b4c3c8','xtick.color':'#47606b','ytick.color':'#47606b'})
region=D['regions']['eat2025'];s=next(s for s in region['sites'] if s['id']=='PF-29410');box=region['box'];aspect=1/np.cos(np.deg2rad(34.2))
def polys(g):return [p[0] for p in (g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']])]
def outline(ax,sites,val=None,cmap=None,norm=None,select=None):
 for s in sites:
  v=val(s) if val else None;face=cmap(norm(v)) if v is not None else '#bdc7cc' if val else 'none'
  for p in polys(s['geometry']):ax.add_patch(Polygon(p,facecolor=face,edgecolor='#425760',lw=.35,hatch='///' if val and v is None else None))
 for s in sites:
  if s['id']==select:
   for p in polys(s['geometry']):ax.add_patch(Polygon(p,facecolor='none',edgecolor='#101c23',lw=2.0,zorder=5))
def mapax(ax,title,box=box):
 ax.set(xlim=(box[0],box[2]),ylim=(box[1],box[3]),aspect=aspect);ax.set_title(title,loc='left',pad=9);ax.tick_params(labelsize=9);ax.set_facecolor('#f0f3f4');ax.set_xticks(np.arange(np.ceil(box[0]*20)/20,box[2],.05));ax.set_yticks(np.arange(np.ceil(box[1]*20)/20,box[3],.05));ax.grid(alpha=.16)
def badge(ax,st,unit):
 ax.text(.02,.03,st,transform=ax.transAxes,ha='left',va='bottom',fontsize=10,fontweight='bold',bbox=dict(facecolor='white',alpha=.9,edgecolor='none',pad=5),zorder=10)
def title(fig,t,sub,foot):
 fig.text(.055,.955,t,fontsize=24,fontweight='bold');fig.text(.055,.916,sub,fontsize=12,color='#47606b');fig.text(.055,.026,foot,fontsize=10,color='#47606b')
c=next(c for c in D['cases']if c['id']=='la-20261201-eat2025');b=c['basins'][s['id']];f=c['forecastGroup']['windows']['6-6'];fb=f['basins'][s['id']]
fig,axs=plt.subplots(2,2,figsize=(14,10));fig.subplots_adjust(left=.075,right=.95,top=.87,bottom=.10,wspace=.23,hspace=.34)
title(fig,'Eaton · one landscape, distinct rainfall evidence','December 1, 2026 12–18 UTC  |  Archived research review  |  Selected drainage 1119','Research only. Historical BAER severity ≠ current runoff or recovery. Nominal FFG archive was modified after the shift; no operational lead or skill inferred.')
ax=axs[0,0];d=gdal.Warp('',str(next((P/'raw').glob('eaton*sbs.tif'))),format='MEM',dstSRS='EPSG:4326',outputBounds=box,xRes=.00033,yRes=.00028,resampleAlg='near');a=d.ReadAsArray();a=np.ma.masked_where(~np.isin(a,[1,2,3,4]),a);x,dx,_,y,_,dy=d.GetGeoTransform();cm=ListedColormap(['#e9eee8','#f3d47b','#e58a44','#a9363d']);cm.set_bad((0,0,0,0));ax.imshow(a,extent=(x,x+dx*d.RasterXSize,y+dy*d.RasterYSize,y),cmap=cm,vmin=.5,vmax=4.5,interpolation='nearest');mapax(ax,'A  ·  Historical soil burn severity (31 m)');outline(ax,region['sites'],select=s['id']);ax.legend(handles=[Patch(color=cm(i),label=v)for i,v in enumerate(['Very low','Low','Moderate','High'])],loc='upper center',bbox_to_anchor=(.5,-.13),ncol=4,frameon=False,fontsize=9);badge(ax,'78.4% moderate + high','')
ax=axs[0,1];cm=ListedColormap(['#5e2e76','#8c55a0','#c389ad','#efb87d','#e0df8b','#95c8b4']);norm=BoundaryNorm([0,16,20,30,40,60,150],cm.N);outline(ax,region['sites'],lambda z:z['i15'],cm,norm,s['id']);mapax(ax,'B  ·  Historical 15-min I50 reference');m=plt.cm.ScalarMappable(norm=norm,cmap=cm);fig.colorbar(m,ax=ax,orientation='horizontal',pad=.14,fraction=.055,ticks=[0,16,20,30,40,60,150],spacing='uniform',label='mm/h · secondary archived reference');badge(ax,f"{s['i15']:.1f} mm/h • 1119",'')
ax=axs[1,0];g=c['forecastGroup']['grid'];ny,nx=c['forecastGroup']['shape'];x,dx,_,y,_,dy=g;a=np.asarray(Image.open(io.BytesIO(base64.b64decode(f['simage'].split(',')[1]))));ax.imshow(a,extent=(x,x+dx*nx,y+dy*ny,y),interpolation='nearest');mapax(ax,'C  ·  HRRR 6-h surplus vs nominal FFG');outline(ax,region['sites'],select=s['id']);cs=ListedColormap(pal['scolors']);bounds=[-6,-4,-2,-1,-.5,-.01,.01,.5,1,2,4,6];nm=BoundaryNorm(bounds,cs.N);fig.colorbar(plt.cm.ScalarMappable(norm=nm,cmap=cs),ax=ax,orientation='horizontal',pad=.14,fraction=.055,ticks=[-4,-2,-1,-.5,0,.5,1,2,4],spacing='uniform',label='in · forecast minus guidance');badge(ax,f"{fb['surplus']:+.2f} in • 1119",'')
ax=axs[1,1];q=[j for j in c['postGauges']if j['site']==s['id'] and j['end']=='2026-12-01T14:30:00Z' and j['duration']in [15,30]];q.sort(key=lambda x:x['duration']);x=np.arange(2);w=.33;bar=ax.bar(x-w/2,[j['radar'] for j in q],w,color='#6ea5be',label='MRMS point');ax.bar_label(bar,fmt='%.3f',fontsize=10,padding=3);bar=ax.bar(x+w/2,[j['gauge']for j in q],w,color='#c15a3c',label='CDEC XWP');ax.bar_label(bar,fmt='%.2f',fontsize=10,padding=3);ax.set(xticks=x,xticklabels=['15 min','30 min'],ylabel='Rainfall (in)',ylim=(0,.67));ax.set_title('D  ·  Matched gauge and radar · 14:30 UTC',loc='left',pad=9);ax.legend(frameon=False,loc='upper left');ax.grid(axis='y',alpha=.2);ax.text(.02,.60,'5-min counter coverage required\nPoint intensity ≠ watershed mean',transform=ax.transAxes,fontsize=10,color='#47606b')
fig.savefig(O/'unified-eaton.jpg',dpi=180,pil_kwargs={'quality':91});plt.close(fig)
r=D['regions']['study'];feb=next(c for c in D['cases']if c['id']=='eaton-20250213-study');jan=next(c for c in D['cases']if c['id']=='eaton-20250126-study');fig,axs=plt.subplots(1,3,figsize=(15,6.5));fig.subplots_adjust(left=.055,right=.97,bottom=.22,top=.82,wspace=.24)
title(fig,'Eaton · independent storm outcome and rainfall','25 modified drainage areas linked by original study IDs  |  Same 21–03 UTC screen for both storms','Storm-integrated sediment is a later, independent measurement; it is not assigned to the precise six-hour rainfall window. No January outcome label for all 25 catchments.')
cm=ListedColormap(pal['qcolors']);n=BoundaryNorm([0]+pal['qcuts']+[10],cm.N)
for ax,c,t in zip(axs[:2],[jan,feb],['A  ·  January 26 comparison','B  ·  February 13 storm']):
 outline(ax,r['sites'],lambda s:c['basins'][s['id']]['pass2'][0],cm,n,'DB-4');mapax(ax,t);badge(ax,f"Bailey: {c['basins']['DB-4']['pass2'][0]:.2f} in",'')
fig.colorbar(plt.cm.ScalarMappable(norm=n,cmap=cm),ax=list(axs[:2]),orientation='horizontal',pad=.13,fraction=.06,ticks=[.1,.25,.5,1,2,3,4,6],spacing='uniform',label='MRMS multisensor Pass 2 · basin mean 6-hour rain (in)')
ax=axs[2];cm=plt.get_cmap('YlOrRd');norm=LogNorm(vmin=10,vmax=100000);outline(ax,r['sites'],lambda s:max(10,s['volume']) if s['volume'] is not None else None,cm,norm,'DB-4');mapax(ax,'C  ·  February measured sediment');badge(ax,'Bailey: 35,117 m³','');fig.colorbar(plt.cm.ScalarMappable(norm=norm,cmap=cm),ax=ax,orientation='horizontal',pad=.13,fraction=.06,label='Reported sediment volume (m³ · log scale)')
fig.savefig(O/'study-rainfall.jpg',dpi=180,pil_kwargs={'quality':91});plt.close(fig)
