"""Check nearby CoCoRaHS daily gauges within both matched drainages against same-window MRMS. GDAL/OGR required."""
import csv,datetime as dt,gzip,hashlib,io,json,argparse
from pathlib import Path
from urllib.request import Request,urlopen
from osgeo import gdal,ogr
gdal.UseExceptions()
a=argparse.ArgumentParser();a.add_argument('--cache',type=Path,required=True);a=a.parse_args();c=a.cache;c.mkdir(parents=True,exist_ok=True);out=Path(__file__).resolve().parent
sites=['07019150','07019175'];log={}
def get(name,url):
 p=c/name
 if not p.exists():
  with urlopen(Request(url,headers={'User-Agent':'WPC-historical-research'}),timeout=40) as f:p.write_bytes(f.read())
 b=p.read_bytes();log[name]=dict(url=url,sha256=hashlib.sha256(b).hexdigest());return b
obs=get('cocorahs24.csv','https://data.cocorahs.org/cocorahs/export/exportreports.aspx?ReportType=Daily&Format=CSV&StartDate=2022-07-25&EndDate=2022-07-26&State=MO')
rain=get('pass2_24_12.grib2.gz','https://noaa-mrms-pds.s3.amazonaws.com/CONUS/MultiSensor_QPE_24H_Pass2_00.00/20220726/MRMS_MultiSensor_QPE_24H_Pass2_00.00_20220726-120000.grib2.gz')
p='/vsimem/mrms.grib2';gdal.FileFromMemBuffer(p,gzip.decompress(rain));d=gdal.Open(p);band=d.GetRasterBand(1);gt=d.GetGeoTransform();md=band.GetMetadata()
assert md['GRIB_UNIT']=='[mm]' and md['GRIB_ELEMENT']=='MultiSensor_QPE_24H_Pass2' and int(md['GRIB_VALID_TIME'])==int(dt.datetime(2022,7,26,12,tzinfo=dt.timezone.utc).timestamp()); assert abs(gt[1]-.01)<1e-6
basins={f['properties']['site']:ogr.CreateGeometryFromJson(json.dumps(f['geometry'])) for f in json.load(open(out/'basins.geojson'))['features'] if f['properties']['site'] in sites}
rows=list(csv.DictReader(io.StringIO(obs.decode()),skipinitialspace=True));data=[]
for row in rows:
 if row['ObservationDate']!='2022-07-26' or row['ObservationTime']!='07:00 AM':continue
 xy=float(row['Longitude']),float(row['Latitude']);point=ogr.Geometry(ogr.wkbPoint);point.AddPoint_2D(*xy)
 for k,poly in basins.items():
  if not poly.Contains(point):continue
  prev=[r for r in rows if r['StationNumber']==row['StationNumber'] and r['ObservationDate']=='2022-07-25']
  x,y=int((xy[0]-gt[0])/gt[1]),int((xy[1]-gt[3])/gt[5]);mm=float(band.ReadAsArray(x,y,1,1)[0,0]);assert mm>=0
  data.append(dict(basin=k,station=row['StationNumber'],name=row['StationName'],lon=xy[0],lat=xy[1],previous_observation_local=prev[0]['ObservationTime'] if prev else '',observation_local='07:00 CDT',end_time='2022-07-26T12:00:00Z',observer_precip_in=row['TotalPrecipAmt'],mrms_24h_pass2_cell_in=round(mm/25.4,2)))
print(data);band=d=None;gdal.Unlink(p)
with (out/'featured_rain_observers.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(sorted(data,key=lambda x:x['station']))
(out/'rain_observer_sources.json').write_text(json.dumps(log,indent=2)+'\n')
