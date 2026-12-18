"""Multi-scale map preview and held-region/chronological rank comparisons."""
import json,csv,math
from pathlib import Path
import numpy as np
from matplotlib import pyplot as plt,patches,colors,lines
from matplotlib.path import Path as MP
from matplotlib.patches import PathPatch
P=Path(__file__).resolve().parent;G=P.parent/'geographic-prototype'
D=json.load(open(G/'data.json'));S=json.load(open(P/'small-data.json'));W=json.load(open(P/'wbd-geometries.json'))
ctx={(x['city'],x['huc12']):x for x in csv.DictReader(open(P/'huc-context.csv'))}
C=json.load(open(P/'huc-selected.json'))
ink='#183747';teal='#08767e';muted='#526b79';orange='#bd602c';fills=['#f4e8cd','#d9e9dc','#9ccfcb','#53a9b1','#176d88']
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'text.color':ink,'axes.edgecolor':'#a9bcc4','axes.labelcolor':muted,'xtick.color':muted,'ytick.color':muted})
def pp(g,**kw):
 v=[];c=[]
 for poly in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates']):
  for r in poly:
   v+=r;c+=[MP.MOVETO]+[MP.LINETO]*(len(r)-2)+[MP.CLOSEPOLY]
 return PathPatch(MP(np.array(v),c),**kw)
def map_region(ax,city):
 r=D['regions'][city];w,s,e,n=r['box'];dx=e-w;dy=n-s
 ax.set_facecolor('#edf3f5')
 for state in D['states']:ax.add_patch(pp(state['geometry'],fc='#fcfcfc',ec='#718b97',lw=.7,zorder=0))
 h=[x for x in W if x['city']==city]
 for g in h:
  a=ctx[city,g['huc']];soil=a['soil'];fc='#e2e6e8' if not soil else fills[np.searchsorted([40,60,75,90],float(soil),side='right')]
  ax.add_patch(pp(g['geometry'],fc=fc,ec='#8da2aa',lw=.35,zorder=1,hatch='///' if not soil else None))
  if a['rain60']!='':
   from osgeo import ogr
   b=ogr.CreateGeometryFromJson(json.dumps(g['geometry'])).PointOnSurface();x,y=b.GetX(),b.GetY()
   rain=float(a['rain60']);j=np.searchsorted([.25,.5,1,2],rain,side='right')
   ax.scatter(x,y,s=[5,12,25,52,88][j],fc='#fff3d8',ec=orange,lw=.7,zorder=2)
 for state in D['states']:ax.add_patch(pp(state['geometry'],fc='none',ec='#657e8a',lw=.8,zorder=3))
 for g in r['sites']:ax.add_patch(pp(g['geometry'],fc='none',ec='#203e52',lw=1.0,zorder=3))
 for g in S['regions'].get(city,[]):
  ax.add_patch(pp(g['geometry'],fc='#f9d6eb',ec='#983775',lw=1.5,zorder=4))
  x,y=g['point'][:2];ax.scatter(x,y,s=15,marker='D',fc='#983775',ec='white',lw=.3,zorder=5)
 ax.set_xlim(w-dx*.035,e+dx*.035);ax.set_ylim(s-dy*.035,n+dy*.035);ax.set_aspect(1/np.cos(np.radians((s+n)/2)))
 ax.tick_params(labelsize=8);ax.grid(ls=':',lw=.4,alpha=.5)
 c=next(a for a in D['cases'] if a['id']==C[city]);date=c['start'][:10];n_ok=sum(ctx[city,x['huc']]['soil']!='' and ctx[city,x['huc']]['rain60']!='' for x in h)
 ax.set_title(f"{r['name']} • {n_ok}/{len(h)} both",loc='left',size=11,weight='bold',pad=5)
 ax.text(.02,.02,date+' · +4h',transform=ax.transAxes,fontsize=8,color=ink,va='bottom',bbox=dict(fc='white',ec='none',alpha=.85,pad=3),zorder=7)
