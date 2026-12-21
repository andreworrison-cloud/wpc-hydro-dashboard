from pathlib import Path
import csv,json,numpy as np
from osgeo import gdal
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap,BoundaryNorm,TwoSlopeNorm
from matplotlib.lines import Line2D
import matplotlib.dates as md
from datetime import datetime,timezone
P=Path(__file__).resolve().parent;O=P/'publish'
def rows(name):return list(csv.DictReader((O/name).open()))
def time(t):return datetime.fromisoformat(t.replace('Z','+00:00'))
def num(v):return float(v) if v else np.nan
def extent(gt,shape):
 x,dx,_,y,_,dy=gt;h,w=shape;return [x,x+dx*w,y+dy*h,y]
def lines(g):
 for p in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates']):
  for ring in p:yield np.array(ring)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.titleweight':'bold','axes.spines.top':False,'axes.spines.right':False,'axes.labelcolor':'#34475b','text.color':'#243a4b','axes.edgecolor':'#aab5bf'})
fig,ax=plt.subplots(2,2,figsize=(13,10),gridspec_kw={'width_ratios':[1,1.21]});fig.subplots_adjust(left=.08,right=.97,bottom=.16,top=.86,wspace=.25,hspace=.35)
fig.text(.065,.958,'Independent postfire rainfall checks',fontsize=23,weight='bold');fig.text(.065,.92,'Historical soil burn severity and matched 15-minute rainfall at selected gauges',fontsize=13)
rs=rows('gauge-intervals.csv')
cs=[('grizzly','grizzly-20210730','GCDC2','Grizzly Creek · 30 July 2021','GCDC2 HADS counter · approval unknown'),('hermits','hermits-20220803','USGS-08379990','Hermits Peak–Calf Canyon · 3 August 2022','USGS Big Pines · approved')]
cmap=ListedColormap(['#d0d9c8','#f3d36b','#ee8846','#a72f38']);cmap.set_bad('#f8f9fa')
for i,(fire,case,site,title,status) in enumerate(cs):
 a=ax[i,0];d=gdal.Warp('',str(O/(fire+'-severity.tif')),format='MEM',dstSRS='EPSG:4326',resampleAlg='near',dstNodata=0);z=d.ReadAsArray();z=np.ma.masked_where(~np.isin(z,[1,2,3,4]),z);ex=extent(d.GetGeoTransform(),z.shape);a.imshow(z,extent=ex,cmap=cmap,vmin=1,vmax=4,interpolation='nearest');a.set_aspect(1/np.cos(np.deg2rad((ex[2]+ex[3])/2)));a.set_xlim(ex[:2]);a.set_ylim(ex[2:]);a.set_title(title,loc='left',fontsize=12);a.set_xlabel('Longitude');a.set_ylabel('Latitude')
 rr=[r for r in rs if r['case']==case and r['duration_min']=='15' and r['station']==site]
 if not rr and site.startswith('USGS-'):rr=[r for r in rs if r['case']==case and r['duration_min']=='15' and r['station']==site[5:]]
 assert len(rr)==24,(site,len(rr))
 a.scatter(float(rr[0]['lon']),float(rr[0]['lat']),s=95,marker='D',color='#124f86',edgecolors='white',linewidths=1.6,zorder=4)
 if fire=='hermits':a.scatter(-105.4550083,35.7080167,s=80,marker='*',color='#79276f',edgecolors='white',linewidths=.7,zorder=4)
 
 if fire=='hermits':a.text(.02,.02,'Study station is distinct from gauge',transform=a.transAxes,fontsize=9,bbox=dict(facecolor='white',alpha=.92,edgecolor='none'))
 a=ax[i,1];t=[time(r['end'])for r in rr];g=np.array([num(r['gauge_in'])for r in rr]);rad=np.array([num(r['radar_in'])for r in rr]);a.plot(t,rad,color='#a64b29',lw=2,marker='o',ms=3,label='MRMS radar-only point cell');a.plot(t,g,color='#124f86',lw=2,marker='o',ms=3,label='Gauge · exact interval');a.set_ylim(bottom=0);a.set_title(status,loc='left',fontsize=11);a.xaxis.set_major_formatter(md.DateFormatter('%HZ',tz=timezone.utc));a.set_xlabel('UTC · interval ending');a.set_ylabel('15-min rainfall (in)');a.grid(axis='y',alpha=.22)
 if i==1:a.axvspan(time('2022-08-03T19:43:00Z'),time('2022-08-03T19:45:32Z'),color='#79276f',alpha=.38,label='Debris flow video interval')
 else:a.axvspan(time('2021-07-30T03:00:00Z'),time('2021-07-30T04:00:00Z'),color='#b1a186',alpha=.15,label='Published strong-rain hour')
 a.legend(loc='upper right',fontsize=9,frameon=False)
