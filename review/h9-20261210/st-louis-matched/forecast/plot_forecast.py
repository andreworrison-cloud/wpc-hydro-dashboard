"""Make a same-window comparison, keeping verification and pre-event fields visually distinct."""
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.lines import Line2D
O=Path(__file__).resolve().parent
z=np.load(O/'grid.npz');x,y=z['lon'],z['lat'];extent=(x[0]-.005,x[-1]+.005,y[-1]-.005,y[0]+.005)
f=json.loads((O.parent/'gauges'/'basins.geojson').read_text())['features']
pair={'07019150':'#303544','07019175':'#bd3b1a'}
fig=plt.figure(figsize=(12,5.2),facecolor='white');gs=fig.add_gridspec(2,3,left=.05,right=.986,bottom=.19,top=.76,height_ratios=[18,1.1],hspace=.14,wspace=.13)
pal=ListedColormap(['#fbfdf8','#d9edd7','#aedbbb','#67beac','#30999f','#367796','#3e598c','#544480','#813967','#b1424e']);bounds=[0,.1,.25,.5,1,1.5,2,3,4,5,6];norm=BoundaryNorm(bounds,pal.N)
for i,(k,title) in enumerate([('qpf','Forecast • HRRR 00Z'),('ffg','Guidance • RFC 00Z nominal'),('qpe_verify','Verification • MRMS Pass 2')]):
    ax=fig.add_subplot(gs[0,i]);im=ax.imshow(z[k+'_03_09'],extent=extent,cmap=pal,norm=norm,interpolation='nearest',aspect=1/np.cos(np.deg2rad(38.7)))
    for g in f:
        site=g['properties']['site']
        if site not in pair:continue
        gm=g['geometry'];ps=gm['coordinates'] if gm['type']=='MultiPolygon' else [gm['coordinates']]
        for poly in ps:
            a=np.asarray(poly[0]);ax.plot(a[:,0],a[:,1],color='white',lw=2.5);ax.plot(a[:,0],a[:,1],color=pair[site],lw=1.2)
    ax.scatter([-90.3734],[38.7525],color='#222',edgecolors='white',linewidths=1,s=39,zorder=5)
    ax.set_xlim(-90.77,-90.08);ax.set_ylim(38.43,38.91);ax.set_xticks([-90.65,-90.4,-90.15],['90.65°W','90.40°W','90.15°W'],fontsize=8)
    ax.set_yticks([38.5,38.7,38.9],['38.5°N','38.7°N','38.9°N'],fontsize=8)
    if i:ax.tick_params(labelleft=False)
    ax.tick_params(length=0,pad=4);ax.set_title(title,loc='left',fontsize=12,color='#142839',fontweight='bold')
    for spine in ax.spines.values():spine.set_color('#b5c0c5')
bar=fig.colorbar(im,cax=fig.add_subplot(gs[1,:]),orientation='horizontal',ticks=bounds,extend='max');bar.ax.tick_params(labelsize=9,length=2);bar.outline.set_linewidth(.45)
fig.text(.05,.925,'St. Louis • Six hours of rainfall, forecast and observed',weight='bold',fontsize=18,color='#122b3e')
fig.text(.05,.865,'July 26, 2022  |  03:00–09:00 UTC  |  Shared scale: inches  |  Original forecast ~3 km, guidance ~5 km, verification 0.01°',fontsize=10,color='#314859')
fig.legend(handles=[Line2D([],[],marker='o',linestyle='none',markersize=6,color='#222',label='St. Louis Lambert airport'),Line2D([],[],lw=2,color=pair['07019150'],label='Grand Glaize upstream basin'),Line2D([],[],lw=2,color=pair['07019175'],label='Sugar Creek upstream basin')],loc='lower left',bbox_to_anchor=(.04,.041),ncol=3,frameon=False,fontsize=9)
fig.text(.05,.025,'Historical reconstruction: original desk receipt of FFG is unknown. Pass 2 was archived 09:59Z; it is not a pre-event input.',fontsize=8,color='#3a5360')
fig.savefig(O/'six-hour-comparison.png',dpi=150)
