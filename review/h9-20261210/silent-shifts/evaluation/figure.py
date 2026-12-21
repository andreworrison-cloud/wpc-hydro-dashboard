"""Study figure: compare geographic load to independently gauged response; different panels have different units."""
from pathlib import Path
import csv
import matplotlib;matplotlib.use('Agg')
from matplotlib import pyplot as plt
import numpy as np
P=Path(__file__).resolve().parent;R=P.parent
def rows(p):
 with (R/p).open() as f:return list(csv.DictReader(f))
a=rows('evaluation/shift-workload.csv');ids=[r['shift_id'] for r in a];ss=rows('evaluation/basins.csv');fs={r['shift_id']:r for r in rows('flow/shift_response.csv')};labels=['Apr 2  ·  18Z','Apr 4  ·  18Z','Apr 19  ·  06Z','Apr 29  ·  06Z','May 3  ·  18Z','May 16  ·  18Z'];c=['#125c68','#008879','#b46923'];fig,(ax,bx)=plt.subplots(1,2,figsize=(12.2,5.95),gridspec_kw={'width_ratios':[1.07,1.12]});fig.subplots_adjust(left=.11,right=.97,bottom=.2,top=.75,wspace=.17);bg='#f7f8f4';fig.patch.set_facecolor(bg)
for g in ax,bx:
 g.set_facecolor(bg);g.spines[['top','right','left']].set_visible(False);g.grid(axis='x',color='#cfdada',linewidth=.6);g.set_axisbelow(True);g.tick_params(length=0,labelsize=10);g.set_ylim(5.6,-.65)
for i,r in enumerate(a):
 for j,k in enumerate(['latest','age30','age60']):
  ax.barh(i+(j-1)*.21,100*int(r[k])/int(r['usable_cell_minutes']),height=.19,color=c[j],label=['Latest field','30 min','60 min'][j] if i==0 else None)
 site=[r for r in ss if r['eligible']=='1' and r['shift_id']==ids[i]];vals=[float(r['peak']) for r in site];y=i+np.linspace(-.13,.13,len(vals));bx.scatter(vals,y,c='#91a9ad',s=30,edgecolors='white',linewidth=.35);bx.scatter(np.median(vals),i,s=58,c='#024d5b',marker='D',label='Shift median' if i==0 else None)
ax.set_yticks(np.arange(6),labels);bx.set_yticks([]);bx.set_xlim(-.22,2.73);bx.set_xscale('symlog',linthresh=1);bx.set_xlim(-.20,545);bx.set_xticks([0,1,5,20,100,400],['0','1','5','20','100','400']);ax.set_xlim(0,17);ax.set_xticks([0,4,8,12,16]);ax.set_title('Where the rainfall cue was visible',loc='left',fontweight='bold',fontsize=13,pad=12);bx.set_title('How the gauged streams responded',loc='left',fontweight='bold',fontsize=13,pad=12);ax.set_xlabel('Mean fraction of the metro map over six hours (%)',fontsize=10,labelpad=7);bx.set_xlabel('Peak flow increase per square mile (ft³/s/mi²; nonlinear scale)',fontsize=9.5,labelpad=7);ax.legend(loc='lower right',frameon=False,fontsize=8.5,handlelength=.9);bx.legend(loc='lower right',frameon=False,fontsize=8.5);fig.text(.035,.943,'St. Louis  /  Six wet shifts at the MetWatch desk',fontsize=21,color='#103e45',weight='bold');fig.text(.036,.887,'Spring 2025     •     36 hours of archived rainfall     •     59 usable gauge–shift observations',fontsize=11,color='#47666b');fig.text(.035,.091,'Rain cue: ≥0.25 in in 15 min. Flow: each outlet’s peak above its 3-hour pre-shift median, within the shift and the 6 hours after.',fontsize=9,color='#465f64');fig.text(.035,.054,'A smaller stream rise does not establish that streets stayed dry. Five Apr 19 outlets were still rising near the evaluation cutoff.',fontsize=9,color='#465f64');fig.savefig(P/'shift-comparison.png',dpi=170);plt.close()
