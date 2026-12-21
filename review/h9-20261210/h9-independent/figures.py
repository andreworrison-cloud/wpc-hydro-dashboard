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
from check_cases import P,R,C,D,site_inputs,radar,pass2,weights,avg,utc,flow,iso,H,Q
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
 f.text(.065,.945,'WPC  /  H9 RESEARCH     ·     INDEPENDENT 2024 CASE WINDOWS',color=teal,weight='bold',fontsize=12)
 f.text(.065,.89,'Rainfall distributions across independently selected hydrologic regimes',weight='bold',fontsize=22)
 f.text(.065,.85,'Gauge-corrected MRMS six-hour Pass 2 • later verification only • frozen monitored drainages and reported impacts',color=muted,fontsize=11)
 reports=readcsv('reports.csv');units=[0,.1,.25,.5,1,2,3,4,6];cmap=colors.ListedColormap(['#f5f5ed','#d1ebe2','#9ed3ba','#5fbea6','#168b94','#236eaa','#525ba5','#7a346d']);norm=colors.BoundaryNorm(units,cmap.N)
 for ax,c in zip(axs.flat,C):
  start=utc(c['start']);_,_,gt,shape=radar(c);a,_=pass2(c,'pass2',gt)
  x,dx,_,y,_,dy=gt;ext=[x,x+shape[1]*dx,y+shape[0]*dy,y]
  im=ax.imshow(a/25.4,extent=ext,cmap=cmap,norm=norm,zorder=0,interpolation='nearest',origin='upper')
  for state in D['states']:ax.add_patch(pp(state['geometry'],fc='none',ec='#71838e',lw=.65,zorder=1))
  sites,_=site_inputs(c['city'])
  for s in sites:ax.add_patch(pp(s['geometry'],fc='none',ec='#a32973' if s['cohort']=='small'else '#24394a',lw=1.25 if s['cohort']=='small'else .75,zorder=2))
  for r in reports:
   if r['shift']!=c['id']or r['phase']!='evaluation':continue
   ax.scatter(float(r['lon']),float(r['lat']),marker='*' if r['type']=='FLASH FLOOD'else 'o',s=55,fc='#ffbb42',ec='#7a371d',lw=.65,zorder=3)
  w,s,e,n=D['regions'][c['city']]['box'];ax.set(xlim=(w,e),ylim=(s,n),aspect=1/np.cos(np.radians((s+n)/2)))
  ax.tick_params(labelsize=8);ax.set_title(D['regions'][c['city']]['name']+' · '+start.strftime('%b %d, %Y')+'\n'+start.strftime('%H')+'–'+(start+6*H).strftime('%H')+'Z · '+('calendar comparison'if c['kind']=='calendar comparison'else 'documented flood period'),loc='left',weight='bold',fontsize=11)
 cax=f.add_axes([.18,.099,.64,.025]);f.colorbar(im,cax=cax,orientation='horizontal',ticks=units,extend='max',label='Six-hour rainfall (inches)')
 f.text(.065,.027,'Dark outlines: ≥5 mi² • magenta: 0.5–<5 mi² • star: flash-flood report • circle: flood report • no-report ≠ no flood',size=10,color=muted)
 f.savefig(P/'independent-rain.png',dpi=155);plt.close(f)
def white():
 c=C[1];start=utc(c['start']);sites,series=site_inputs('bal');g,bad=flow(c,series);a,clock,gt,shape=radar(c)
 f,axs=plt.subplots(3,1,figsize=(15,10.5),sharex=True,facecolor='#f3f7f9');f.subplots_adjust(left=.095,right=.95,top=.82,bottom=.12,hspace=.17)
 f.text(.095,.945,'WPC  /  H9 CASE STUDY     ·     6 AUGUST 2024',color=teal,weight='bold',fontsize=12)
 f.text(.095,.89,'White Marsh Run: rainfall burst ahead of the documented stage rise',weight='bold',fontsize=22)
 f.text(.095,.85,'7.61 mi² drainage · 40.4% impervious · 77.9% NWM saturation · later approved USGS observations',color=muted)
 for sid,style in [('USGS-01585100',teal),('USGS-01585090',orange)]:
  s=next(x for x in sites if x['id']==sid);w=weights(s['geometry'],gt,shape,80);j=range(1,25)
  t=[start+k*Q for k in j];v=[avg(a[k],w)[0]for k in j]
  axs[0].plot(t,v,color=style,lw=2.2,label=('Downstream 7.61 mi²'if sid=='USGS-01585100'else'Upstream 2.73 mi²'),marker='o',ms=3)
  t2,y=zip(*g[sid]);axs[1].plot(t2,y,color=style,lw=2.2,label=s['id'])
 stage=readcsv('white-marsh-stage.csv');axs[2].plot([utc(r['time'])for r in stage],[float(r['value'])for r in stage],color=teal,lw=2.4)
 axs[2].axhline(11,ls='--',lw=1.4,c=orange,label='NWS documented flood stage: 11 ft')
 peak=utc('2024-08-06T20:20:00Z');axs[2].scatter(peak,11.36,color=orange,zorder=5);axs[2].annotate('11.36 ft · 20:20Z',(peak,11.36),xytext=(15,12),textcoords='offset points',fontsize=10,color=orange)
 for ax,label in zip(axs,['15-min basin rain (in)','Discharge (ft³/s)','Stage at downstream gauge (ft)']):
  ax.set_ylabel(label);ax.grid(alpha=.2);ax.set_facecolor('white');ax.axvline(utc('2024-08-06T19:39:00Z'),ls=':',color='#9467a5',lw=1.6);ax.axvline(utc('2024-08-06T20:06:00Z'),ls=':',color=orange,lw=1.6)
  ax.set_xlim(start,start+6*H)
 axs[0].legend(loc='upper right',frameon=False);axs[2].legend(loc='lower right',frameon=False)
 axs[2].xaxis.set_major_formatter(mdates.DateFormatter('%H:%MZ'));axs[2].xaxis.set_major_locator(mdates.HourLocator())
 f.text(.095,.061,'Dotted purple: road closure report 19:39Z • orange: reported stage crossing 20:06Z. Rain shown at valid time, not reception.',color=muted,size=10)
 f.text(.095,.034,'Later Pass 2 depth: 1.32 in (downstream), 0.64 in (upstream). No collocated trusted rainfall gauge confirmed for this window.',color=muted,size=10)
 f.savefig(P/'white-marsh-preview.png',dpi=165);plt.close(f)
if __name__=='__main__':mapplot();white()
