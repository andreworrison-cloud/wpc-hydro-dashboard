from pathlib import Path
import json,csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap,BoundaryNorm,TwoSlopeNorm
from matplotlib.cm import ScalarMappable
from matplotlib.patches import Polygon
P=Path(__file__).resolve().parent;B=P.parent;O=P/'out'
v={'__file__':str(B/'evolution/figures.py')};s=(B/'evolution/figures.py').read_text();exec(s[:s.index('fig,axs=')],v)
C=v['C'];G=v['G'];rain=v['cmp'];rn=v['norm'];rb=v['rb'];states=v['sl'];tx=v['tx'];ogr=v['ogr']
plt.rcParams.update({'font.size':10,'axes.spines.right':False,'axes.spines.top':False})
R=list(csv.DictReader(open(O/'basins.csv')));M=list(csv.DictReader(open(O/'metrics.csv')));S=list(csv.DictReader(open(O/'diagnostic-strata.csv')))
fig,axs=plt.subplots(1,2,figsize=(13,5.8),dpi=205);fig.subplots_adjust(left=.08,right=.98,bottom=.19,top=.77,wspace=.27);fig.set_facecolor('#f7f9fa')
names=['stationary','motion','local','hrrr','blend','local_blend','growth','adaptive'];labels=['Stationary','Global motion','Local motion','HRRR','Fixed blend','Local blend','Growth','Adaptive'];x=np.arange(len(names))
for h,off,col in [('1',-.18,'#137f89'),('3',.18,'#cb803c')]:
 q=[next(r for r in M if r['horizon']==h and r['group']=='all'and r['method']==m)for m in names];axs[0].bar(x+off,[float(r['mae'])for r in q],.34,color=col,label=f"{h}h · {q[0]['n']} basins")
axs[0].set_xticks(x,labels,rotation=40,ha='right');axs[0].legend(frameon=False);axs[0].set_ylabel('Case-balanced MAE (in)');axs[0].set_title('Rain forecast comparison',fontweight='bold');axs[0].grid(axis='y',alpha=.2)
labels=[];pos=0
for d,l in [('env_screen','Environment'),('abi_screen','GOES cooling')]:
 for b,br in [('False','Blend <0.25 in'),('True','Blend ≥0.25 in')]:
  q=[next((r for r in S if r['horizon']=='1'and r['group']=='all'and r['diagnostic']==d and r['blend_ge025']==b and r['screen']==state),None)for state in ['False','True']]
  for i,(r,co) in enumerate(zip(q,['#94a9ad','#dc7945'])):
   if not r:continue
   frac=float(r['case_weighted_fraction']);axs[1].bar(pos+(.18 if i else -.18),frac,.32,color=co);axs[1].text(pos+(.18 if i else -.18),frac+.023,f"{r['underforecast_n']}/{r['n']}",ha='center',fontsize=8)
  labels.append(l+'\n'+br);pos+=1
