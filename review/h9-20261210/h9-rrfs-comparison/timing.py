"""Point timing illustration from matched 1-hour values."""
from pathlib import Path
import csv,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
P=Path(__file__).resolve().parent
r=list(csv.DictReader((P/'springdale-hourly.csv').open()))
assert len(r)==6 and all(x['common']=='1' for x in r)
x=np.arange(6)+18.5
fig,ax=plt.subplots(figsize=(9.7,4.9),dpi=135)
fig.subplots_adjust(left=.1,right=.97,top=.73,bottom=.22)
fig.text(.05,.935,'H9  /  SPRINGDALE, UT  •  31 AUG 2026  •  POINT COMPARISON',color='#087c83',weight='bold',fontsize=11)
fig.text(.05,.85,'RRFS forecast its heaviest rain about two hours late',color='#17374b',weight='bold',fontsize=17)
for i,(key,col,lab) in enumerate([('hrrr_in','#2c69a5','HRRR'),('rrfs_in','#a83d83','RRFS'),('radar_in','#14867e','MRMS radar-only')]):
 ax.bar(x+(i-1)*.23,[float(a[key]) for a in r],width=.21,color=col,label=lab)
ax.axhline(float(r[0]['ffg_in']),color='#bc472a',ls='--',lw=1.5,label='Nominal 1h FFG')
ax.axvline(19.5,color='#4c5660',ls=':',lw=1.2)
ax.annotate('19:30Z: reported flooding',xy=(19.5,1.45),xytext=(19.75,1.7),arrowprops=dict(arrowstyle='-',color='#4c5660'),fontsize=10,color='#223d50')
ax.set_ylabel('Rainfall per hour (inches)');ax.set_xlim(18,24);ax.set_ylim(0,1.92);ax.set_xticks(x,[f'{i:02}–{(i+1)%24:02}Z' for i in range(18,24)])
ax.grid(axis='y',alpha=.2);ax.spines[['top','right']].set_visible(False)
ax.legend(loc='upper left',bbox_to_anchor=(0,1.16),ncol=4,frameon=False,fontsize=10)
fig.text(.05,.084,'Rounded report coordinate (37.19° N, 113.00° W). Radar is retrospective; the point is not a basin mean.',fontsize=10,color='#496777')
fig.text(.05,.042,'Both forecasts initialized 15Z. Archive FFG is nominal, not a certified in-shift receipt.',fontsize=10,color='#496777')
fig.savefig(P/'springdale-timing.png')
