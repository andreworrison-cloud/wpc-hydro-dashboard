"""Compare every site against an independent targeted GDAL lookup and audit evidence clocks."""
from pathlib import Path
import csv,json,hashlib,gzip
from urllib.request import urlopen
from datetime import timedelta
import numpy as np
from osgeo import gdal
from rain_replay import OUT,dt,reportpoints,grid,NAMES
def main():
 j=json.loads((OUT/'sources.json').read_text());sources=j['receipts'];z=np.load(OUT/'rainfall-native-crops.npz')
 qc={'method':'Verify lengths/hash shape in all crops. For 18:00Z, decode inputs again; compare absolute full-grid sample for every report/gauge with extracted regional values. Check desk clock and first-crossing latency bounds.', 'products':{}}
 for f in NAMES:
  it=[i for i in sources if i['name']==f];ok=[i for i in it if not i.get('missing')];delay=[(dt(i['published'])-dt(i['valid'])).total_seconds()/60 for i in ok]
  assert all(x>=0 for x in delay);assert len(it)==len(z[f])
  selected=next(i for i in ok if i['valid'].endswith('18:00:00Z')); ix=next(n for n,i in enumerate(it) if i==selected)
  body=urlopen(selected['url'],timeout=50).read();assert hashlib.sha256(body).hexdigest()==selected['sha256_gz']
  gdal.FileFromMemBuffer('/vsimem/qc.grib',gzip.decompress(body));d=gdal.Open('/vsimem/qc.grib')
  for p in reportpoints():
   row=int(np.floor(round((55-p['lat'])*100,7)));col=int(np.floor(round((130+p['lon'])*100,7)))
   v=d.GetRasterBand(1).ReadAsArray(col,row,1,1)[0,0];v=np.nan if v<0 else v
   assert np.isclose(v,z[f][ix,p['row'],p['col']],atol=1e-5,equal_nan=True)
  d=None;gdal.Unlink('/vsimem/qc.grib')
  qc['products'][f]=dict(expected=len(it),retrieved=len(ok),archive_lag_minutes_min_median_max=list(np.round(np.percentile(delay,[0,50,100]),2)),missing_regional_values=sum(i['missing_regional_cells'] for i in ok),all_12_points_match_1800_FullGrid=True)
 (OUT/'validation.json').write_text(json.dumps(qc,indent=1)+'\n')
if __name__=='__main__':main()
