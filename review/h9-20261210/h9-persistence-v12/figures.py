from pathlib import Path
import csv,json, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm,ListedColormap
from matplotlib.collections import LineCollection
from matplotlib.ticker import MaxNLocator, FormatStrFormatter
from osgeo import ogr,osr
P=Path(__file__).resolve().parent;B=P.parent;O=P/'out';C=json.load(open(P/'frozen.json'))['cases'];V=json.load(open(B/'transfer11/frozen.json'))['cases'];G=json.load(open(P/'geometry.json'))['features'];VG=json.load(open(B/'transfer11/geometry.json'))['features'];gauges=list(csv.DictReader(open(O/'pima-rain.csv')))
colors=['#f3f6f5','#d2ecf3','#7acbdd','#329cac','#2779b5','#46a359','#f4d54e','#ee9b3d','#d94e45','#923856','#502470'];bounds=[0,.01,.05,.1,.25,.5,.75,1,1.5,2,3,6];rc=ListedColormap(colors);rn=BoundaryNorm(bounds,len(colors),clip=True);rc.set_bad('#9fa9ae')
cc=ListedColormap(['#f7f6f2','#d8eff3','#a1dadd','#66bec9','#329cae','#286b9d','#6c5899','#ac477d','#d33d55']);cn=BoundaryNorm(np.arange(-.5,9,1),len(cc.colors));cc.set_bad('#9fa9ae')
state=ogr.Open('/vsizip/'+str(B/'evolution/raw/states.zip'));l=state.GetLayer(0);sr=l.GetSpatialRef().Clone();sr.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);wgs=osr.SpatialReference();wgs.ImportFromEPSG(4326);wgs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER);tx=osr.CoordinateTransformation(sr,wgs);S=[]
for f in l:
 g=f.GetGeometryRef().Clone();g.Transform(tx);S.append(json.loads(g.ExportToJson()))
def rings(g):
 if g['type']=='Polygon':return g['coordinates']
 if g['type']=='MultiPolygon':return [r for p in g['coordinates']for r in p]
 return []
def plot(ax,c,a,gt,cmap,norm,title,geo,points=None):
 w,s,e,n=c['box'];x,dx,_,y,_,dy=gt;ny,nx=a.shape
 im=ax.imshow(a,extent=[x,x+nx*dx,y+ny*dy,y],origin='upper',cmap=cmap,norm=norm,interpolation='nearest');ax.set(xlim=(w,e),ylim=(s,n),aspect=1/np.cos(np.deg2rad((s+n)/2)));ax.set_title(title,fontsize=11,fontweight='bold',loc='left');ax.tick_params(labelsize=8);ax.xaxis.set_major_locator(MaxNLocator(5));ax.yaxis.set_major_locator(MaxNLocator(5));ax.xaxis.set_major_formatter(FormatStrFormatter('%.2f'));ax.yaxis.set_major_formatter(FormatStrFormatter('%.2f'));ax.add_collection(LineCollection([r for f in geo if f['properties']['region']==c['region']for r in rings(f['geometry'])],colors='#162d37',lw=.8))
 ax.add_collection(LineCollection([r for g in S for r in rings(g)],colors='#405e65',lw=.55,alpha=.85));
 if points:
  xx=[float(x['lon'])for x in points];yy=[float(x['lat'])for x in points];val=[float(x['gauge_in'])for x in points];ax.scatter(xx,yy,c=val,cmap=rc,norm=rn,marker='o',edgecolor='#121f28',lw=.6,s=23,zorder=4)
 return im
fig,axs=plt.subplots(2,3,figsize=(13,8.9),layout='constrained');fig.patch.set_facecolor('#f5f7fa');fig.suptitle('H9 | Rainfall persistence and subsequent forcing',fontsize=19,fontweight='bold',color='#173542')
for row,(c,lab)in enumerate([(V[0],'Connecticut · Aug 18 2024 · 18Z'),(C[2],'Tucson · Jul 26 2024 · 00Z')]):
 k=c['id'];g=VG if row==0 else G;z=np.load(O/f'{k}-persistence.npz');f=np.load(O/f'{k}-3h-anchored.npz');p=[a for a in gauges if a['case']==k and a['horizon']=='3'and a['gauge_in']]
 ci=plot(axs[row,0],c,z['count'],z['transform'],cc,cn,'Previous 2h · wet-quarter recurrence',g);ri=plot(axs[row,1],c,f['anchored'],f['transform'],rc,rn,'Next 3h · anchored motion',g);plot(axs[row,2],c,f['pass2'],f['transform'],rc,rn,'Later 3h MRMS Pass 2',g,p);axs[row,0].set_ylabel(lab,fontsize=10,fontweight='bold');axs[row,2].text(.98,.02,'LATER VERIFICATION',transform=axs[row,2].transAxes,ha='right',color='white',fontsize=7,bbox={'facecolor':'#193b4d','edgecolor':'none','pad':3})
