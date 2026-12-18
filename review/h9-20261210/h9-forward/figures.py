"""Publication figures: independent rain regime windows and the verified White Marsh response."""
import csv,json,sys
from pathlib import Path
from datetime import timedelta
from email.utils import parsedate_to_datetime
import numpy as np
from matplotlib import pyplot as plt,colors,patches,dates as mdates
from matplotlib.path import Path as MP
from matplotlib.patches import PathPatch
from osgeo import ogr
from forward_eval import P,R,C,D,site_inputs,radar,pass2,weights,avg,utc,flow,iso,H,Q
ink='#183747';teal='#087b83';orange='#c36037';muted='#597180'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'text.color':ink,'axes.labelcolor':ink,'xtick.color':muted,'ytick.color':muted,'axes.edgecolor':'#9eb1b8'})
def readcsv(n):return list(csv.DictReader((P/n).open()))
def pp(g,**kw):
 v=[];c=[]
 for poly in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates']):
  for r in poly:v+=r;c+=[MP.MOVETO]+[MP.LINETO]*(len(r)-2)+[MP.CLOSEPOLY]
 return PathPatch(MP(np.array(v),c),**kw)
def mapplot():
 f,axs=plt.subplots(2,3,figsize=(16,11),facecolor='#f3f7f9');f.subplots_adjust(left=.065,right=.97,top=.81,bottom=.18,wspace=.22,hspace=.32)
 f.text(.065,.945,'WPC  /  H9 RESEARCH     ·     FORWARD-YEAR 2026 CASE WINDOWS',color=teal,weight='bold',fontsize=12)
 f.text(.065,.89,'Five frozen case windows • new geographic regions',weight='bold',fontsize=22)
 f.text(.065,.85,'Gauge-corrected MRMS six-hour Pass 2 • later verification only • frozen monitored drainages and reported impacts',color=muted,fontsize=11)
 reports=readcsv('reports.csv');units=[0,.1,.25,.5,1,2,3,4,6];cmap=colors.ListedColormap(['#f5f5ed','#d1ebe2','#9ed3ba','#5fbea6','#168b94','#236eaa','#525ba5','#7a346d']);norm=colors.BoundaryNorm(units,cmap.N)
 for ax,c in zip(axs.flat,C):
  start=utc(c['start']);_,_,gt,shape=radar(c);a,_=pass2(c,'pass2',gt)
  x,dx,_,y,_,dy=gt;ext=[x,x+shape[1]*dx,y+shape[0]*dy,y]
  im=ax.imshow(a/25.4,extent=ext,cmap=cmap,norm=norm,zorder=0,interpolation='nearest',origin='upper')
  for state in json.loads((P.parent/'geographic-prototype/data.json').read_text())['states']:ax.add_patch(pp(state['geometry'],fc='none',ec='#71838e',lw=.65,zorder=1))
  sites,_=site_inputs(c['city'])
  for s in sites:ax.add_patch(pp(s['geometry'],fc='none',ec='#a32973' if s['cohort']=='small'else '#24394a',lw=1.25 if s['cohort']=='small'else .75,zorder=2))
  for r in reports:
   if r['shift']!=c['id']or r['phase']!='evaluation':continue
   ax.scatter(float(r['lon']),float(r['lat']),marker='*' if r['type']=='FLASH FLOOD'else 'o',s=55,fc='#ffbb42',ec='#7a371d',lw=.65,zorder=3)
  w,s,e,n=D['regions'][c['city']]['box'];ax.set(xlim=(w,e),ylim=(s,n),aspect=1/np.cos(np.radians((s+n)/2)))
  ax.tick_params(labelsize=8);ax.set_title(D['regions'][c['city']]['name']+' · '+start.strftime('%b %d, %Y')+'\n'+start.strftime('%H')+'–'+(start+6*H).strftime('%H')+'Z · '+('calendar comparison'if c['kind']=='calendar comparison'else 'documented flood period'),loc='left',weight='bold',fontsize=11)
 axs.flat[-1].axis('off')
 axs.flat[-1].text(.05,.85,'Comparable rankings require ≥3 drainages\nwithin a size cohort and common support.\nZion: no eligible 0.5–200 mi² site.\nTucson: two sites, descriptive only.',transform=axs.flat[-1].transAxes,va='top',fontsize=12,color=ink,linespacing=1.5)
 cax=f.add_axes([.18,.099,.64,.025]);f.colorbar(im,cax=cax,orientation='horizontal',ticks=units,extend='max',label='Six-hour rainfall (inches)')
 f.text(.065,.027,'Dark outlines: ≥5 mi² • magenta: 0.5–<5 mi² • star: flash-flood report • circle: flood report • no-report ≠ no flood',size=10,color=muted)
 f.savefig(P/'independent-rain.png',dpi=155);plt.close(f)
