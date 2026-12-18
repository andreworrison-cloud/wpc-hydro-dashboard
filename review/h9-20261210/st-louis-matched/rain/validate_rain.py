"""Temporal and spatial checks; independent observed point rain from ASOS is a neighboring window."""
import gzip,csv,json,hashlib,io
from fetch_radar import q,m,r,o,names,day,dt,BASE,ROOT,W,E,S,N,C,R,request
from osgeo import gdal
import numpy as np
def main():
 z=np.load(ROOT/'native-crops.npz');sources=json.loads((ROOT/'sources.json').read_text())['frames'];out={}
 for n in names:
  jobs=[j for j in sources if j['product']==n];times=z[n+'_valid'].tolist();pub=z[n+'_archive'].tolist();assert len(times)==len(set(times)) and all(pub)
  lag=[(dt(s)-dt(t)).total_seconds() for t,s in zip(times,pub)]
  assert all(n>=0 for n in lag) and all(a<b for a,b in zip(pub,pub[1:]));data=z[n]
  j=next(j for j in jobs if j['valid'].endswith('12:00:00Z'));raw,h=request(BASE+j['key']);assert hashlib.sha256(raw).hexdigest()==j['sha256_gz']
  path='/vsimem/spot-radar.grib';gdal.FileFromMemBuffer(path,gzip.decompress(raw));d=gdal.Open(path);b=d.GetRasterBand(1);i=times.index(j['valid'])
  for lon,lat in [(-90.3734,38.7525),(-90.239,38.633),(-90.37,38.567),(-90.125,38.875),(-90.95,38.34)]:
   u=int(np.floor(round((lon+130)*100,7)));v=int(np.floor(round((55-lat)*100,7)));val=b.ReadAsArray(u,v,1,1)[0,0];val=np.nan if val<0 else val
   assert np.isclose(val,data[i,v-R,u-C],equal_nan=True)
  d=b=None;gdal.Unlink(path)
  out[n]=dict(frames=len(times),input_archive_lag_min_median_max_sec=np.percentile(lag,[0,50,100]).tolist(),regional_nonfinite=int(np.isnan(data).sum()),full_conus_original_12z_independent_pixel_checks=5)
 lat,lon=38.7525,-90.3734;v=int((N-lat)*100);u=int((lon-W)*100);k=np.flatnonzero(z[o+'_valid']=='2022-07-26T09:00:00Z')[0]
 p2=float(z[o][k,v,u])/25.4
 assert round(p2,4)==4.5157, 'must match separately decoded native 6h Pass 2 03–09Z at Lambert'
 link='https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=STL&data=all&year1=2022&month1=7&day1=26&year2=2022&month2=7&day2=27&tz=Etc%2FUTC&format=onlycomma&latlon=yes&report_type=3&report_type=4'
 raw,_=request(link);obs=[row for row in csv.DictReader(io.StringIO(raw.decode())) if row['metar'].startswith('KSTL') and '2022-07-26 03:50'<row['valid']<'2022-07-26 09:00' and row['valid'].endswith(':51')];assert len(obs)==6
 eas=round(sum(float(row['p01i']) for row in obs),3)
 times=z[q+'_valid'];rr_sel=[i for i,t in enumerate(times) if '03:00:00Z'<t[11:]<='09:00:00Z'];assert len(rr_sel)==24
 rr=float(np.sum(z[q][rr_sel,v,u]))/25.4
 out['Lambert']=dict(station='KSTL',station_lat=lat,station_lon=lon,native_cell_lat=z['lat'][v],native_cell_lon=z['lon'][u],multisensor6h_part2_03_09z_in=round(p2,4),radar_only_quarter_hour_sum_03_09z_in=round(rr,4),asos_adjacent_0251_0851z_in=eas,asos_terms=[(s['valid'],s['p01i']) for s in obs],asos_source=link,interpretation='9-minute shifted six METAR hourly amounts; trace represented as 0.0001 in by IEM. Rain gauge is point scale. Gauge corrections can influence multisensor QPE.')
 (ROOT/'validation.json').write_text(json.dumps(out,indent=1)+'\n');print(out)
if __name__=='__main__':main()