def main():
 fig,axs=plt.subplots(2,3,figsize=(15.5,10.5),facecolor='#f4f7f9');fig.subplots_adjust(left=.055,right=.97,bottom=.15,top=.81,wspace=.25,hspace=.28)
 fig.text(.055,.95,'WPC  /  H9 GEOGRAPHIC RESEARCH                     MULTI-SCALE WATERSHED FRAMEWORK',color=teal,weight='bold',size=12)
 fig.text(.055,.894,'From monitored drainages to a consistent geographic framework',weight='bold',size=23)
 fig.text(.055,.855,'HUC12 context sampled directly • monitored upstream drainages outlined separately • archived +4h radar replay',color=muted,size=11)
 for ax,city in zip(axs.flat,['hou','bal','den','kc','avl','tpa']):map_region(ax,city)
 handles=[patches.Patch(fc=c,ec='#8da2aa',label=l)for c,l in zip(fills,['<40%','40–<60','60–<75','75–<90','≥90'])]
 handles+=[patches.Patch(fc='#e2e6e8',ec='#8da2aa',hatch='///',label='Soil withheld'),lines.Line2D([0],[0],marker='o',markersize=7,linestyle='',mec=orange,mfc='#fff3d8',label='HUC12 1h rain (size)'),patches.Patch(fc='none',ec='#203e52',label='Gauge basin ≥5 mi²'),patches.Patch(fc='#f9d6eb',ec='#983775',label='Gauge basin <5 mi²')]
 fig.legend(handles=handles,loc='lower center',bbox_to_anchor=(.5,.080),ncol=5,frameon=False,fontsize=10,columnspacing=1.3)
 fig.text(.055,.052,'HUC12 rainfall circle sizes (inches): <0.25 · 0.25–<0.5 · 0.5–<1 · 1–<2 · ≥2',color=muted,size=10)
 fig.text(.055,.025,'NWM 0–40 cm saturation (%) • 320 HUC12s have both indicators • gray/hatched: insufficient support • no combined score',color=muted,size=10)
 fig.savefig(P/'multiscale-preview.png',dpi=160);plt.close(fig)
 rows=list(csv.DictReader(open(P/'summary.csv')));names=['raw15','raw30','rain_only','rain_prior','rain_prior_ground','rain_prior_ground_interactions'];labels=['15-min rain alone','30-min rain alone','All rain durations','Rain + preceding 6h','+ ground fields','+ rain × ground interactions']
 fig,axs=plt.subplots(1,3,figsize=(16,7.5),facecolor='#f4f7f9');fig.subplots_adjust(left=.183,right=.97,top=.73,bottom=.16,wspace=.28)
 fig.text(.055,.946,'H9  /  TRANSFER TEST',weight='bold',color=teal,size=12)
 fig.text(.055,.884,'The combined model does not consistently improve geographic ranking',weight='bold',size=22)
 fig.text(.055,.836,'Median of shift-level Spearman correlations • higher is better • identical common support within each panel',size=11,color=muted)
 for i,(cohort,mode,title) in enumerate([('large','region_holdout','Larger basins\n25 shifts · 546 slots'),('large','chronological','Larger basins · earlier training only\n21 shifts · 462 slots'),('small','region_holdout','Small basins · no refit\n6 shifts · 102 slots')]):
  ax=axs[i];x={r['model']:r for r in rows if r['cohort']==cohort and r['mode']==mode and r['region']=='all'};v=[float(x[k]['median_shift_rho'])for k in names]
  ax.barh(np.arange(6),v,color=[teal]*2+['#8298a3','#b2a17a','#be8868','#ae6557']);ax.set(xlim=(0,.57),yticks=np.arange(6),yticklabels=labels if i==0 else [],title=title);ax.invert_yaxis();ax.grid(axis='x',alpha=.25);ax.set_facecolor('white');ax.spines[['top','right']].set_visible(False)
  for j,a in enumerate(v):ax.text(a+.014,j,f'{a:.3f}',va='center',size=10)
 fig.text(.055,.081,'Small-basin top-match counts rose with ground fields (18/102 → 35/102), but the overall rank declined. Repeated slots are correlated.',color=muted,size=10.5)
 fig.text(.055,.044,'Retrospective source-modification clocks, approved later USGS discharge; not flash-flood probability, lead time or prospective validation.',color=muted,size=10.5)
 fig.savefig(P/'interaction-preview.png',dpi=160);plt.close(fig)
if __name__=='__main__':main()