def zion():
 c=next(c for c in C if c['city']=='zio');start=utc(c['start'])
 f,axs=plt.subplots(3,1,figsize=(13.5,10),sharex=True,facecolor='#f3f7f9');f.subplots_adjust(left=.10,right=.96,top=.82,bottom=.12,hspace=.20)
 f.text(.10,.945,'WPC / H9 RESEARCH  •  ZION NATIONAL PARK',color=teal,weight='bold',fontsize=12)
 f.text(.10,.89,'A rapid, independently observed flood response',weight='bold',fontsize=24)
 f.text(.10,.849,'North Fork Virgin River • USGS 09405500 • 344 mi² drainage, outside ranking cohort',color=muted)
 g=[r for r in readcsv('gauge-comparison.csv') if r['station']=='USGS-09405500']
 for field,col,label in [('gauge_in',teal,'USGS provisional precipitation'),('radar_in',orange,'MRMS radar-only native pixel')]:
  axs[0].plot([utc(r['end']) for r in g],[float(r[field]) for r in g],marker='o',ms=3,lw=1.8,color=col,label=label)
 axs[0].legend(frameon=False,loc='upper right');axs[0].set_ylabel('15-min rain (in)')
 for ax,code,unit in zip(axs[1:],['00060','00065'],['Discharge (ft³/s)','Stage (ft)']):
  a=json.loads((R/('zion-north-fork-'+code+'.json')).read_text())['features']
  vals=[(utc(x['properties']['time']),float(x['properties']['value']))for x in a if x['properties']['approval_status']=='Approved' and x['properties']['value'] is not None and not x['properties']['qualifier']]
  ax.plot(*zip(*vals),color=teal,lw=2.1);ax.set_ylabel(unit)
  z,v=max(vals,key=lambda q:q[1]);ax.scatter(z,v,c=orange,zorder=4);ax.annotate(f'{v:,.2f} · {z:%H:%M}Z',(z,v),xytext=(11,-12),textcoords='offset points',weight='bold',color=orange)
 for ax in axs:
  ax.set_facecolor('white');ax.grid(alpha=.20);ax.axvline(utc(c['anchor']),ls=':',lw=1.7,color='#8d4297');ax.axvspan(start,start+6*H,color='#a4cbd2',alpha=.13);ax.set_xlim(start,start+6*H)
 axs[2].xaxis.set_major_formatter(mdates.DateFormatter('%H:%MZ'));axs[2].xaxis.set_major_locator(mdates.HourLocator())
 f.text(.10,.055,'Purple dotted: NWS statement at 20:01Z. Rainfall is a point estimate; the gauge drainage extends beyond that pixel.',color=muted)
 f.text(.10,.029,'Later approved flow and stage; provisional rainfall. Archive valid times do not establish live receipt or forecast lead.',color=muted)
 f.savefig(P/'zion-hydrograph.png',dpi=150);plt.close(f)
if __name__=='__main__':mapplot();zion()
