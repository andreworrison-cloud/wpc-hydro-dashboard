"""Postfire comparison of the duration screen and the Bond independent archive."""
import csv
from pathlib import Path
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
ink='#173444';teal='#08796e';orange='#c66a22';gray='#527282'
mpl.rcParams.update({'font.family':'Open Sans','font.size':11,'text.color':ink,'axes.spines.top':False,'axes.spines.right':False,'axes.labelcolor':gray,'axes.edgecolor':'#bccbd3','xtick.color':gray,'ytick.color':gray})
r=list(csv.DictReader(open(P/'external-ledger.csv')))
a=[x for x in r if x['reason']=='new fire']
b=list(csv.DictReader(open(P/'historical-duration.csv')))
f=plt.figure(figsize=(15,8.3))
f.text(.05,.946,'H9     /     POSTFIRE RESEARCH                                           OBSERVED RESPONSES',color=teal,weight='bold')
f.text(.05,.872,'A rainfall reference crossing is not a guarantee of debris flow',size=24,weight='bold')
f.text(.05,.823,'Bond Fire: a new outcome set for the H9 research. The older model-era data test the duration trade-off.',size=12,color=gray)
ax=f.add_axes([.075,.22,.39,.47])
markers={'0':('o',teal,'No observed debris flow'),'1':('^',orange,'Observed debris flow')}
for k,(m,c,name) in markers.items():
 z=[x for x in a if x['observed']==k]
 ax.scatter([float(x['ref15'])for x in z],[float(x['i15'])for x in z],s=65,c=c,alpha=.8,marker=m,edgecolor='white',label=name)
ax.plot([0,30],[0,30],ls='--',lw=1.2,c=ink,label='Rain equals reference')
ax.set(xlim=(15,28),ylim=(0,38),xlabel='Historical M1 15-minute reference (mm/h)',ylabel='Observed peak I15 (mm/h)')
ax.set_title('Bond Fire  /  34 basin–day observations',loc='left',weight='bold')
ax.grid(alpha=.18);ax.legend(frameon=False,loc='upper left',fontsize=10)
ax=f.add_axes([.60,.22,.345,.47]);names=['15 min','30 min','Either','Both']
for j,n in enumerate(names):
 flags=[]
 for x in b:
  k,l=int(x['cross15']),int(x['cross30']);v=[k,l,k|l,k&l][j];flags.append((int(x['observed']),v))
 hit=flags.count((1,1));cross=flags.count((0,1));yes=sum(x[0]for x in flags);no=len(flags)-yes
 ax.barh(3-j+.14,hit/yes,height=.235,color=orange,label='Observed flows crossed' if j==0 else None)
 ax.barh(3-j-.14,cross/no,height=.235,color=teal,label='No observed flow crossed' if j==0 else None)
 ax.text(hit/yes+.014,3-j+.14,f'{hit}/{yes}',va='center',size=10,color=orange,weight='bold')
 ax.text(cross/no+.014,3-j-.14,f'{cross}/{no}',va='center',size=10,color=teal,weight='bold')
ax.set(yticks=[3,2,1,0],yticklabels=names,xlim=(0,1.02),xlabel='Fraction of observations')
ax.set_title('Original held-out model-era inventory  /  n = 397',loc='left',weight='bold')
ax.xaxis.set_major_formatter(mpl.ticker.PercentFormatter(1));ax.grid(axis='x',alpha=.18)
ax.legend(frameon=False,loc='upper center',bbox_to_anchor=(.5,-.135),fontsize=10)
f.text(.05,.055,'Bond: 3 of 8 documented flows crossed the reference, while 2 of 26 no-debris-flow observations crossed. Gauge support and storm timing matter.',weight='bold',size=11)
f.text(.05,.023,'Counts are basin/storm records, not independent storms. A no-debris-flow observation can still have flooding. No national alert threshold is proposed.',size=10,color=gray)
f.savefig(P/'postfire-review.png',dpi=155)
