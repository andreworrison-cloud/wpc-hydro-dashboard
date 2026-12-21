from pathlib import Path
import numpy as np,csv,json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap,BoundaryNorm,Normalize
from matplotlib.collections import PatchCollection
from matplotlib.patches import Polygon
P=Path(__file__).parent;O=P/'publish';C='#193c50';bg='#f3f6f8'
f=json.load(open(O/'eaton-basin-reference.geojson'))['features'];g=list(csv.DictReader(open(O/'cdec-summary.csv')));r=list(csv.DictReader(open(O/'cdec-intervals.csv')))
fig=plt.figure(figsize=(15,8),facecolor=bg);gs=fig.add_gridspec(2,3,left=.06,right=.98,bottom=.15,top=.82,wspace=.30,hspace=.42,width_ratios=[1,1,1.35]);axes=[fig.add_subplot(gs[:,0]),fig.add_subplot(gs[:,1])]
for ax,field,title,cmap,norm in [(axes[0],'secondary_I15_50_mm_h','Historical 15-min I50 reference','viridis_r',Normalize(15,65)),(axes[1],'ratio_15m_secondary_I50','Peak basin radar / I50','YlOrRd',Normalize(0,1))]:
 patches=[];vals=[]
 for a in f:
  geo=a['geometry'];polys=geo['coordinates']if geo['type']=='MultiPolygon'else[geo['coordinates']]
  for poly in polys:patches.append(Polygon(poly[0],closed=True));vals.append(a['properties'][field])
 pc=PatchCollection(patches,cmap=cmap,norm=norm,edgecolors='#445566',linewidths=.25);pc.set_array(np.array(vals));ax.add_collection(pc);ax.autoscale();ax.set_aspect(1/np.cos(np.deg2rad(34.2)));ax.scatter(-118.062370,34.194771,marker='*',s=170,c='#ffef72',edgecolor='#182838',zorder=4);ax.set_title(title,color=C,weight='bold',fontsize=12);ax.tick_params(labelsize=8);ax.set_xticks([-118.16,-118.12,-118.08,-118.04,-118.00]);ax.set_ylabel('Latitude',fontsize=9);ax.set_xlabel('Longitude',fontsize=9);cb=fig.colorbar(pc,ax=ax,orientation='horizontal',pad=.11,shrink=.91);cb.set_label('mm/h · secondary dataset' if ax==axes[0]else 'ratio · 1.0 = historical reference',fontsize=9)
for i,n in enumerate((15,30)):
 ax=fig.add_subplot(gs[i,2]);rr=[a for a in r if a['station']=='XWP'and int(a['duration_m'])==n];x=np.arange(len(rr));rad=[float(a['radar_point_in']) if a['radar_point_in']else np.nan for a in rr];gg=[float(a['gauge_in'])if a['gauge_in']else np.nan for a in rr];ax.bar(x,rad,width=.74,color='#6aa8c4',label='MRMS radar point');ax.scatter(x,gg,s=30,color='#b54c39',edgecolor='white',linewidth=.5,zorder=4,label='CDEC exact pairs');ref=(17.629185 if n==15 else 13.959727)*n/60/25.4;ax.axhline(ref,color='#50416a',ls='--',lw=1.5,label='Historical I50 equivalent');ax.set_title(f'Eaton XWP · {n}-minute accumulation',color=C,weight='bold',fontsize=11);ax.set_xticks([j for j,a in enumerate(rr) if a['end_utc'][14:16]=='00'],[a['end_utc'][11:16]for a in rr if a['end_utc'][14:16]=='00'],fontsize=8);ax.set_ylabel('inches',fontsize=9);ax.set_ylim(0,max(np.nanmax(gg),np.nanmax(rad),ref)*1.23);ax.spines[['top','right']].set_visible(False);ax.grid(axis='y',alpha=.18);ax.legend(loc='upper right',fontsize=7)
