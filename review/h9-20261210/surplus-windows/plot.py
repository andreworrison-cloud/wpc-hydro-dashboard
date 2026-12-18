"""Render exact common-support forecast minus FFG, observation minus same guidance."""
import csv,json
from pathlib import Path
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm,ListedColormap
from matplotlib import patheffects as pe
P=Path(__file__).resolve().parent
ink='#173444';gray='#486274';teal='#007c7d'
mpl.rcParams.update({'font.family':'Open Sans','font.size':11,'text.color':ink,'axes.edgecolor':'#b8c7ce','axes.labelcolor':gray,'xtick.color':gray,'ytick.color':gray})
cmap=ListedColormap(['#082943','#205883','#498ac1','#a4c4e1','#e2ecf1','#fffdf6','#ffde91','#f59b48','#c64533','#802348'])
limits=[-6,-4,-3,-2,-1,-.25,0,.25,.5,1,3]
norm=BoundaryNorm(limits,cmap.N,clip=True)
def main():
 f=plt.figure(figsize=(15,9.2));f.text(.05,.947,'H9    /    FORECAST RAINFALL SURPLUS                                       TWO HISTORICAL WINDOWS',color=teal,weight='bold')
 f.text(.05,.883,'Positive surplus is useful context, but forecasts can miss the rain',weight='bold',size=23)
 f.text(.05,.836,'HRRR three-hour-old initialization • Nominal earlier RFC FFG • Same support within each comparison',color=gray,size=12)
 cases=[('kc-071706','Kansas City • 17 July 2025   /   06–12 UTC','6h-end6','pass2','MRMS MultiSensor Pass 2'),('bal-071418','Baltimore • 14 July 2025   /   23–00 UTC','1h-end6','radar','MRMS radar-only')]
 for j,(k,name,tag,obs,obsname) in enumerate(cases):
  z=np.load(P/(k+'-fields.npz'));q=z[tag+'-surplus'];r=z[tag+'-'+obs]-z[tag+'-ffg']
  x,dx,_,y,_,dy=z['transform'];ny,nx=q.shape
  xx=x+np.arange(nx+1)*dx;yy=y+np.arange(ny+1)*dy
  top=.775-j*.333
  f.text(.05,top,name,size=14,weight='bold')
  for i,(a,label)in enumerate([(q,'Forecast rain − nominal FFG'),(r,obsname+' − nominal FFG')]):
   ax=f.add_axes([.06+i*.465,top-.275,.405,.215])
   ax.set_facecolor('#d1d5d7')
   mesh=ax.pcolormesh(xx,yy,a,norm=norm,cmap=cmap,shading='flat')
   ax.set_title(label+'  /  '+str(int((a>0).sum()))+' positive cells',loc='left',size=11,weight='bold',pad=6)
   ax.set_aspect(1/np.cos(np.deg2rad(np.mean(yy))))
   ax.tick_params(labelsize=9)
   home=P.parent/'transfer';sites=json.load(open(home/'basins.json'))
   for s in sites:
    if s['decision']!='selected' or not k.startswith(s['city']+'-'):continue
    g=json.load(open(home/'raw'/(s['site']+'.geojson')))['features'][0]['geometry']
    rings=g['coordinates'] if g['type']=='Polygon' else [x for p in g['coordinates'] for x in p]
    for ring in rings:
     u,v=np.array(ring).T;ax.plot(u,v,lw=.55,c=ink,path_effects=[pe.withStroke(linewidth=1.4,foreground='white'),pe.Normal()])
   ax.set(xlim=(xx.min(),xx.max()),ylim=(yy.min(),yy.max()))
 cb=f.colorbar(mesh,cax=f.add_axes([.22,.065,.55,.021]),orientation='horizontal',ticks=limits,extend='both')
 f.text(.5,.097,'Signed surplus (inches)   •   Blue: below guidance   |   Orange/red: above guidance',ha='center',weight='bold',size=11)
 f.text(.05,.027,'Gray: masked / missing / outside common support. Outlines: retained upstream basins. FFG archive versions were modified after the windows; no receipt or flood skill is implied.',color=gray,size=10)
 f.savefig(P/'surplus-review.png',dpi=155);plt.close(f)
if __name__=='__main__':main()
