"""IEM FFG, NOAA HRRR and MRMS nearest native cell for the fixed Lambert site. /usr/bin/python3 stl.py."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import csv,gzip,hashlib,io,json,math,tempfile,urllib.request
from pathlib import Path
from osgeo import gdal,osr
gdal.UseExceptions()
root=Path(__file__).resolve().parent
lon,lat=-90.3734,38.7525
def fetch(url,rg=None):
 hdr={'Range':'bytes=%d-%d'%rg} if rg else {}
 with urllib.request.urlopen(urllib.request.Request(url,headers=hdr),timeout=40) as r:
  b=r.read(); assert rg is None or (r.status==206 and r.headers['Content-Range'].startswith('bytes %d-%d/'%rg) and len(b)==rg[1]-rg[0]+1)
  return b,dict(url=url,range=rg,last_modified=r.headers.get('Last-Modified'),sha256=hashlib.sha256(b).hexdigest())
def sample(b,select):
 with tempfile.NamedTemporaryFile(suffix='.grib2') as f:
  f.write(b);f.flush();d=gdal.Open(f.name)
  o=osr.SpatialReference();o.ImportFromEPSG(4326);o.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
  p=d.GetSpatialRef();p.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
  x,y,_=osr.CoordinateTransformation(o,p).TransformPoint(lon,lat);gt=d.GetGeoTransform()
  if p.IsGeographic() and gt[0]>=0 and x<0:x+=360
  u,v=gdal.ApplyGeoTransform(gdal.InvGeoTransform(gt),x,y);c,r=math.floor(u),math.floor(v)
  assert 0<=c<d.RasterXSize and 0<=r<d.RasterYSize,(u,v,gt)
  for i in range(1,d.RasterCount+1):
   band=d.GetRasterBand(i);m=band.GetMetadata()
   if not select(m):continue
   z=float(band.ReadAsArray(c,r,1,1)[0,0]);assert z!=band.GetNoDataValue() and 0<=z<1000
   return z,dict(unit=m['GRIB_UNIT'],var=m['GRIB_ELEMENT'],ref=m['GRIB_REF_TIME'],valid=m['GRIB_VALID_TIME'],grid_dimensions=[d.RasterXSize,d.RasterYSize],col_row=[c,r])
  raise RuntimeError('no expected band')
def hr(h):
 u=f'https://noaa-hrrr-bdp-pds.s3.amazonaws.com/hrrr.20220726/conus/hrrr.t00z.wrfsfcf{h:02d}.grib2'
 b,idx=fetch(u+'.idx');lines=b.decode().splitlines();match=f':d=2022072600:APCP:surface:{h-1}-{h} hour acc fcst:'
 ids=[i for i,v in enumerate(lines) if match in v];assert len(ids)==1
 i=ids[0];lo,hi=int(lines[i].split(':')[1]),int(lines[i+1].split(':')[1])-1
 b,meta=fetch(u+f'?part={lo}',(lo,hi));value,grid=sample(b,lambda m:m.get('GRIB_ELEMENT') in ('APCP','APCP01') and int(m['GRIB_REF_TIME'])==1658793600 and int(m['GRIB_VALID_TIME'])==1658793600+h*3600 and int(m['GRIB_FORECAST_SECONDS'])==(h-1)*3600 and m['GRIB_UNIT']=='[kg/(m^2)]')
 return dict(end_hour=h,water_mm=value,band=grid,source=meta,index_line=lines[i])
def main():
 a='https://mesonet.agron.iastate.edu/archive/data/2022/07/26/model/ffg/5kmffg_2022072600.grib2';fq,fmeta=fetch(a)
 ffg,fg=sample(fq,lambda m:m['GRIB_ELEMENT']=='FFLDG' and int(m['GRIB_REF_TIME'])==1658793600 and m['GRIB_UNIT']=='[kg/(m^2)]' and m['GRIB_PDS_TEMPLATE_ASSEMBLED_VALUES'].split()[25:27]==['1','6'])
 with ThreadPoolExecutor(max_workers=6) as pool: hours=list(pool.map(hr,range(4,10)))
 a='https://noaa-mrms-pds.s3.amazonaws.com/CONUS/MultiSensor_QPE_06H_Pass2_00.00/20220726/MRMS_MultiSensor_QPE_06H_Pass2_00.00_20220726-090000.grib2.gz'
 obs,ometa=fetch(a);qpe,qg=sample(gzip.decompress(obs),lambda m:m['GRIB_ELEMENT']=='MultiSensor_QPE_06H_Pass2' and m['GRIB_UNIT']=='[mm]' and int(m['GRIB_VALID_TIME'])==1658793600+9*3600)
 url='https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=STL&data=all&year1=2022&month1=7&day1=26&year2=2022&month2=7&day2=27&tz=Etc%2FUTC&format=onlycomma&latlon=yes&report_type=3&report_type=4'
 raw,_=fetch(url);metars=[r for r in csv.DictReader(io.StringIO(raw.decode())) if r['metar'].startswith('KSTL') and '2022-07-26 02:50'<r['valid']<'2022-07-26 09:00' and r['valid'].endswith(':51')]
 fixed=[(r['valid'],r['p01i']) for r in metars if r['valid']>='2022-07-26 03:51'];assert len(fixed)==6
 qpf=sum(x['water_mm'] for x in hours)
 out=dict(site='KSTL Lambert',lon=lon,lat=lat,window='2022-07-26 03:00–09:00 UTC',hrrr_hourly=hours,ffg=dict(mm=ffg,source=fmeta,band=fg),mrms=dict(mm=qpe,source=ometa,band=qg),qpf_in=round(qpf/25.4,4),ffg_in=round(ffg/25.4,4),forecast_surplus_in=round((qpf-ffg)/25.4,4),qpe_in=round(qpe/25.4,4),qpe_minus_ffg_in=round((qpe-ffg)/25.4,4),metar=dict(hourly_in=fixed,qualifier='hourly ASOS precipitation for neighboring 02:51–08:51Z period; trace encoded by IEM as 0.0001 in',url=url,temperature_range_F=[min(float(r['tmpf']) for r in metars),max(float(r['tmpf']) for r in metars)]))
 (root/'result.json').write_text(json.dumps(out,indent=2)+'\n');print({k:v for k,v in out.items() if k.endswith('_in')})
if __name__=='__main__':main()
