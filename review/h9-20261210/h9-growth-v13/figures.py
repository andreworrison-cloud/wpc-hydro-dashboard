import csv,json,argparse
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
from growth_replay import readcsv
def main(root,out):
    a=readcsv(out/'coverage-audit.csv')
    methods=['v12_all_method','hrrr_pair','motion_pair','blend_growth_pair']; labels=['v12 all methods','HRRR vs obs','Radar motion vs obs','Blend + growth vs obs']
    fig,ax=plt.subplots(1,2,figsize=(12,5),layout='constrained')
    x=np.arange(len(labels))
    for i,h in enumerate(('1','3')):
        values=[sum(int(r[k]) for r in a if r['horizon']==h) for k in methods]
        bars=ax[0].bar(x+(i-.5)*.34,values,.34,label=f'{h}h')
        ax[0].bar_label(bars,fontsize=9,padding=2)
    ax[0].set(xticks=x,xticklabels=labels,ylim=(0,65),ylabel='Matched basin windows (of 60)',title='Pairwise verification recovers valid comparisons');ax[0].tick_params(axis='x',rotation=22);ax[0].legend(frameon=False)
    r=readcsv(out/'case-balanced-metrics.csv')
    groups=['v11 development','SW transfer'];colors=['#266f94','#e78c3e']
    ticks=[]
    for i,g in enumerate(groups):
      for h in (1,3):
        j=2*i+h//2
        sel=[x for x in r if x['group']==g and x['role']=='documented event' and x['comparison']=='blend_growth_pair' and int(x['horizon'])==h]
        by={x['method']:x for x in sel};vals=[float(by[k]['mae']) for k in ('blend','growth_blend')]
        for ix,v in enumerate(vals):
            bars=ax[1].bar(j+(ix-.5)*.34,v,.34,color=colors[ix],label=['Fixed blend','Growth blend'][ix] if j==0 else None)
            ax[1].bar_label(bars,fmt='%.3f',fontsize=8,padding=2)
        ticks.append(f'{g}\n{h}h · n={sel[0]["rows"]}')
    ax[1].set(xticks=np.arange(4),xticklabels=ticks,ylim=(0,.8),ylabel='Equal-case mean absolute error (in)',title='Growth adjustment helps some blends');ax[1].legend(frameon=False);ax[1].tick_params(axis='x',labelsize=9)
    for a0 in ax:a0.spines[['top','right']].set_visible(False);a0.grid(axis='y',alpha=.2)
    fig.suptitle('H9 v13 developmental replay | historical cases, no independent skill claim',fontsize=14,fontweight='bold')
    fig.savefig(out/'H9-v13-verification.png',dpi=180);plt.close(fig)
    case='tus-20240726-00';base=root/'persistence12';fn=f'{case}-3h'
    with np.load(base/'out'/f'{fn}.npz') as f, np.load(out/f'{fn}-growth.npz') as g:
        gt=f['transform'];names=['Radar motion','Growth-aware radar','HRRR','Later MRMS Pass 2'];data=[f['motion'],g['growth_motion'],f['hrrr'],f['pass2']]
    geos=json.load(open(base/'geometry.json'))['features'];geos=[x for x in geos if x['properties']['region']=='tus']
    fig,axs=plt.subplots(2,2,figsize=(11,8.6),layout='constrained',sharex=True,sharey=True)
    cmap=ListedColormap(['#fff','#e5f5e0','#98d594','#41ab5d','#238b45','#fee08b','#fdae61','#d73027','#9e0142']);cmap.set_bad('#bcbcbc')
    norm=BoundaryNorm([0,.01,.10,.25,.5,.75,1,1.5,2,5],cmap.N,clip=True)
    for a0,n,z in zip(axs.ravel(),names,data):
        ny,nx=z.shape;x,dx,_,y,_,dy=gt
        im=a0.imshow(z,extent=[x,x+nx*dx,y+ny*dy,y],origin='upper',cmap=cmap,norm=norm,interpolation='nearest')
        for f in geos:
            p=np.asarray(f['geometry']['coordinates'][0]);is_s=f['properties']['id']=='USGS-09484000'
            a0.plot(p[:,0],p[:,1],color='#171717' if is_s else '#555',linewidth=1.5 if is_s else .55)
            if is_s:a0.annotate('Sabino Creek',xy=(p[:,0].mean(),p[:,1].mean()),xytext=(-110.83,32.83),arrowprops={'arrowstyle':'-','color':'#222'},fontsize=8,bbox={'facecolor':'white','alpha':.85,'edgecolor':'none'})
        a0.set(xlim=(-112,-110),ylim=(31.5,33.1),title=n,aspect=1/np.cos(np.deg2rad(32.3)));a0.set_xticks([-112,-111.5,-111,-110.5,-110]);a0.tick_params(labelsize=8)
    c=fig.colorbar(im,ax=axs.ravel().tolist(),orientation='horizontal',fraction=.048,pad=.035,spacing='uniform',ticks=[0,.1,.25,.5,.75,1,1.5,2,5]);c.ax.set_xticklabels(['0','.10','.25','.50','.75','1','1.5','2','5+']);c.set_label('Three-hour accumulation (inches) · gray = missing')
    fig.suptitle('Tucson | 00–03 UTC 26 July 2024\nRadar-based growth correction cannot resolve new convective development',fontweight='bold',fontsize=14)
    fig.savefig(out/'H9-v13-Tucson-growth.png',dpi=180);plt.close(fig)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--root',type=Path,required=True);a.add_argument('--out',type=Path,required=True);x=a.parse_args();main(x.root,x.out)
