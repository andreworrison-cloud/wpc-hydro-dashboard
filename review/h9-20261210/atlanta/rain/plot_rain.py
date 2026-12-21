"""Report locations by archival availability; tiny squares/circles = sampled files, no persistence."""
from rain_replay import OUT,dt,reportpoints
import numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.lines import Line2D
import matplotlib.dates as mdates
from datetime import timedelta
def main():
 z=np.load(OUT/'rainfall-native-crops.npz'); pts=reportpoints()[:10]; day='2026-12-04T'; colors=['#eef3f5','#c6e6df','#83cbb9','#299789','#26698d','#61418e','#9a2468']; cmap=ListedColormap(colors)
 fig,axs=plt.subplots(2,1,figsize=(12.5,8),sharex=True)
 for ii,(field,title,levels,labs,marker,ss) in enumerate([('PrecipRate','Instantaneous radar rain rate (in/h)',[0,.1,.25,.5,1,1.5,2,999],['<0.10','0.10','0.25','0.50','1.0','1.5','≥2.0'],'s',13),('RadarOnly_QPE_15M','Radar-only rain during the previous 15 min (in)',[0,.025,.0625,.125,.25,.375,.5,999],['<0.025','0.025','0.063','0.125','0.25','0.375','≥0.50'],'o',33)]):
  ax=axs[ii]; norm=BoundaryNorm(levels,cmap.N);dates=np.array(z[field+'_archive'])
  for i,p in enumerate(pts):
   q=z[field][:,p['row'],p['col']]/25.4
   mask=(dates!='')&np.isfinite(q);ax.scatter([dt(x) for x in dates[mask]],[i]*sum(mask),c=q[mask],cmap=cmap,norm=norm,marker=marker,s=ss,edgecolors='none',zorder=2)
   rt=dt(p['valid_utc'].replace('/','-').replace(' ','T')+':00Z');ax.scatter(rt,i,s=72,edgecolors='#221817',facecolors='none',marker='D',linewidths=1.7,zorder=3)
  ax.set_ylim(9.65,-.65);ax.set_yticks(range(10),[p['location'] for p in pts],fontsize=8.5)
  ax.set_title(title,loc='left',fontweight='semibold',fontsize=12)
  ax.spines[['top','right','left']].set_visible(False);ax.tick_params(axis='y',length=0);ax.grid(axis='x',color='#cfdae0',linewidth=.8,zorder=0)
  cb=fig.colorbar(plt.cm.ScalarMappable(norm=norm,cmap=cmap),ax=ax,fraction=.033,pad=.024);cb.set_ticks([(a+b)/2 for a,b in zip(levels,levels[1:])],labels=labs);cb.ax.tick_params(labelsize=8,length=0);cb.outline.set_visible(False)
  cb.ax.set_title('Bin floor',fontsize=8)
  for issued in ['17:24:00Z','18:21:00Z']:
   ax.axvline(dt(day+issued),color='#735a34',linestyle=':',lw=.9,zorder=1)
 axs[1].xaxis.set_major_locator(mdates.MinuteLocator(byminute=[0,15,30,45]));axs[1].xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'));axs[1].set_xlim(dt(day+'15:59:00Z'),dt(day+'19:15:00Z'));axs[1].set_xlabel('Archive availability (UTC); diamonds denote reported impact times')
 fig.subplots_adjust(left=.165,right=.92,top=.86,bottom=.13,hspace=.38)
 fig.text(.165,.962,'Atlanta | Radar rainfall before the flood reports',fontsize=19,weight='bold',color='#163347')
 fig.text(.165,.922,'December 4, 2026   ·   Source: NOAA MRMS   ·   Each mark is one radar estimate at the report location.',fontsize=10,color='#3a5262')
 fig.text(.165,.037,'Dotted lines: 17:24Z and 18:21Z NWS warnings (separate polygons). Diamonds mark reported event time, not when a report arrived. Archive timestamps proxy availability.\nRates need not persist between frames; a radar signal alone is not a flood warning. Report locations are rounded; missing frames are blank.',fontsize=9,color='#3a5262')
 fig.savefig(OUT/'rainfall-at-reports.png',dpi=165,facecolor='white');plt.close(fig)
if __name__=='__main__':main()
