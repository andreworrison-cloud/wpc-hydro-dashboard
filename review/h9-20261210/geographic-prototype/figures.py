"""Static high-resolution counterpart of the offline explorer for map review."""
from pathlib import Path
import json,csv
from datetime import timedelta
from matplotlib import pyplot as plt, patches, colors, lines
from matplotlib.path import Path as MPath
from matplotlib.patches import PathPatch
import numpy as np
from build import utc
from verify import pick
P=Path(__file__).resolve().parent
D=json.loads((P/'data.json').read_text())
INK='#183747';GRAY='#526b79';TEAL='#08767e';WARM='#b45928'
GROUND=['#f4e8cd','#d9e9dc','#9ccfcb','#53a9b1','#176d88'];GCUT=[40,60,75,90];RCUT=[.25,.5,1,2]
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'text.color':INK,'axes.edgecolor':'#acbdc5','axes.labelcolor':GRAY,'xtick.color':GRAY,'ytick.color':GRAY})
def patch(g,**kw):
 v=[];c=[]
 for poly in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates']):
  for r in poly:
   v+=r;c += [MPath.MOVETO]+[MPath.LINETO]*(len(r)-2)+[MPath.CLOSEPOLY]
 return PathPatch(MPath(np.array(v),c),**kw)
def bfill(v):
 return '#e0e5e7' if v is None else GROUND[np.searchsorted(GCUT,v,side='right')]
def mapped(ax,e,minute,selected):
 reg=D['regions'][e['city']];w,s,x,n=reg['box'];dx=x-w;dy=n-s
 ax.set_facecolor('#edf3f5')
 for st in D['states']:ax.add_patch(patch(st['geometry'],facecolor='#fafcfc',edgecolor='#718993',linewidth=.9,zorder=0))
 for g in reg['sites']:
  v=e['basins'][g['id']]['soil'];ax.add_patch(patch(g['geometry'],facecolor=bfill(v),edgecolor=INK if selected==g['id'] else '#577684',linewidth=2.1 if selected==g['id'] else .65,zorder=2,hatch='///' if v is None else None))
 for g in reg['sites']:
  lon,lat=g['point'];v=pick(e['basins'][g['id']],e['availability'],minute,4);size=16 if v is None else [18,35,70,125,210][np.searchsorted(RCUT,v,side='right')]
  ax.scatter([lon],[lat],s=size,facecolor='#c2cacc' if v is None else '#fff5e8',edgecolor='#88999d' if v is None else WARM,lw=1.7,zorder=4)
  if g['id']==selected:
   named='Little Bull Creek' if e['city']=='kc' else g['name'].title().split(' Near ')[0][:28]
   ax.annotate(named,(lon,lat),xytext=(36,18) if e['city']=='kc' else (0,-25),textcoords='offset points',ha='center',fontsize=10,weight='bold',color=INK,zorder=5,bbox=dict(fc='white',ec='#d2e0e4',pad=3),arrowprops=dict(arrowstyle='-',color=INK,lw=.7))
 ax.set(xlim=(w-dx*.07,x+dx*.07),ylim=(s-dy*.08,n+dy*.08),aspect=1/np.cos(np.radians((s+n)/2)))
 ax.grid(lw=.45,alpha=.5,linestyle='--',zorder=1)
 ax.set_xlabel('Longitude (°)');ax.set_ylabel('Latitude (°)')
 ax.annotate('N',xy=(.96,.94),xycoords='axes fraction',xytext=(.96,.86),textcoords='axes fraction',arrowprops=dict(arrowstyle='->',color=INK),ha='center',color=INK,fontsize=10)
 # horizontal 10 km at center latitude
 km=10;dl=km/(111.195*np.cos(np.radians((s+n)/2)));x0=w-dx*.04;y0=s-dy*.035
 ax.plot([x0,x0+dl],[y0,y0],color=INK,lw=3,zorder=6);ax.text(x0+dl/2,y0+dy*.022,'10 km',ha='center',fontsize=9,zorder=6)
