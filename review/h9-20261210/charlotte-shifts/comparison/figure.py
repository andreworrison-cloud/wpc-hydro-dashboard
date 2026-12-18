"""One graphic for display coverage and gauge response; percentages use each study's own area-time denominator."""
from pathlib import Path
import csv,numpy as np
import matplotlib;matplotlib.use('Agg')
from matplotlib import pyplot as plt
P=Path(__file__).resolve().parent;R=P.parent;E=R/'evaluation'
def rd(n):
 with (E/n).open() as f:return list(csv.DictReader(f))
def main():
 metros=rd('metro-comparison.csv');ss=rd('shift-summary.csv');bas=rd('basins.csv');fig,(a,b)=plt.subplots(1,2,figsize=(12.5,6.8),gridspec_kw={'width_ratios':[1,1.1]});fig.subplots_adjust(left=.15,right=.98,top=.74,bottom=.24,wspace=.37);bg='#f7f8f4';fig.patch.set_facecolor(bg);ink='#174550';colors=['#69838d','#077a71'];
 for ax in (a,b):ax.set_facecolor(bg);ax.grid(axis='x',color='#d9dfdc',lw=.7);ax.set_axisbelow(True);ax.spines[['top','right','left']].set_visible(False);ax.tick_params(length=0)
 keys=['latest','age30','age60','h1','h3'];lab=['Latest burst','Burst ≤30 min ago','Burst ≤60 min ago','≥0.50 in in 1 h','≥1.00 in in 3 h'];y=np.arange(5)
 for j,m in enumerate(metros):
  vals=[float(m[k+'_pct']) for k in keys];a.barh(y-.16+j*.32,vals,height=.29,color=colors[j],label=m['metro']);
  for yy,v in zip(y-.16+j*.32,vals):a.text(v+.09,yy,f'{v:.1f}%',ha='left',va='center',size=8,color=ink)
 a.set_xlim(0,max(float(m[k+'_pct']) for m in metros for k in keys)*1.23);a.set_yticks(y,lab);a.invert_yaxis();a.legend(loc='upper left',bbox_to_anchor=(0,-.16),frameon=False,ncol=2,fontsize=9);a.set_title('Mean map area highlighted',loc='left',weight='bold',size=13);a.set_xlabel('Fraction of map over the six shifts (%)',fontsize=10,labelpad=6)
 for y,r in enumerate(ss):
  s=r['shift_id'];sites=[v for v in bas if v['shift_id']==s and v['eligible']=='1'];x=[float(v['peak']) for v in sites];b.scatter(x,y+np.linspace(-.12,.12,len(x)),s=25,c='#82a5a3',edgecolors='white',linewidth=.4,label='Creek outlet' if y==0 else None);b.scatter(np.median(x),y,s=57,marker='D',c='#20505c',label='Shift median' if y==0 else None)
 b.set_yticks(range(len(ss)),[f"{r['shift_id'][4:6]}/{r['shift_id'][6:8]} · {r['shift_id'][9:11]}Z" for r in ss]);b.invert_yaxis();b.set_xscale('symlog',linthresh=1);b.set_xticks([0,1,5,20,100,500],[0,1,5,20,100,500]);b.set_xlabel('Peak flow increase (ft³/s/mi²; nonlinear scale)',fontsize=10,labelpad=6);b.set_title('Charlotte: measured stream response',loc='left',weight='bold',size=13);b.legend(loc='upper left',bbox_to_anchor=(0,-.16),frameon=False,ncol=2,fontsize=9);fig.text(.04,.93,'When short bursts fade, how much rain has accumulated?',fontsize=21,weight='bold',color=ink);fig.text(.04,.864,'Charlotte–Mecklenburg and St. Louis   /   Six archived wet shifts per metro   /   Spring 2025',fontsize=12,color='#4b676c');fig.text(.04,.065,'Burst = ≥0.25 in in a 15-minute MRMS field. Charlotte shifts were selected by basin-average rainfall; St. Louis shifts by airport rainfall.',fontsize=9.5,color='#4b676c');fig.text(.04,.032,'Stream peaks use approved USGS readings through six hours after the shift. Neither map area nor outlet response alone measures street flooding.',fontsize=9,color='#4b676c');fig.savefig(P/'metro-comparison.png',dpi=165);plt.close()
if __name__=='__main__':main()
