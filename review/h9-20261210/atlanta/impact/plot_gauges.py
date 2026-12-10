"""Regenerate the two hydrographs from gauge_stage.csv and reports.csv."""
import csv,datetime as dt
from pathlib import Path
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.dates as mdates
ROOT=Path(__file__).resolve().parent
parse=lambda t:dt.datetime.fromisoformat(t.replace('Z','+00:00'))
def time(hm):return parse('2026-12-04T'+hm+':00Z')
stage=list(csv.DictReader((ROOT/'gauge_stage.csv').open()))
fig,ax=plt.subplots(figsize=(11,4.8),layout='constrained');fig.patch.set_facecolor('#f7f9fb')
for i,(site,lab,color) in enumerate([('02336300','Peachtree Creek  ·  86.8 mi²','#116785'),('02336360','Nancy Creek  ·  26.6 mi²','#ad551f')]):
 rr=[x for x in stage if x['site']==site];b=next(float(x['stage_ft']) for x in rr if x['valid_utc'].startswith('2026-12-04T16:00:'))
 t=[parse(x['valid_utc']) for x in rr];v=[float(x['stage_ft'])-b for x in rr];peak=max(v);j=v.index(peak)
 ax.plot(t,v,color=color,lw=2.6,label=lab);ax.plot(t[j],peak,'o',ms=5,color=color)
 ax.annotate(f'+{peak:.2f} ft   {t[j]:%H:%M}Z',(t[j],peak),xytext=(6,5),textcoords='offset points',color=color,fontsize=9)
for hm,lab,top in [('17:24','17:24Z  FFW 84',.92),('18:21','18:21Z  FFW 85',.81)]:
 ax.axvline(time(hm),color='#435061',ls=':',lw=1)
 ax.text(time(hm),top,lab,transform=ax.get_xaxis_transform(),ha='right',va='top',fontsize=9,color='#435061',bbox=dict(boxstyle='round,pad=0.2',fc='white',alpha=.94,lw=0))
ax.axvspan(time('18:25'),time('19:05'),alpha=.23,color='#e8ac41',lw=0,label='Reported street-flood times')
ax.set_xlim(time('13:00'),parse('2026-12-05T03:00:00Z'));ax.set_ylim(-.55,8.7);ax.legend(loc='upper right',fontsize=9);ax.grid(axis='y',lw=.5,color='#c4cbd1')
ax.spines[['right','top']].set_visible(False);ax.set(ylabel='Stage change from 16Z (feet)',xlabel='Valid time (UTC)  •  4–5 December 2026')
ax.xaxis.set_major_locator(mdates.HourLocator(interval=1));ax.xaxis.set_major_formatter(mdates.DateFormatter('%HZ'))
fig.suptitle('Atlanta stream response at two urban outlets',ha='left',x=.018,fontsize=17,weight='bold')
fig.text(.018,-.055,'USGS 15-minute provisional gage heights. Curves show sample valid times; dissemination lag differs by observation.\nA rise at either gauge is not a street-inundation threshold. Nancy Creek had no matched report in the frozen ten.',color='#44535d',fontsize=9)
fig.savefig(ROOT/'atlanta-gauge-response.png',dpi=175,bbox_inches='tight');plt.close(fig)
