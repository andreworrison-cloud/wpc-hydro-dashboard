from pathlib import Path
import json,csv,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection
from matplotlib.patches import Polygon
from matplotlib.colors import ListedColormap,BoundaryNorm
P=Path(__file__).resolve().parent;O=P/'out';D=json.load(open(O/'desk-data.json'));R={(r['case'],r['site']):r for r in D['rows']}
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.titleweight':'bold','axes.spines.right':False,'axes.spines.top':False,'text.color':'#253c4b','axes.labelcolor':'#425c6d'})
def rings(g):
 for p in [g['coordinates']]if g['type']=='Polygon'else g['coordinates']:
  yield [np.array(r)for r in p]
def draw(ax,geo,face,edge,lw=.6,alpha=1):
 # These selected basin/state geometries have occasional holes; outlines plus fill exterior for display only.
 for pp in rings(geo):
  ax.add_patch(Polygon(pp[0],facecolor=face,edgecolor=edge,lw=lw,alpha=alpha,zorder=3))
  for hole in pp[1:]:ax.add_patch(Polygon(hole,facecolor='#f5f8f9',edgecolor=edge,lw=.35,zorder=3))
def loc(ax,c,box=None):
 w,s,e,n=box or c['box'];ax.set_xlim(w,e);ax.set_ylim(s,n);ax.set_aspect(1/np.cos(np.deg2rad((n+s)/2)));ax.set_facecolor('#f5f8f9');ax.tick_params(labelsize=8);ax.set_xlabel('Longitude');ax.set_ylabel('Latitude')
 for f in D['states']:
  a,b,d,z=f['bounds']
  if a<=e and d>=w and b<=n and z>=s:draw(ax,f['geometry'],'none','#b7c6ce',.8)
fig,axs=plt.subplots(2,2,figsize=(12.4,10.3));fig.subplots_adjust(top=.86,bottom=.13,left=.075,right=.95,hspace=.32,wspace=.25)
fig.text(.07,.962,'H9 independent landscape checks',fontsize=23,weight='bold');fig.text(.07,.925,'St. Louis and eastern Kentucky · fixed 06–12 UTC windows · retrospective basin evidence',fontsize=12)
for i,(case,prof,label)in enumerate([('stl-20220726','urban','St. Louis · 26 July 2022'),('ky-20220728','rural_wet','Eastern Kentucky · 28 July 2022')]):
 c=D['cases'][case];rows=sorted([r for r in D['rows']if r['case']==case],key=lambda r:-r['area']);ax=axs[i,0];loc(ax,c);ax.set_title(label+'\n'+('Urban screen ≥20% impervious' if prof=='urban'else 'Rural wet screen ≤10% imperv; soil ≥80%'),loc='left',fontsize=11)
 for r in rows:draw(ax,D['geometry'][r['region']+'|'+r['site']],{'matches':'#16877d','outside':'#dbe3e7','unknown':'#d7c8af'}[r[prof]],'#365568',.85)
 ax=axs[i,1];loc(ax,c);ax.set_title(label+'\nMRMS 06h MultiSensor Pass 2',loc='left',fontsize=11)
 z=np.load(O/(case+'-maps.npz'));g=z['transform'];a=z['pass2'];x,y=g[0],g[3];im=ax.imshow(a,extent=[x,x+g[1]*a.shape[1],y+g[5]*a.shape[0],y],cmap='viridis',vmin=0,vmax=8,interpolation='nearest',zorder=2)
 for r in rows:
  for pp in rings(D['geometry'][r['region']+'|'+r['site']]):
   for p in pp:ax.plot(p[:,0],p[:,1],color='#ffffff',lw=.8,zorder=4)
 fig.colorbar(im,ax=ax,shrink=.8,pad=.018,label='in',extend='max')
fig.text(.075,.078,'● Matches research profile',color='#16877d',weight='bold');fig.text(.34,.078,'● Outside screen',color='#7a8d99',weight='bold');fig.text(.56,.078,'● Unknown',color='#b39b73',weight='bold')
fig.text(.075,.037,'Screens are descriptive, not hazard thresholds. Selected drainage sample does not represent the entire event or all impacted catchments.',fontsize=10)
fig.savefig(O/'holdout-maps.jpg',dpi=170,pil_kwargs={'quality':90},facecolor='white');plt.close(fig)
# Four examples, separate rainfall durations and verified outcome, no common hazard scale.
examples=[('stl-20220726','USGS-07005000','URBAN · Maline Creek, MO','38.5% impervious','Approved 60m rise 170.1 cfs/mi²'),('ky-20220728','USGS-03248300','WET RURAL · Licking River, KY','89.1% saturation · 0.81% impervious','Approved 60m rise 2.80 cfs/mi²'),('avl-20240927','USGS-03446000','STEEP · Mills River, NC','6.47% mean slope · 85.8% saturation','Inherited approved 60m rise 68.1 cfs/mi²'),('eaton-20250213-study','DB-4','POSTFIRE · Bailey, CA','91.9% historical moderate/high SBS','35,117 m³ · whole-storm sediment')]
fig,axs=plt.subplots(2,2,figsize=(12.4,8.4));fig.subplots_adjust(top=.84,bottom=.15,left=.08,right=.95,hspace=.58,wspace=.22)
fig.text(.065,.954,'Four landscape profiles · different rainfall responses',fontsize=22,weight='bold');fig.text(.065,.916,'Examples from archived WPC H9 case evidence · basin-mean rainfall amounts',fontsize=12)
for ax,(case,sid,title,ground,outcome) in zip(axs.flat,examples):
 r=R[(case,sid)];vals=[r.get('peak15'),r.get('peak30'),r.get('peak60'),r.get('peak180'),r.get('pass2')];xx=np.arange(5)
 ax.bar(xx,vals,color=['#4b9ca4','#3b8c99','#327a96','#476aa3','#8c529c'],width=.62)
 for x,v in zip(xx,vals):ax.text(x,v+.07,f'{v:.2f}',ha='center',fontsize=9)
 ax.set_title(title+'\n'+ground,loc='left',fontsize=11);ax.set_xticks(xx,['15m','30m','1h','3h','6h P2']);ax.set_ylim(0,6.2);ax.set_ylabel('Rainfall (in)');ax.grid(axis='y',alpha=.2);ax.text(.0,-.24,outcome,transform=ax.transAxes,fontsize=10,weight='bold',color='#254c60')
fig.text(.065,.05,'Maximum radar amounts at each duration may occur at different times; Pass 2 is a separate observed product.',fontsize=10)
fig.text(.065,.028,'No comparison of sediment volume to discharge; examples illustrate physical context, not calibrated response or alert skill.',fontsize=10)
fig.savefig(O/'landscape-profiles.jpg',dpi=170,pil_kwargs={'quality':90},facecolor='white');plt.close(fig)