fig.colorbar(ci,ax=axs[:,0],orientation='horizontal',fraction=.06,pad=.025,ticks=range(9)).set_label('Quarters ≥0.10 in out of 8 · full history',fontsize=10);fig.colorbar(ri,ax=axs[:,1:],orientation='horizontal',fraction=.06,pad=.025,ticks=bounds,spacing='uniform').set_label('Rainfall inches · circles: county rain amounts (positive only, QA unspecified) · gray unavailable',fontsize=9);fig.savefig(O/'H9-Persistence-Maps.png',dpi=220);plt.close(fig)
fig,axs=plt.subplots(2,3,figsize=(13,9),layout='constrained');fig.patch.set_facecolor('#f5f7fa');fig.suptitle('H9 | Southwest landscape and observed rainfall context',fontsize=19,fontweight='bold',color='#173542')
ic=plt.get_cmap('magma_r').copy();ic.set_bad('#9fa9ae');sc=plt.get_cmap('BrBG').copy();sc.set_bad('#9fa9ae')
for row,c in enumerate(C[::2]):
 k=c['id'];z=np.load(O/f'{k}-landscape.npz');f=np.load(O/f'{k}-3h.npz');gt=z['transform'];a=plot(axs[row,0],c,z['imperv'],gt,ic,plt.Normalize(0,70),'Retrospective imperviousness (%)',G);b=plot(axs[row,1],c,z['soil'],gt,sc,plt.Normalize(20,90),'NWM upper-layer saturation (%)',G);d=plot(axs[row,2],c,f['pass2'],gt,rc,rn,'Later 3h MRMS Pass 2 (in)',G,[x for x in gauges if x['case']==k and x['horizon']=='3' and x['gauge_in']]);axs[row,0].set_ylabel(('Albuquerque · Jun 30 2024 00Z' if row==0 else 'Tucson · Jul 26 2024 00Z'),fontsize=10,fontweight='bold');axs[row,1].text(.02,.02,'Valid 6 h before decision',transform=axs[row,1].transAxes,fontsize=8,bbox={'facecolor':'white','alpha':.85,'edgecolor':'none'})
for im,col,label in [(a,0,'Impervious fraction (%) · resampled display'),(b,1,'Top-layer soil saturation (%)'),(d,2,'Rainfall (inches) · later verification')]:fig.colorbar(im,ax=axs[:,col],orientation='horizontal',fraction=.05,pad=.03).set_label(label,fontsize=9)
fig.savefig(O/'H9-Southwest-Landscape.png',dpi=220);plt.close(fig)
# Event-only development paired metrics and independent transfer support; no pooling concealment.
r=list(csv.DictReader(open(O/'metrics.csv')));fig,axs=plt.subplots(2,2,figsize=(11.8,8),layout='constrained');fig.patch.set_facecolor('#f5f7fa');fig.suptitle('H9 | Persistent-rain candidate · common-support comparison',fontsize=18,fontweight='bold',color='#173542');names=['Stationary','Radar motion','HRRR','Fixed blend','Anchored motion','Anchored blend'];cols=['#7c8b93','#25899d','#9aa3a5','#c88148','#5b9c6f','#9273ae']
for i,g in enumerate(['v11 development','SW transfer']):
 for j,h in enumerate(['1','3']):
  a=axs[i,j];q=[x for x in r if x['group']==g and x['role']=='documented event' and x['case']=='all' and x['horizon']==h];v=[float(x['mae'])for x in q];a.barh(names,v,color=cols);a.invert_yaxis();a.set_xlim(0,1.12);a.set_title(f'{g} · {h}h · n={q[0]["n"]}, {q[0]["cases"]} event(s)',loc='left',fontsize=11,fontweight='bold');a.set_xlabel('MAE (inches)');a.grid(axis='x',alpha=.2);a.set_axisbelow(True)
  for ix,y in enumerate(v):a.text(y+.018,ix,f'{y:.3f}',va='center',fontsize=9)
fig.savefig(O/'H9-Persistence-Errors.png',dpi=190);plt.close(fig)
