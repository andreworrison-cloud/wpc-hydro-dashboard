"""Plot the 5 Dec 07–13Z conditional forecast case from the audited six hourly members.
Reuses only the validated inputs and checks the Louisiana point against case.json.
Run after audit_surplus.py --case dec05.
"""
from pathlib import Path
import json, numpy as np
from pyproj import Transformer
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm,ListedColormap
from matplotlib.patches import Patch
from audit_surplus import dataset,arr,md,warp,gdal
base=Path('audit-cache/dec05');out=Path('review/dec05')
j=json.loads((out/'case.json').read_text());r=j['durations']['6'];pt=r['highest_screened_qpf_point']
hr=dataset(base/'03-APCP.grib2');fg=dataset(next(base.glob('*.g2')))
guidance=warp(next(arr(fg,i) for i in range(1,fg.RasterCount+1) if int(md(fg,i)['GRIB_PDS_TEMPLATE_ASSEMBLED_VALUES'].split()[26])==6),fg,hr,gdal.GRA_NearestNeighbour)/25.4
def read(h,k):return arr(dataset(base/f'{h:02d}-{k}.grib2'))
land=read(2,'LAND')==1;good=land&np.isfinite(guidance);q=np.zeros(land.shape,'float32')
def phase(h):
    r=read(h,'CRAIN');return r==1,~np.isfinite(r)|np.logical_or.reduce([read(h,k)!=0 for k in ('CSNOW','CICEP','CFRZR')])
old_r,old_bad=phase(2)
for h in range(3,9):
    rain,bad=phase(h);inc=read(h,'APCP')
    good&=np.isfinite(inc)&((inc==0)|((rain|old_r)&~bad&~old_bad));q+=inc;old_r,old_bad=rain,bad
q/=25.4
xform=Transformer.from_crs('EPSG:4326',hr.GetProjection(),always_xy=True).transform
gt=hr.GetGeoTransform();x,y=xform(pt['longitude'],pt['latitude']);col,row=map(int,gdal.ApplyGeoTransform(gdal.InvGeoTransform(gt),x,y));assert good[row,col] and abs(q[row,col]-pt['qpf_in'])<.0001 and abs(guidance[row,col]-pt['ffg_in'])<.0001
extent=[gt[0],gt[0]+gt[1]*hr.RasterXSize,gt[3]+gt[5]*hr.RasterYSize,gt[3]]
states=json.loads((base/'us-states.json').read_text());rings=[]
for f in states['features']:
 if f['properties']['name'] not in ('Louisiana','Mississippi','Texas','Arkansas','Alabama','Oklahoma','Tennessee','Missouri','Georgia','Florida'):continue
 g=f['geometry'];polys=[g['coordinates']] if g['type']=='Polygon' else g['coordinates']
 for p in polys:rings.append(xform(*zip(*p[0])))
fig,axs=plt.subplots(1,3,figsize=(15.5,6))
fig.text(.036,.91,'A wet forecast can still fall below guidance',color='#162d42',fontsize=23,fontweight='bold')
fig.text(.036,.85,'Lower Mississippi Valley   •   5 December 2026, 07–13Z   •   HRRR 05Z   /   WPC 06Z snapshot and RFC reference',color='#3d5669',fontsize=13)
levels=[0,.25,.5,1,2,3,4,5,8,100];colors=['#f4f7f7','#d9ecef','#abdadb','#70bfc6','#32a1ad','#1c7c93','#175879','#274169','#292c56']
slv=[-100,-4,-3,-2,-1,0,.5,1,100];scolors=['#314c65','#53738d','#7d97ae','#adc1ce','#e2e9ee','#ffd791','#f38a4d','#c33c4b']
for ax,field,lv,cl,title in zip(axs,[q,guidance,q-guidance],[levels,levels,slv],[colors,colors,scolors],['6-hour forecast precipitation','6-hour RFC guidance','Forecast surplus / deficit']):
 im=ax.imshow(np.where(good,field,np.nan),extent=extent,origin='upper',interpolation='nearest',cmap=ListedColormap(cl),norm=BoundaryNorm(lv,len(cl)))
 for xs,ys in rings:ax.plot(xs,ys,color='#2e4454',lw=.7)
 ax.set_xlim(x-410000,x+410000);ax.set_ylim(y-336000,y+314000);ax.axis('off');ax.set_title(title,fontweight='bold',color='#203b4e',fontsize=14)
 for name,lo,la in [('TX',-94.6,31.2),('LA',-92.3,31.05),('MS',-89.7,32.3),('AR',-92.3,34.4)]:
  sx,sy=xform(lo,la);ax.text(sx,sy,name,size=10,color='#213843')
 ax.plot(x,y,marker='o',mec='#141b22',mfc='none',mew=1.7,ms=8);ax.plot(x,y,marker='+',color='#141b22',ms=12,lw=1)
 cb=fig.colorbar(im,ax=ax,orientation='horizontal',fraction=.055,pad=.04,ticks=lv[1:-1],drawedges=False,spacing='uniform')
 cb.ax.tick_params(labelsize=8);cb.set_label('inches',fontsize=9)
fig.text(.038,.123,f"At the circled HRRR cell near {pt['latitude']:.2f}°N, {abs(pt['longitude']):.2f}°W:   {pt['qpf_in']:.2f} in forecast  −  {pt['ffg_in']:.2f} in guidance  =  {pt['surplus_in']:+.2f} in.",fontsize=15,fontweight='bold',color='#1a344c')
fig.text(.038,.059,'All panels use the same land and precipitation-phase screen. White means excluded or missing. Forecast comparison only; a deficit does not rule out flash flooding.',fontsize=10,color='#40586a')
fig.subplots_adjust(left=.025,right=.98,wspace=.06,top=.76,bottom=.215);fig.savefig(out/'louisiana-paired-fields.png',dpi=180)
