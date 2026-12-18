"""Generate the H9 research case from the included native-grid windows. Python GDAL, numpy, matplotlib."""
import json,hashlib
from pathlib import Path
import numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize,TwoSlopeNorm
from matplotlib.cm import ScalarMappable
from osgeo import gdal,ogr,osr
gdal.UseExceptions()
ROOT=Path(__file__).resolve().parent
BASINS=['california','sierra','midsouth','florida']
UNITS={'shallow':'% RSM','deep':'% RSM','shallow24':'percentage points','deep7':'percentage points','slope':'% slope'}
def fractional(geom,tr,shape,n=8):
 h,w=shape
 v=ogr.GetDriverByName('Memory').CreateDataSource('');srs=osr.SpatialReference();srs.ImportFromEPSG(4326);srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
 lyr=v.CreateLayer('geom',srs,ogr.wkbPolygon);f=ogr.Feature(lyr.GetLayerDefn());f.SetGeometry(ogr.CreateGeometryFromJson(json.dumps(geom)));lyr.CreateFeature(f)
 r=gdal.GetDriverByName('MEM').Create('',w*n,h*n,1,gdal.GDT_Byte);r.SetProjection(srs.ExportToWkt());r.SetGeoTransform((tr[0],tr[1]/n,0,tr[3],0,tr[5]/n));gdal.RasterizeLayer(r,[1],lyr,burn_values=[1])
 fraction=r.ReadAsArray().reshape(h,n,w,n).mean(axis=(1,3));lat=tr[3]+tr[5]*(np.arange(h)+.5)
 weight=fraction*np.cos(np.deg2rad(lat))[:,None]
 return fraction,weight
def stats(a,w):
 okay=(w>0)&np.isfinite(a)
 if not np.any(okay):raise ValueError('empty')
 ww=w[okay];v=a[okay];i=np.argsort(v);sw=ww[i].cumsum();q=lambda p:float(v[i][np.searchsorted(sw,p*sw[-1])])
 return dict(mean=float(np.average(v,weights=ww)),p10=q(.1),p50=q(.5),p90=q(.9),valid_area_pct=float(100*ww.sum()/w.sum()),native_cells_touching_valid_area=int(okay.sum()))
def absolute(a):
 mask=(a==9999)|~np.isfinite(a)
 if np.any(a[~mask]<0) or np.any(a[~mask]>100.00001):raise ValueError('unexpected RSM')
 return np.where(mask,np.nan,np.minimum(a,100))
def basin_data(name):
 feature=json.loads((ROOT/'geometries'/(name+'.geojson')).read_text())['features'][0]
 with np.load(ROOT/'windows'/(name+'-sport.npz')) as s,np.load(ROOT/'windows'/(name+'-slope.npz')) as t:
  transform=s['transform'];terrain=t['transform'];shallow=absolute(s['shallow']);deep=absolute(s['deep']);old=absolute(s['old_shallow']);delta=s['deep7'].copy();delta[delta==9999]=np.nan
  if np.nanmax(abs(delta))>100:raise ValueError('unexpected delta')
  slope=t['data'].astype(float);slope[slope==-9999]=np.nan
  if np.nanmin(slope)<0 or np.nanmax(slope)>2:raise ValueError('unexpected slope')
  slope=slope*100
  out={}
  for field,a,tr in [('shallow',shallow,transform),('deep',deep,transform),('shallow24',shallow-old,transform),('deep7',delta,transform),('slope',slope,terrain)]:
   fraction,w=fractional(feature['geometry'],tr,a.shape);out[field]=(tr,np.where(fraction>0,a,np.nan),stats(a,w))
  return feature,out
def run():
 fields=['shallow','deep','shallow24','deep7','slope'];colors=['YlGnBu','YlGnBu','BrBG','BrBG','YlOrBr'];ranges=[(0,100),(0,100),(-15,15),(-15,15),(0,50)]
 titles=['Shallow RSM\n0–10 cm (%)','Deep RSM\n0–200 cm (%)','Shallow change\n24 h (pp)','Deep change\n7 days (pp)','MERIT slope\n1 km (%)']
 fig,axs=plt.subplots(5,4,figsize=(12,12));fig.subplots_adjust(left=.15,right=.91,bottom=.065,top=.89,wspace=.12,hspace=.58)
 summary=[]
 for c,name in enumerate(BASINS):
  feature,out=basin_data(name);props=feature['properties'];summary.append({**props,'statistics':{k:v[2] for k,v in out.items()}})
  for r,k in enumerate(fields):
   ax=axs[r,c];tr,a,st=out[k];bounds=[tr[0],tr[0]+a.shape[1]*tr[1],tr[3]+a.shape[0]*tr[5],tr[3]];xy=np.array(feature['geometry']['coordinates'][0])
   ax.set_facecolor('#f4f5f6');ax.imshow(a,extent=bounds,origin='upper',cmap=colors[r],vmin=ranges[r][0],vmax=ranges[r][1],interpolation='nearest')
   for ring in feature['geometry']['coordinates']:
    z=np.array(ring);ax.plot(z[:,0],z[:,1],color='#263348',lw=.65)
   ax.set_aspect(1/np.cos(np.deg2rad(np.mean(xy[:,1]))));ax.set_xticks([]);ax.set_yticks([])
   for b in ax.spines.values():b.set_visible(False)
   value=(f"Mean {st['mean']:+.1f} pp" if k in ('deep7','shallow24') else f"Mean {st['mean']:.1f}%")
   # A review display decision, not a calibrated hydrological threshold.
   if st['valid_area_pct']<50: value='Mean withheld'
   ax.set_xlabel(value+f"  ·  {st['valid_area_pct']:.0f}% valid",fontsize=8.5)
   if r==0:ax.set_title(props['name']+'\n'+props['huc8'],fontsize=12,fontweight='bold',pad=8)
   if c==0:fig.text(.015,(ax.get_position().y0+ax.get_position().y1)/2,titles[r],ha='left',va='center',fontsize=10)
   if c==3:
    pos=ax.get_position();cb=fig.add_axes([.935,pos.y0,.009,pos.height]);fig.colorbar(ScalarMappable(norm=Normalize(*ranges[r]),cmap=colors[r]),cax=cb,extend='both' if 2<=r<=3 else ('max' if r==4 else 'neither')).ax.tick_params(labelsize=8)
 fig.text(.06,.965,'How wet is each subbasin, and how steep is its terrain?',fontweight='bold',fontsize=18)
 fig.text(.06,.937,'H9 numerical input review   |   NASA SPoRT at 00 UTC 10 December 2026   |   Four USGS HUC8 subbasins',fontsize=11)
 fig.text(.06,.025,'Each basin has its own extent. Gray inside boundaries = no numerical value. pp = percentage points. Means use estimated valid area.\nStatic slope is percent rise/run. Color limits affect display only. These fields do not indicate a forecast of flooding.',fontsize=9,color='#424955')
 fig.savefig(ROOT/'h9-basin-components.png',dpi=180,facecolor='white');plt.close(fig)
 (ROOT/'basin-statistics.json').write_text(json.dumps({'valid_utc':'2026-12-10T00:00:00Z','units':UNITS,'method':'8×8 fractional native footprint; approximate spherical area weighting; percentiles are discrete area-weighted observations','subbasins':summary},indent=2)+'\n')
 for x in summary:
  print(x['name'],[(k,round(v['mean'],2),round(v['valid_area_pct'],1)) for k,v in x['statistics'].items()])
if __name__=='__main__':run()
