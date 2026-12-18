"""Independent six-hour QPF opportunity check, not a substitute for phase or a trial selection."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import csv
import hashlib
import json
import statistics
from osgeo import gdal, osr
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from window.screen import samples

gdal.UseExceptions()
UTC = timezone.utc
cycle = datetime(2026, 12, 18, tzinfo=UTC)
rows = []
for path in [Path("qpf.bin"), *sorted(Path(".").glob("p06m_2026121800f*.grb"))]:
    info = json.loads(Path(str(path)+".json").read_text())
    assert hashlib.sha256(path.read_bytes()).hexdigest() == info["sha256"]
    ds = gdal.Open(str(path))
    proj = ds.GetSpatialRef()
    geo = proj.CloneGeogCS()
    geo.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    trans = osr.CoordinateTransformation(geo, proj)
    inv = gdal.InvGeoTransform(ds.GetGeoTransform())
    for band in range(1, ds.RasterCount+1):
        b = ds.GetRasterBand(band)
        m = b.GetMetadata()
        p = list(map(int,m['GRIB_PDS_TEMPLATE_ASSEMBLED_VALUES'].split()))
        assert m['GRIB_PDS_PDTN']=='8' and m['GRIB_UNIT']=='[kg/(m^2)]' and m['GRIB_ELEMENT'] in ('QPF','APCP06')
        assert p[21] == 1 and p[23] == 1 and p[25:27] == [1,6]
        end = datetime.fromtimestamp(int(m['GRIB_VALID_TIME']), UTC)
        ref = datetime.fromtimestamp(int(m['GRIB_REF_TIME']), UTC)
        start = end-timedelta(hours=6)
        if start < datetime.fromisoformat(info["received"])+timedelta(hours=3):
            continue
        assert ref <= datetime.fromisoformat(info["received"]) and (ref==cycle or path.name=='qpf.bin')
        a = b.ReadAsArray()
        vals = {}
        for metro, i, lat, lon in samples():
            x, y, _ = trans.TransformPoint(lon, lat)
            col, row = map(int, gdal.ApplyGeoTransform(inv, x, y))
            assert 0<=col<ds.RasterXSize and 0<=row<ds.RasterYSize
            mm = float(a[row,col])
            assert 0 <= mm < 2000 and mm != b.GetNoDataValue()
            vals.setdefault(metro, []).append(mm/25.4)
        for metro, v in vals.items():
            assert len(v)==9
            rows.append(dict(source='NDFD' if path.name=='qpf.bin' else 'WPC',metro=metro,
                start_utc=start.isoformat(),end_utc=end.isoformat(),ref_utc=ref.isoformat(),
                n_ge_040=sum(x>=.4 for x in v),median_in=round(statistics.median(v),4),
                max_in=round(max(v),4),**{f'P{i+1}_in':round(x,5) for i,x in enumerate(v)},**info))
if len(rows)!=60 or len({(r['metro'],r['source'],r['end_utc']) for r in rows})!=60:
    raise ValueError('incomplete or duplicate case inputs')
with open('qpf-screen.csv','w') as f:
    w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
for source in ('WPC','NDFD'):
    for city in ('Charlotte','St. Louis'):
        a=[r for r in rows if r['source']==source and r['metro']==city]
        print(source,city,len(a),max(r['max_in'] for r in a),max(r['n_ge_040'] for r in a),sorted((r['median_in'],r['start_utc']) for r in a)[-2:])
