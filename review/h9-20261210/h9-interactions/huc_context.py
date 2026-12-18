"""First HUC12 component mosaic on retained archive domains. HUCs are context units,
not full contributing drainages; never assign gauge response or fitted scores."""
from pathlib import Path
from collections import defaultdict
import json,csv
import numpy as np
from osgeo import gdal,ogr
from extract import P,ROOT,G,read,subset,coverage_average,projected_weights,weights,avg,utc
from verify import pick
D=read(G/'data.json')
# Explicitly freeze one representative archive shift per domain (rain only,
# highest median complete-shift Pass 2 across previously studied gauges);
# never inspect outcome or model selection.
def main():
 units=read(P/'wbd-geometries.json');out=[];choices={}
 for city,r in D['regions'].items():
  cc=[c for c in D['cases'] if c['city']==city]
  c=max(cc,key=lambda a:(float(np.median([b['pass2'][0]for b in a['basins'].values() if b['pass2'][0] is not None])),a['id']))
  choices[city]=c['id'];home=ROOT/('upstream' if city in ('avl','tpa') else 'transfer');raw=home/'raw';k=c['id']
  d=gdal.Open(str(raw/(k+'-top.tif')));soil_meta=read(raw/(k+'-soil.json'));assert d.GetMetadata()['parent_sha256']==soil_meta['sha256']
  radar=np.load(raw/(k+'-radar.npz'));mm=radar['mm'];gt=radar['transform']
  j=max(i for i,x in enumerate(c['availability']) if x is not None and x<=240 and 15*(i+1)<=240)
  rr=np.sum(mm[j-3:j+1],axis=0) if j>=3 and 240-15*(j+1)<=30 and all(x is not None and x<=240 for x in c['availability'][j-3:j+1]) else None
  for h in [x for x in units if x['city']==city]:
   g=h['geometry'];o=dict(city=city,shift=k,huc12=h['huc'],name=h['name'],generalized=h['generalized'],soil=None,soil_cov=None,rain60=None,rain_cov=None,radar_status='outside saved grid',soil_status='outside saved grid')
   try:
    z,(i,k1,w,hh)=subset(d,g);a=d.GetRasterBand(1).ReadAsArray(i,k1,w,hh);v,cv=coverage_average(np.where((a>=0)&(a<=1000),a/10,np.nan),projected_weights(g,z,20));o.update(soil=v,soil_cov=cv*100,soil_status='available' if v is not None else 'coverage below 90%')
   except Exception as er:o['soil_status']='geometry/grid support failed'
   if rr is not None:
    try:
     wg=weights(g,gt,rr.shape,40);v,cv=avg(rr,wg);o.update(rain60=v,rain_cov=cv,radar_status='available' if v is not None else 'coverage below 90%')
    except Exception:o['radar_status']='geometry/grid support failed'
   out.append(o)
  print(city,c['id'],sum(x['soil'] is not None and x['rain60'] is not None for x in out if x['city']==city),flush=True)
 with (P/'huc-context.csv').open('w')as f:
  w=csv.DictWriter(f,list(out[0]),lineterminator='\n');w.writeheader();w.writerows(out)
 (P/'huc-selected.json').write_text(json.dumps(choices,indent=2)+'\n')
if __name__=='__main__':main()
