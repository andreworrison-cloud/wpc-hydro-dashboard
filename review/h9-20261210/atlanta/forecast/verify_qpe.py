"""Separate retrospective 17–20Z MRMS Pass 2 comparison; never treated as a live cue."""
from pathlib import Path
import csv,datetime as dt,gzip,hashlib,json,math
from urllib.request import urlopen
from osgeo import gdal
gdal.UseExceptions()
O=Path(__file__).resolve().parent;C=O.parent/'cache';C.mkdir(exist_ok=True,parents=True)
u='https://noaa-mrms-pds.s3.amazonaws.com/CONUS/MultiSensor_QPE_03H_Pass2_00.00/20261204/MRMS_MultiSensor_QPE_03H_Pass2_00.00_20261204-200000.grib2.gz'
p=C/'mrms-20.gz'
if not p.exists():p.write_bytes(urlopen(u,timeout=35).read())
g=C/'mrms-20.grib2';g.write_bytes(gzip.decompress(p.read_bytes()));ds=gdal.Open(str(g));b=ds.GetRasterBand(1);m=b.GetMetadata();gt=ds.GetGeoTransform()
assert m['GRIB_ELEMENT']=='MultiSensor_QPE_03H_Pass2' and m['GRIB_UNIT']=='[mm]' and dt.datetime.fromtimestamp(int(m['GRIB_VALID_TIME']),dt.timezone.utc)==dt.datetime(2026,12,4,20,tzinfo=dt.timezone.utc)
frows=[r for r in csv.DictReader((O/'forecast_points.csv').open()) if r['duration_h']=='3']
rows=[]
for site in dict.fromkeys(r['site'] for r in frows):
    items=[r for r in frows if r['site']==site]; assert len(items)==2 and all(r['eligible']=='1' for r in items)
    y=float(items[0]['lat']);x=float(items[0]['lon'])
    # Tabulated LSR positions are rounded to 0.01°, almost exactly MRMS grid edges.
    # Use native nearest-to-site cell plus four estimates at ±0.0049° to expose rounding sensitivity.
    def cell(lon,lat):
        c=math.floor((lon-gt[0])/gt[1]);r=math.floor((lat-gt[3])/gt[5]);v=float(b.ReadAsArray(c,r,1,1)[0,0]);assert v>=0;return v/25.4,r,c
    v,i,j=cell(x,y);around=[cell(x+dx,y+dy)[0] for dx in (-.0049,.0049) for dy in (-.0049,.0049)]
    rows.append(dict(site=site,role=items[0]['site_role'],qpe_in=round(v,4),qpe_min_rounded_location_in=round(min(around),4),qpe_max_rounded_location_in=round(max(around),4),mrms_row=i,mrms_col=j,
                     hrrr12_qpf_in=float(items[0]['qpf_in']),hrrr15_qpf_in=float(items[1]['qpf_in']),ffg12_pair_in=float(items[0]['ffg_in']),ffg15_pair_in=float(items[1]['ffg_in'])))
(O/'matched_qpe.json').write_text(json.dumps(dict(source=u,sha256_compressed=hashlib.sha256(p.read_bytes()).hexdigest(),metadata=m,window='2026-12-04 17:00–20:00 UTC',comment='Retrospective Pass 2, not an as-of radar cue. Nearest native ~1-km cell, versus forecasts and guidance sampled on the native ~3-km HRRR grid. Coordinate-rounding sensitivity is illustrative and not a positional error estimate.',sites=rows),indent=2)+'\n')
