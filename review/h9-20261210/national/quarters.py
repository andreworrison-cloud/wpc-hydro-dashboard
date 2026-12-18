"""Clip only 24 quarter-hours per known case. Missing quarters never contribute zero."""

import sys
from pathlib import Path

import numpy as np
from osgeo import gdal
from pull import (
    CASES,
    D,
    ThreadPoolExecutor,
    datetime,
    get,
    hashlib,
    json,
    timedelta,
    timezone,
)

CACHE = Path(sys.argv[1])
CACHE.mkdir(exist_ok=True, parents=True)
import pull

pull.D = CACHE
gdal.UseExceptions()
gdal.SetCacheMax(40 << 20)


def tasks(c):
    p = "RadarOnly_QPE_15M_00.00"
    for j in range(24):
        t = datetime.strptime(c["end"], "%Y%m%d%H").replace(tzinfo=timezone.utc) - timedelta(
            minutes=15 * (23 - j)
        )
        yield (
            t.strftime("%Y%m%d%H%M") + ".gz",
            f"https://noaa-mrms-pds.s3.amazonaws.com/CONUS/{p}/{t:%Y%m%d}/MRMS_{p}_{t:%Y%m%d-%H%M00}.grib2.gz",
        )


def clip(c):
    n = c["id"]
    frames = []
    records = []
    x, y = round((130 + c["lon"]) * 100) - 28, round((55 - c["lat"]) * 100) - 28
    for tag, url in tasks(c):
        p = CACHE / tag
        if not p.exists():
            records.append(dict(url=url, status="missing"))
            frames.append(np.full((56, 56), np.nan))
            continue
        rec = json.loads((CACHE / (tag + ".json")).read_text())
        assert rec["url"] == url and hashlib.sha256(p.read_bytes()).hexdigest() == rec["sha256"]
        d = gdal.Open("/vsigzip/" + str(p))
        b = d.GetRasterBand(1)
        m = b.GetMetadata()
        t = datetime.strptime(tag[:12], "%Y%m%d%H%M").replace(tzinfo=timezone.utc)
        assert (d.RasterXSize, d.RasterYSize, d.RasterCount) == (7000, 3500, 1)
        assert np.allclose(d.GetGeoTransform(), [-130, 0.01, 0, 55, 0, -0.01], atol=1e-6, rtol=0)
        assert m["GRIB_ELEMENT"] == "RadarOnly_QPE_15M" and m["GRIB_UNIT"] == "[mm]"
        assert int(m["GRIB_VALID_TIME"]) == int(m["GRIB_REF_TIME"]) == int(t.timestamp())
        z = b.ReadAsArray(x, y, 56, 56).astype(float)
        z[(z == b.GetNoDataValue()) | ~np.isfinite(z) | (z < 0)] = np.nan
        frames.append(z)
        rec.update(valid=t.isoformat(), status="ok")
        records.append(rec)
        b = d = None
    np.savez_compressed(
        D / (n + "-quarter.npz"),
        data=np.array(frames),
        transform=[-130 + 0.01 * x, 0.01, 0, 55 - 0.01 * y, 0, -0.01],
        records=json.dumps(records),
    )
    print(n, sum(i["status"] == "ok" for i in records), flush=True)


with ThreadPoolExecutor(4) as pool:
    work = [pool.submit(get, t) for c in CASES for t in tasks(c)]
    for j, c in enumerate(CASES):
        for f in work[24 * j : 24 * j + 24]:
            f.result()
        clip(c)
