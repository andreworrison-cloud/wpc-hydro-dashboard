"""Plot only the archived decision fields and separate outcome sample-time measurements."""
import csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator

HERE = Path(__file__).resolve().parent
with (HERE/'outcomes.csv').open() as f:
    table = list(csv.DictReader(f))
x = np.arange(6)
groups = [[r for r in table if r['domain']=='charlotte' and int(r['reference_utc'][11:13])==i]
          for i in range(6,12)]
if not all(len(g)==10 and len({r['site'] for r in g})==10 and
           all(r['status']=='complete' and r['approval']=='Provisional' and
               r['rain_end'][11:16]==f'{5+i:02}:45' for r in g) for i,g in enumerate(groups)):
    raise ValueError("figure expects the complete December pilot")
def values(key):
    return np.array([[float(row[key]) for row in group] for group in groups])

ink='#172F41'
muted='#475F70'
fig = plt.figure(figsize=(13,7.9),facecolor='white')
fig.text(.052,.94,"H9    /    CHARLOTTE–MECKLENBURG     •     14 DEC 2026     •     10 GAUGED BASINS",
         color='#116F6D',weight='bold',fontsize=12)
fig.text(.05,.868,'Accumulating rainfall and the next hour’s stream rise',color=ink,fontsize=24,weight='bold')
fig.text(.052,.815,"Six hourly decisions, 06–11 UTC. Rainfall was available at the desk clock; discharge was checked afterward.",
         fontsize=13,color=muted)
a = fig.add_axes([.085,.24,.36,.435])
b = fig.add_axes([.567,.24,.36,.435])
for ax, title, unit in [(a,'Rain at the decision','Median basin depth (inches)'),
                        (b,'Rise in the following hour','Peak increase per drainage area (ft³/s/mi²)')]:
    ax.text(0,1.172,title,transform=ax.transAxes,fontsize=16,color=ink,weight='bold')
    ax.text(0,1.08,unit,transform=ax.transAxes,fontsize=12,color=muted)
    ax.set_axisbelow(True)
    ax.grid(axis='y',color='#DFE7EC',lw=.9)
    ax.set_xticks(x,[f'{i:02}Z' for i in range(6,12)])
    ax.tick_params(color='white',labelcolor=muted,labelsize=11,pad=5)
    ax.spines[:].set_visible(False)
    ax.set_xlim(-.35,5.47)
a.set_ylim(0,.475)
a.yaxis.set_major_locator(FixedLocator([0,.1,.2,.3,.4]))
for k, label, color, mark in [('basin_3h_in','3 h','#145F9A','o'),
                              ('basin_1h_in','1 h','#007B66','s'),
                              ('basin_15min_in','15 min','#C56516','^')]:
    y=np.median(values(k),axis=1)
    a.plot(x,y,marker=mark,markersize=7,linewidth=2.5,color=color,label=label)
    a.text(5.18,y[-1],f'{y[-1]:.2f}',color=color,va='center',weight='bold',fontsize=11)
a.legend(loc='upper left',ncol=1,frameon=False,fontsize=11,labelcolor='linecolor')
rise=values('rise_cfs_mi2')
b.set_ylim(-.35,12.45)
b.yaxis.set_major_locator(FixedLocator(range(0,13,2)))
b.scatter((x[:,None]+np.linspace(-.14,.14,10)).ravel(),rise.ravel(),s=34,
          color='#94B6CD',alpha=.85,label='Individual basin',edgecolors='white',linewidths=.4)
med=np.median(rise,axis=1)
b.plot(x,med,lw=2.4,color='#873955',zorder=4,marker='D',ms=6,label='Median')
b.text(5.2,med[-1],f'{med[-1]:.2f}',weight='bold',color='#873955',va='center',fontsize=11)
b.legend(frameon=False,loc='upper left',fontsize=11,labelcolor=ink)
fig.text(.052,.132,'Each x-axis label marks the decision hour. Radar-only totals end at :45 of the preceding hour.',fontsize=12,color=ink)
fig.text(.052,.088,'USGS provisional discharge: largest positive change from the hour mark to the next 12 five-minute samples.',fontsize=11,color=muted)
fig.text(.052,.051,'Repeated observations of one storm. Continued rain can contribute to each rise. No flood or lead-time score.',fontsize=11,color=muted)
fig.savefig(HERE/'charlotte.png',dpi=150,metadata={'Software':'H9 timing audit'})
