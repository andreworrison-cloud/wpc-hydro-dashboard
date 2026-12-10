"""Plot the selected desk examples from traces; pictured USGS flow and rain-gauge samples are verification, not first receipts."""
from pathlib import Path
import csv,json
from datetime import datetime,timedelta,timezone
import numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as md
P=Path(__file__).resolve().parent
M=json.loads((P/'examples.json').read_text());R=list(csv.DictReader((P/'rain-traces.csv').open()));Q=list(csv.DictReader((P/'discharge-traces.csv').open()));
def d(s):return datetime.fromisoformat(s.replace('Z','+00:00'))
fig,axes=plt.subplots(3,2,figsize=(12.5,8.4),gridspec_kw={'height_ratios':[1,1.05,1.13]},sharex='col');bg='#f8f9f4';fig.patch.set_facecolor(bg);fig.subplots_adjust(left=.078,right=.978,top=.81,bottom=.16,hspace=.22,wspace=.12);col='#0c6b72';datefmt=md.DateFormatter('%HZ',tz=timezone.utc);grey='#52656a';accent='#ab511e';cs='#60438c'
for j,k in enumerate(['burst','uninterrupted_moderate_sensitivity']):
 m=next(a for a in M if a['example']==k);gr=[a for a in M if a['site']==m['site'] and a['shift_id']==m['shift_id']];rr=[r for r in R if r['site']==m['site'] and r['shift_id']==m['shift_id']];qr=[r for r in Q if r['site']==m['site'] and r['shift_id']==m['shift_id']];start=datetime.strptime(m['shift_id'],'%Y%m%dT%HZ').replace(tzinfo=timezone.utc);beg,end=start-timedelta(hours=1),start+timedelta(hours=8);xs=[d(r['valid_utc']) for r in rr];data=lambda k:np.array([float(r[k]) if r[k] else np.nan for r in rr]);a,b,c=axes[:,j];a.bar(xs,data('basin_mean_15min_in'),width=timedelta(minutes=-14),align='edge',color=col,label='Radar basin mean');a.plot(xs,data('point_15min_in'),'.',ms=4.4,color=accent,label='In-basin USGS rain gauge');a.axhline(.25,color=grey,lw=.8,ls='--');a.set_ylim(0,.87);b.step(xs,data('basin_mean_1h_in'),where='post',color='#70a798',lw=1.8,label='Past 1 h');b.step(xs,data('basin_mean_3h_in'),where='post',color=cs,lw=2,label='Past 3 h');b.axhline(1,color=grey,lw=.8,ls='--',alpha=.85);b.set_ylim(0,1.36);c.plot([d(r['valid_utc']) for r in qr],[float(r['q_cfs']) for r in qr],color=col,lw=2.2);c.scatter(d(m['peak_time_utc']),m['peak_q_cfs'],s=21,color=col,zorder=4);c.annotate(str(round(m['peak_q_cfs']))+' cfs',(d(m['peak_time_utc']),m['peak_q_cfs']),xytext=(-7,5),textcoords='offset points',ha='right',fontsize=9,color=col,weight='bold');c.set_ylim(0,495);a.set_title(('Paw Creek at Wilkinson Blvd  ·  May 9' if j==0 else 'Coffey Creek near Charlotte  ·  April 7'),loc='left',weight='bold',fontsize=13,color='#173f46',pad=12)
 for ax in [a,b,c]:
  ax.set_facecolor(bg);ax.spines[['top','right']].set_visible(False);ax.spines[['bottom','left']].set_color('#afbcb7');ax.tick_params(labelsize=9,length=0,pad=5);ax.grid(axis='y',linewidth=.4,color='#ccd9d2');ax.set_xlim(beg,end);ax.xaxis.set_major_locator(md.HourLocator(interval=1));ax.xaxis.set_major_formatter(datefmt);ax.set_axisbelow(True)
  for ex in gr:ax.axvline(d(ex['decision_utc']),color='#995f25',alpha=.8,lw=1,ls=':')
 if j==0:
  a.set_ylabel('15-minute rain (in)');b.set_ylabel('Accumulated rain (in)');c.set_ylabel('Discharge (ft³/s)');a.legend(frameon=False,loc='upper right',fontsize=8.6);b.legend(frameon=False,loc='upper right',fontsize=8.6)
 for ex in gr:
  t=d(ex['decision_utc']);a.text(t,.85,t.strftime('%H:%MZ'),fontsize=8,color=accent,va='top',ha='center',bbox=dict(facecolor=bg,edgecolor='none',pad=.1))
fig.text(.078,.935,'Charlotte  /  An intense burst and sustained accumulation',fontsize=21,weight='bold',color='#103d43');fig.text(.079,.886,'Two rain-selected drainages across six wet shifts, 2025. Dotted vertical lines mark replay decision times (UTC).',fontsize=11,color=grey);fig.text(.078,.088,'Radar traces use the valid end of each interval; first archive availability follows by several minutes. The point gauge and outlet trace are retrospective observations.',fontsize=9,color=grey);fig.text(.078,.052,'Rain traces stop at the shift boundary; later discharge can include additional rainfall. Horizontal guides show 0.25 in/15 min and 1 in/3 h.',fontsize=9,color=grey);fig.savefig(P/'rain-and-response.png',dpi=165);plt.close()