def main():
 fig=plt.figure(figsize=(15.5,9.0),facecolor='#f4f7f9')
 fig.text(.055,.947,'WPC HYDROMETEOROLOGICAL RESEARCH   /   H9 GEOGRAPHIC PROTOTYPE',weight='bold',color=TEAL,size=12)
 fig.text(.055,.887,'Where is the rain falling on sensitive watersheds?',weight='bold',size=25)
 fig.text(.055,.84,'Archived radar rainfall at the +4h replay clock • Basin fill: earlier soil saturation • Outlet marker: rolling 1h rain',size=12,color=GRAY)
 configs=[('kc-071706','USGS-06914990','Kansas City • July 17, 2025 • 10Z'),('tpa-071418','USGS-02294330','West-central Florida • July 14, 2025 • 22Z')]
 for i,(id,sid,title) in enumerate(configs):
  e=next(c for c in D['cases'] if c['id']==id);ax=fig.add_axes([.07+i*.465,.255,.40,.50]);mapped(ax,e,240,sid)
  ax.set_title(title,loc='left',fontsize=14,weight='bold',pad=10)
  a=e['basins'][sid];one=pick(a,e['availability'],240,4);soil=a['soil']
  if soil is None:txt=f'Outlined basin: soil unavailable (coverage {a["soilCoverage"]:.1f}%)'
  else:txt=f'Little Bull Creek: soil {soil:.1f}% • 1h rain {one:.2f} in'
  fig.text(.075+i*.465,.18,txt,size=11,weight='bold')
 fig.text(.055,.132,'NWM 0–40 cm saturation',weight='bold',size=11)
 for i,(c,t) in enumerate(zip(GROUND,['<40%','40–<60','60–<75','75–<90','≥90'])):
  x=.057+i*.069;fig.add_artist(patches.Rectangle((x,.101),.015,.017,transform=fig.transFigure,fc=c,ec='#8ca2ab'));fig.text(x+.020,.101,t,size=9)
 fig.add_artist(patches.Rectangle((.405,.101),.015,.017,transform=fig.transFigure,fc='#e0e5e7',ec='#8ca2ab',hatch='///'));fig.text(.426,.101,'Unavailable',size=9)
 fig.text(.55,.132,'Rolling 1-hour radar-only basin rainfall (in)',weight='bold',size=11)
 for i,(size,t) in enumerate(zip([18,35,70,125,210],['<0.25','0.25–<0.5','0.5–<1','1–<2','≥2'])):
  # explicit figure-coordinate symbols
  x=.552+i*.082;sz=np.sqrt(size)/10
  fig.add_artist(lines.Line2D([x],[.110],marker='o',markersize=sz*8,markerfacecolor='#fff5e8',markeredgecolor=WARM,linestyle='None',transform=fig.transFigure));fig.text(x+.012,.101,t,size=9)
 fig.text(.055,.045,'Research only • publication-clock proxy; not actual workstation receipt • no warning threshold or combined score • state outlines for reference',size=10,color=GRAY)
 fig.savefig(P/'watershed-preview.png',dpi=180);plt.close(fig)
 with (P/'rank-summary.csv').open() as f:rows=[r for r in csv.DictReader(f) if r['region']=='all']
 labels=['15-min rain','30-min rain','1-h rain','3-h rain','Soil saturation','Imperviousness','Mean slope'];vals=[float(r['median_case_rho']) for r in rows];top=[int(r['top_matches']) for r in rows];n=int(rows[0]['top_common_slots'])
 fig,axs=plt.subplots(1,2,figsize=(14,7.7),facecolor='#f4f7f9');fig.subplots_adjust(left=.17,right=.94,top=.72,bottom=.2,wspace=.5)
 fig.text(.06,.92,'H9  /  RETROSPECTIVE NEXT-HOUR DISCHARGE RISE',weight='bold',color=TEAL,size=12)
 fig.text(.06,.85,'Short rainfall windows better identify near-term basin response',weight='bold',size=20)
 fig.text(.06,.798,'25 historical shifts • Common radar and ground support • Approved discharge at cutoff and over next hour',color=GRAY,size=11)
 for a in axs:a.set_facecolor('#fff');a.spines[['top','right']].set_visible(False);a.grid(axis='x',alpha=.25)
 y=np.arange(len(labels));cs=[TEAL]*4+['#b3a074']*3
 axs[0].barh(y,vals,color=cs);axs[0].set(yticks=y,yticklabels=labels,xlim=(-.13,.35),title='Median of within-shift rank correlations')
 for i,v in enumerate(vals):axs[0].text(v+(0.009 if v>=0 else -.009),i,f'{v:.2f}',va='center',ha='left' if v>=0 else 'right',size=10)
 axs[0].axvline(0,color=GRAY,lw=.8);axs[0].invert_yaxis()
 axs[1].barh(y,np.array(top)/n,color=cs);axs[1].set(yticks=y,yticklabels=labels,xlim=(0,.29),title='Largest next-hour rise placed first')
 for i,v in enumerate(top):axs[1].text(v/n+.006,i,f'{v}/{n}',va='center',size=10)
 axs[1].xaxis.set_major_formatter(plt.matplotlib.ticker.PercentFormatter(1));axs[1].invert_yaxis()
 fig.text(.06,.11,'Repeated 5-minute slots are correlated. No actual decision receipts or impact labels; not a forecast-skill estimate.',color=GRAY,size=11)
 fig.text(.06,.065,'No geographic prioritization weights were fitted. Ground information remains visible as a separate field.',color=GRAY,size=11)
 fig.savefig(P/'rank-preview.png',dpi=170);plt.close(fig)
if __name__=='__main__':main()
