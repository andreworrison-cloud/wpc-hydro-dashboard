"""Paired forecast–observation–guidance comparison for the preselected report sites."""
from pathlib import Path
import json
import matplotlib;matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
O=Path(__file__).resolve().parent
r=[v for v in json.loads((O/'matched_qpe.json').read_text())['sites'] if v['role']=='impact']
f,ax=plt.subplots(figsize=(10.8,6.45),dpi=180);f.subplots_adjust(left=.245,right=.965,top=.775,bottom=.175)
Y=np.arange(len(r));ax.set_ylim(len(r)-.5,-.5);ax.set_xlim(0,3.32)
ax.set_axisbelow(True);ax.grid(axis='x',color='#e2e8ed',linewidth=.8)
for j,v in enumerate(r):
    if j%2==0:ax.axhspan(j-.5,j+.5,color='#f5f8fa',zorder=-1)
ax.hlines(Y,[v['qpe_in'] for v in r],[v['ffg15_pair_in'] for v in r],color='#c5d0d8',lw=1,zorder=1)
series=[('hrrr12_qpf_in','12Z HRRR','o','#2670a1',-.16),('hrrr15_qpf_in','15Z HRRR','s','#855498',.16),('qpe_in','MRMS Pass 2','D','#078469',0),('ffg15_pair_in','3-hour RFC FFG','|','#7f4b12',0)]
for k,label,marker,color,dy in series:
 ax.scatter([v[k] for v in r],Y+dy,c=color,marker=marker,s=97 if marker=='|' else 29,label=label,zorder=3,linewidths=2 if marker=='|' else .55,edgecolors=color if marker=='|' else 'white')
labels=[v['site'].replace('2 E Dobbins Air Reserve','2 E Dobbins Air Reserve').replace('Virginia Highland','Virginia Highland') for v in r]
ax.set_yticks(Y,labels,fontsize=9);ax.set_xlabel('Rainfall or guidance (inches)',fontsize=10);ax.tick_params(length=0,pad=5)
ax.spines[['top','right','left']].set_visible(False);ax.spines['bottom'].set_color('#9aadb9')
f.text(.045,.934,'Rainfall and guidance at ten Atlanta flash-flood reports',fontweight='bold',fontsize=17,color='#1b3547')
f.text(.045,.888,'December 4, 2026  •  Shared 17–20 UTC accumulation  •  Reports occurred 18:25–19:05 UTC',fontsize=11,color='#435a68')
h,l=ax.get_legend_handles_labels();f.legend(h,l,ncol=4,loc='upper left',bbox_to_anchor=(.035,.861),frameon=False,fontsize=9,columnspacing=1.7)
f.text(.045,.065,'MRMS is retrospective ~1-km multisensor QPE. HRRR is ~3 km; guidance is native ~5 km, sampled at HRRR cell centers.\nEach row is the same reported location. Forecasts and QPE stayed below 3-hour guidance at all ten sites.',fontsize=9,color='#455967')
f.savefig(O/'forecast-at-reports.png',facecolor='white');plt.close(f)