fig.suptitle('H9 postfire research | Eaton on 1 December 2026 · 12–18 UTC',fontsize=21,weight='bold',color=C,y=.96)
fig.text(.06,.885,'59 basin geometries match USGS v1.0. Numerical I50 values come from a secondary hosted copy. Star: state postfire gauge.',fontsize=11,color=C)
fig.text(.06,.043,'Radar basin averages never reached the historical I50 reference in this shift. Gauge pair coverage is incomplete (6/24 and 6/23); missing dots are unobserved intervals.\nPoint gauge vs radar grid cell is not whole-basin verification. Historical modeled threshold, not a current debris-flow trigger or event probability.',fontsize=10,color=C)
fig.savefig(O/'eaton-short-duration.jpg',dpi=180);plt.close(fig)
# MS: map later observed full field separate from model comparison support. 
fig,axs=plt.subplots(2,4,figsize=(15.8,8.5),facecolor=bg);pal=json.load(open(P.parent/'desk/data.json'))['palette'];cmap=ListedColormap(pal['qcolors']);norm=BoundaryNorm([-.001]+pal['qcuts']+[100],len(pal['qcolors']));cmap.set_bad('#c5ced5')
sites=json.load(open(O/'ms-basins.geojson'))['features'];rep=list(csv.DictReader(open(O/'ms-reports.csv')))
for row,k in enumerate(['ms-20261204','ms-20261127']):
 z=np.load(P/(k+'-comparison.npz'));a=np.load(P/'raw'/k/'pass2.npz');x,dx,_,y,_,dy=z['transform'];ny,nx=z['common'].shape;ex=[x,x+dx*nx,y+dy*ny,y]
 for j,(v,title) in enumerate([(a['mm']/25.4,'Observed · full Pass 2'),(z['hrrr'],'HRRR · shared'),(z['rrfs'],'RRFS · shared'),(z['observed'],'Observed · shared')]):
  ax=axs[row,j];ax.imshow(v,extent=ex,cmap=cmap,norm=norm,origin='upper',interpolation='nearest');ax.set_aspect(1/np.cos(np.deg2rad(31.1)));ax.set_title(title,loc='left',color=C,weight='bold',fontsize=11);ax.set_xlim(ex[:2]);ax.set_ylim(ex[2:]);ax.tick_params(labelsize=8)
  for s in sites:
   g=s['geometry'];polys=g['coordinates']if g['type']=='MultiPolygon'else[g['coordinates']]
   for poly in polys:
    for ring in poly:ax.plot(*zip(*ring),lw=.44,c='#34434d')
  for a in rep:
   if a['case']==k and a['phase']=='evaluation':ax.scatter(float(a['lon']),float(a['lat']),s=55,marker='*',c='#ffe066',edgecolor='#352d24',linewidth=.6)
fig.subplots_adjust(left=.065,right=.98,bottom=.19,top=.80,wspace=.21,hspace=.50);fig.suptitle('H9 national research | Southeast Mississippi / southwest Alabama',fontsize=20,weight='bold',color=C,y=.96)
fig.text(.067,.85,'04 DEC 2026 · 06–12Z  |  documented flash flood',fontsize=12,weight='bold',color=C);fig.text(.067,.485,'27 NOV 2026 · 06–12Z  |  fixed calendar comparison',fontsize=12,weight='bold',color=C)
cax=fig.add_axes([.18,.105,.64,.025]);cb=fig.colorbar(plt.cm.ScalarMappable(norm=norm,cmap=cmap),cax=cax,orientation='horizontal',ticks=[.1,.25,.5,1,2,3,4,6]);cb.set_label('6-hour rainfall (inches) · shared support requires both models, later MRMS and nominal FFG',fontsize=10)
fig.text(.5,.036,'Both 00Z initializations. Gray: excluded / missing support. Gold star: Neely flood report (10Z). Dark lines: monitored basin outlines. FFG archive modified next day.',ha='center',fontsize=9,color=C);fig.savefig(O/'ms-event-control.jpg',dpi=180)