fig.legend([Line2D([0],[0],marker='s',color=c,linestyle='None',markersize=12) for c in cmap.colors]+[Line2D([0],[0],marker='D',color='#124f86',linestyle='None'),Line2D([0],[0],marker='*',color='#79276f',linestyle='None',markersize=11)],['Very low/unburned','Low','Moderate','High','Selected gauge','Study station'],loc='lower center',bbox_to_anchor=(.5,.065),ncol=6,frameon=False,fontsize=10)
fig.text(.065,.027,'Archived evidence only. Gauge and radar have different spatial support; no inferred debris-flow onset or numerical threshold verification.',fontsize=10)
fig.savefig(O/'postfire-rain.jpg',dpi=170,facecolor='white',pil_kwargs={'quality':91});plt.close(fig)
z=np.load(O/'kerr-maps.npz');geo=json.loads((O/'kerr-eligible.geojson').read_text())['features'];ex=extent(z['transform'],z['qpf'].shape)
fig,ax=plt.subplots(2,2,figsize=(13,10));fig.subplots_adjust(left=.075,right=.95,bottom=.095,top=.86,wspace=.29,hspace=.38)
fig.text(.065,.96,'Guadalupe River flood · 4 July 2025',fontsize=23,weight='bold');fig.text(.065,.922,'06–12 UTC · retrospective forecast forcing and later verified response',fontsize=13)
for a,k,title in zip(ax.flat,['qpf','pass2','surplus'],['00Z HRRR · six-hour forecast','MRMS MultiSensor Pass 2 · six-hour observed','HRRR minus nominal 00Z FFG']):
 v=z[k];kw=dict(cmap='RdBu_r',norm=TwoSlopeNorm(vmin=-5,vcenter=0,vmax=5)) if k=='surplus' else dict(cmap='viridis',vmin=0,vmax=9.1)
 im=a.imshow(v,extent=ex,interpolation='nearest',**kw);a.set_aspect(1/np.cos(np.deg2rad(30)));a.set_xlim(ex[:2]);a.set_ylim(ex[2:]);a.set_title(title,loc='left',fontsize=12);a.set_xlabel('Longitude');a.set_ylabel('Latitude')
 for f in geo:
  for ring in lines(f['geometry']):a.plot(ring[:,0],ring[:,1],lw=.75,c='#e5e9ee' if k!='surplus' else '#272f3b',alpha=.9)
 for x,y,l in [(-99.3217121935161,30.0699307434853,'Hunt'),(-99.38701746446533,30.06410027647281,'N Fork')]:
  if l:a.scatter(x,y,marker='D',s=35,c='white',edgecolors='#111827',zorder=5);a.annotate(l,(x,y),xytext=(6,10) if l=='Hunt' else (-37,-12),textcoords='offset points',fontsize=9,color='#111827',bbox=dict(facecolor='white',edgecolor='none',alpha=.8,pad=1))
 cb=fig.colorbar(im,ax=a,shrink=.84,pad=.025);cb.set_label('in')
a=ax[1,1];r=rows('kerr-flow-stage.csv')
for site,name,c in [('USGS-08165300','North Fork near Hunt','#147d8b'),('USGS-08165500','Guadalupe at Hunt','#ab4a2b')]:
 rr=[v for v in r if v['site']==site and v['code']=='00065' and '2025-07-04T06:'<=v['time']<='2025-07-04T18:00:00Z'];rr.sort(key=lambda v:v['time']);a.plot([time(v['time'])for v in rr],[num(v['value'])if v['eligible']=='True'else np.nan for v in rr],color=c,lw=2.4,label=name)
a.axvspan(time('2025-07-04T06:00:00Z'),time('2025-07-04T12:00:00Z'),color='#d7e6ef',alpha=.65);a.set_title('Approved stage · unsupported records omitted',loc='left',fontsize=11);a.set_xlabel('UTC · shaded evaluation interval');a.set_ylabel('Gauge height (ft)');a.xaxis.set_major_formatter(md.DateFormatter('%HZ',tz=timezone.utc));a.grid(axis='y',alpha=.25);a.legend(frameon=False,loc='upper right',fontsize=9)
fig.text(.065,.028,'FFG archive modified after event; nominal comparison only. No actual local receipt or alert lead inferred. Basin outlines overlap.',fontsize=10)
fig.savefig(O/'guadalupe-forcing.jpg',dpi=170,facecolor='white',pil_kwargs={'quality':91});plt.close(fig)