axs[1].set_xticks(range(len(labels)),labels,fontsize=9);axs[1].set_ylim(0,1.13);axs[1].set_yticks(np.arange(0,1.01,.25),['0%','25%','50%','75%','100%']);axs[1].set_ylabel('Case-balanced fraction');axs[1].set_title('1h blend underforecast ≥0.25 in',fontweight='bold');axs[1].grid(axis='y',alpha=.2);axs[1].legend(handles=[plt.Rectangle((0,0),1,1,color='#94a9ad',label='Screen absent'),plt.Rectangle((0,0),1,1,color='#dc7945',label='Screen present')],frameon=False,loc='upper left')
fig.suptitle('H9 v10  |  Meteorological context and local motion',fontsize=19,fontweight='bold',y=.95);fig.text(.5,.85,'Fixed historical replay • later MRMS Pass 2 verification • no new holdout',ha='center',fontsize=11)
fig.text(.02,.025,'Fractions are case-balanced; labels are raw basin counts, not independent events. Missing diagnostic rows excluded. No calibrated probability or alert skill.',fontsize=9)
fig.savefig(O/'H9-synergy-benchmarks.jpg',bbox_inches='tight');plt.close(fig)
# State and basin outlines; local motion comparison and colocated meteorological fields.
sel=[('stl-20220726','St Louis · 26 Jul 2022'),('tpa-20240805-02','Tampa · 5 Aug 2024'),('avl-20240927','Asheville · 27 Sep 2024')]
fig,ax=plt.subplots(3,5,figsize=(17,10.5),dpi=210);fig.subplots_adjust(left=.065,right=.98,top=.87,bottom=.16,wspace=.22,hspace=.33);fig.set_facecolor('#f7f9fa')
from copy import copy
cp=copy(plt.get_cmap('YlGnBu'));cp.set_bad('#9ba2a6');cool=copy(plt.get_cmap('RdBu'));cool.set_bad('#9ba2a6')
for ix,(k,tit) in enumerate(sel):
 c=next(c for c in C if c['id']==k);z=np.load(O/f'{k}-1h.npz');w,s,e,n=c['box'];x,dx,_,y,_,dy=z['transform'];ny,nx=z['hrrr'].shape;ext=[x,x+nx*dx,y+ny*dy,y]
 for j,(key,label,cm,nm) in enumerate([('blend','Global-motion blend',rain,rn),('local_blend','Local-motion blend',rain,rn),('pass2','Later Pass 2',rain,rn),('pw','Precipitable water',cp,plt.Normalize(20,70)),('cool','IR cooling',cool,TwoSlopeNorm(vmin=-15,vcenter=0,vmax=15))]):
  a=ax[ix,j];a.imshow(z[key] if key in z else np.full((ny,nx),np.nan),extent=ext,cmap=cm,norm=nm,interpolation='nearest');clip=ogr.CreateGeometryFromWkt(f'POLYGON(({w} {s},{w} {n},{e} {n},{e} {s},{w} {s}))');states.ResetReading()
  for st in states:
   g=st.GetGeometryRef().Clone();g.Transform(tx)
   if not g.Intersects(clip):continue
   q=json.loads(g.Intersection(clip).ExportToJson())
   for p in q['coordinates']if q['type']=='MultiPolygon'else [q['coordinates']]if q['type']=='Polygon'else []:a.add_patch(Polygon(p[0],closed=True,fill=False,edgecolor='#29383e',linewidth=.7))
  for sid in c['sites']:
   g=G[c['region'],sid]
   for p in g['coordinates']if g['type']=='MultiPolygon'else[g['coordinates']]:a.add_patch(Polygon(p[0],closed=True,fill=False,edgecolor='#303b41',linewidth=.42))
  a.set_xlim(w,e);a.set_ylim(s,n);a.set_aspect(1/np.cos(np.deg2rad((s+n)/2)));a.tick_params(labelsize=7);a.set_title(label,fontsize=10,fontweight='bold')
 ax[ix,0].set_ylabel(tit,fontsize=10,fontweight='bold')
fig.suptitle('H9 v10  |  Rainfall forcing and additional meteorological context',fontsize=20,fontweight='bold',y=.97);fig.text(.5,.91,'1-hour historical rain forecasts alongside later verification and decision-time fields',ha='center',fontsize=12)
for pos,cm,nm,ticks,lab in [([.08,.095,.49,.014],rain,rn,rb[:-1],'Rainfall (in)'),([.62,.095,.15,.014],cp,plt.Normalize(20,70),[20,30,40,50,60,70],'PW (mm)'),([.81,.095,.15,.014],cool,TwoSlopeNorm(vmin=-15,vcenter=0,vmax=15),[-15,-5,0,5,15],'Cooling (K; + colder)')]:
 fig.colorbar(ScalarMappable(cmap=cm,norm=nm),cax=fig.add_axes(pos),orientation='horizontal',ticks=ticks,extend='both').set_label(lab)
fig.text(.04,.023,'Dark outlines: state boundaries and sampled drainage basins. Gray: unavailable. IR cooling corrected by prior global radar displacement; not lightning probability.',fontsize=9)
fig.savefig(O/'H9-synergy-maps.jpg',bbox_inches='tight');plt.close(fig)
