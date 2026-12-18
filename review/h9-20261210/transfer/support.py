"""Archive small retrospective cells instead of 48 CONUS GRIBs."""

import json
from datetime import datetime

import numpy as np
from osgeo import gdal

from sources import R, sha

gdal.UseExceptions()


def prior_grid(evt, tag):
    k = evt["id"]
    source = R / tag
    src = json.loads((R / (tag + ".source")).read_text())
    grid = R / (k + "-previous.npz")
    t = datetime.fromisoformat(evt["start"])
    rad = np.load(R / (k + "-radar.npz"))
    gt = rad["transform"]
    if not grid.exists():
        assert sha(source.read_bytes()) == src["sha256"]
        ds = gdal.Open("/vsigzip/" + str(source))
        b = ds.GetRasterBand(1)
        m = b.GetMetadata()
        assert m["GRIB_ELEMENT"] == "MultiSensor_QPE_06H_Pass2" and m["GRIB_UNIT"] == "[mm]"
        assert int(m["GRIB_VALID_TIME"]) == int(m["GRIB_REF_TIME"]) == t.timestamp()
        assert np.allclose(ds.GetGeoTransform(), [-130, 0.01, 0, 55, 0, -0.01], atol=1e-6, rtol=0)
        _, h, w = rad["mm"].shape
        prev = b.ReadAsArray(round((gt[0] + 130) * 100), round((55 - gt[3]) * 100), w, h).astype(
            float
        )
        prev[(prev < 0) | (prev == b.GetNoDataValue())] = np.nan
        np.savez_compressed(grid, mm=prev, transform=gt, valid=t.timestamp(), source=src["sha256"])
    with np.load(grid) as a:
        assert (
            int(a["valid"]) == int(t.timestamp())
            and np.array_equal(a["transform"], gt)
            and str(a["source"]) == src["sha256"]
        )
        return a["mm"]
