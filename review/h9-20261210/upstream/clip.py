"""Crop GRIBs on their native grid, align all 24 quarters and both 6 h fields."""

import json
import math
from datetime import datetime

import numpy as np
from osgeo import gdal

from sources import ROOT, UTC, H, R, sha, tagtime

gdal.UseExceptions()
gdal.SetCacheMax(64 << 20)


def clip(e):
    k = e["id"]
    p = R / (k + "-radar.npz")
    if p.exists():
        return
    end = datetime.strptime(e["end"], "%Y%m%d%H").replace(tzinfo=UTC)
    w, s, east, n = json.loads((ROOT / "boxes.json").read_text())[e["city"]]
    x0 = math.floor((w + 130) * 100) - 3
    x1 = math.ceil((east + 130) * 100) + 3
    y0 = math.floor((55 - n) * 100) - 3
    y1 = math.ceil((55 - s) * 100) + 3
    records = []
    fields = []
    for j in range(26):
        quarter = j < 24
        tag = k + (f"-q{j:02d}.gz" if quarter else f"-{(j - 24) * 6}.gz")
        src = (ROOT / "cache" if quarter else R) / tag
        if not src.exists():
            print("Incomplete", tag, flush=True)
            return
        m = json.loads(src.with_suffix(".gz.source").read_text())
        assert m["sha256"] == sha(src.read_bytes())
        d = gdal.Open("/vsigzip/" + str(src))
        b = d.GetRasterBand(1)
        meta = b.GetMetadata()
        t = end - (23 - j) * H / 4 if quarter else end + (j - 24) * H * 6
        assert (d.RasterXSize, d.RasterYSize, d.RasterCount) == (7000, 3500, 1)
        assert np.allclose(d.GetGeoTransform(), [-130, 0.01, 0, 55, 0, -0.01], rtol=0, atol=1e-6)
        assert int(meta["GRIB_REF_TIME"]) == int(meta["GRIB_VALID_TIME"]) == int(t.timestamp())
        assert (
            meta["GRIB_ELEMENT"]
            == ("RadarOnly_QPE_15M" if quarter else "MultiSensor_QPE_06H_Pass2")
            and meta["GRIB_UNIT"] == "[mm]"
        )
        a = b.ReadAsArray(x0, y0, x1 - x0, y1 - y0).astype(float)
        a[(a < 0) | (a == b.GetNoDataValue()) | ~np.isfinite(a)] = np.nan
        fields.append(a)
        records.append(dict(**m, valid=tagtime(t), product=meta["GRIB_ELEMENT"]))
        b = d = None
    np.savez_compressed(
        p,
        mm=np.array(fields),
        transform=[-130 + 0.01 * x0, 0.01, 0, 55 - 0.01 * y0, 0, -0.01],
        meta=json.dumps(records),
    )
    print("complete", k, flush=True)


if __name__ == "__main__":
    for e in json.loads((ROOT / "events.json").read_text()):
        clip(e)
