"""Generate a compact desk figure from the exact pre-event materials, not display images."""
from oregon import compile_data,HERE
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap,BoundaryNorm
import numpy as np
import json,sys
from pathlib import Path
from osgeo import gdal
from pyproj import Transformer
from matplotlib.patches import Rectangle
from matplotlib import patheffects as pe

def run(src):
    stations,fields=compile_data(src,src/'ref')
    refs=json.loads((HERE/'oregon-audit.json').read_text())['value_50m']
    fig=plt.figure(figsize=(14,8),facecolor='#ffffff')
    ink='#162f40';teal='#076969';sub='#445d6c'
    def label(x,y,s,size=11,bold=False,c=ink,**opts):
        fig.text(x,y,s,fontsize=size,color=c,fontweight='bold' if bold else 'normal',**opts)
    label(.035,.94,'H9    /    OREGON COAST RANGE      •      FORECAST CASE',12,True,teal)
    label(.035,.875,'Two wet catchments above Tillamook',25,True)
    label(.035,.831,'Wilson and Trask rivers   /   18 December 2026, 06–12 UTC   /   Six-hour forecasts; outcomes pending',14,False,sub)
    proj=Transformer.from_crs(4326,32610,always_xy=True)
    x,y=proj.transform(-123.52,45.51)
    frame=(x-30500,y-22400,x+30500,y+22400)
    def paint(left,key,arr,title,description,edges,colors):
        label(left,.764,title,14,True)
        label(left,.729,description,10,False,sub)
        ax=fig.add_axes([left,.316,.292,.398])
        mask=gdal.Warp('',fields[key],format='MEM',dstSRS='EPSG:32610',outputBounds=frame,
              resampleAlg='near',outputType=gdal.GDT_Float32,dstNodata=-9999,errorThreshold=0,
              width=1220,height=896).ReadAsArray()
        z=np.where((mask>=0)&(mask<9999),mask/arr,np.nan)
        cm=ListedColormap(colors); cm.set_bad('#d4dade')
        xx,yy,xx1,yy1=frame
        ax.set_xlim(xx,xx1);ax.set_ylim(yy,yy1)
        ax.imshow(z,extent=[xx,xx1,yy,yy1],origin='upper',cmap=cm,norm=BoundaryNorm(edges,len(colors),clip=True),interpolation='nearest')
        for k,r in enumerate(stations[:2]):
            coords=np.array(r['geometry']['coordinates'][0])
            u,v=proj.transform(coords[:,0],coords[:,1])
            for col,thickness in [('white',3.3),(ink,1.25)]:
                ax.plot(u,v,c=col,lw=thickness)
            u,v=proj.transform(*r['point'])
            ax.scatter(u,v,s=43,marker='o',c=ink,edgecolors='white',linewidths=1.4,zorder=8)
            u,v=proj.transform(*[(-123.49,45.56),(-123.54,45.41)][k])
            ax.text(u,v,['Wilson','Trask'][k],ha='center',va='center',fontsize=11,color=ink,fontweight='bold',
                 path_effects=[pe.withStroke(linewidth=3,foreground='white')])
        ax.set_xticks([]);ax.set_yticks([]);ax.set_frame_on(False)
        ax.plot([xx+1400,xx+11400],[yy+1400,yy+1400],c=ink,lw=2,path_effects=[pe.withStroke(linewidth=4,foreground='white')])
        ax.text(xx+1350,yy+2300,'10 km',color=ink,fontsize=9,fontweight='bold',path_effects=[pe.withStroke(linewidth=3,foreground='white')])
        cax=fig.add_axes([left,.311,.292,.019])
        cb=mpl.colorbar.ColorbarBase(cax,norm=BoundaryNorm(edges,len(colors)),cmap=cm,orientation='horizontal',ticks=edges)
        cb.outline.set_visible(False);cb.ax.tick_params(length=2,labelsize=9,colors=ink)
    p=['#f4ebca','#c4dfba','#78c4b2','#269b9a','#286796','#4f4296','#963c75']
    e=[0,.6,.8,.9,1,1.1,1.25,1.6]
    paint(.035,'current',1,'Shallow moisture (%)','SPoRT 0–10 cm  ·  17 Dec 00Z',[0,40,50,60,70,80,90,95,100],
       ['#966e46','#d2be78','#aad782','#5abe78','#23b9be','#2d7de6','#1432aa','#7d00af'])
    paint(.354,'wpc',25.4,'WPC forecast (in)','18 Dec 00Z  ·  06–12Z accumulation',e,p)
    paint(.673,'ndfd',25.4,'NDFD forecast (in)','18 Dec 01:30Z  ·  06–12Z accumulation',e,p)
    fig.add_artist(Rectangle((.035,.198),.93,.045,facecolor='#e9f3f2',edgecolor='none',zorder=-1))
    for col,heading in zip([.047,.236,.36,.499,.631,.76,.878],['Drainage','RSM','24 h Δ','7 d Δ deep','WPC','NDFD','Prior FFG']):
        label(col,.211,heading,11,True)
    for k,r in enumerate(refs):
        for col,value in zip([.047,.236,.36,.499,.631,.76,.878],
          [['Wilson','Trask'][k],f"{r['rsm']:.1f}%",f"{r['day']:+.1f} pp",f"{r['week']:+.1f} pp",
           f"{r['wpc']:.2f}″",f"{r['ndfd']:.2f}″",f"{r['ffg']:.2f}″"]):
            label(col,.16-k*.042,value,12,col==.047)
    label(.035,.069,'Dots: USGS outlets.  pp = percentage points.  Forecast colors saturate at 1.6″.  The earlier RFC guidance covers 00–06Z.',10,False,sub)
    label(.035,.032,'Research only   /   A negative difference does not rule out a response.   /   NASA SPoRT-LIS, WPC, NDFD, USGS NLDI and RFC guidance.',10,True,teal)
    fig.savefig(HERE/'oregon.png',dpi=150)
    plt.close(fig)
if __name__=='__main__':run(Path(sys.argv[1]))
