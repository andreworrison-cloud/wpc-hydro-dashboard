"""Extract original NWM analysis in the full study box; preserve native geometry."""

import hashlib
import json
import math
import sys
from datetime import datetime

import numpy as np
from osgeo import gdal

from sources import ROOT, UTC, H, R

sys.path.insert(0, str(ROOT.parent / "national"))
from evaluate import projected

D = R


def crop(c, cache, t):
    n = c["id"]
    o = D / (n + "-top.tif")
    meta = json.loads((D / (n + "-soil.json")).read_text())
    assert datetime.fromisoformat(meta["valid"]) == t - 8 * H
    assert datetime.fromisoformat(meta["timeCreated"].replace("Z", "+00:00")) < t - 6 * H
    if not o.exists():
        path = cache / (n + ".nc")
        assert hashlib.sha256(path.read_bytes()).hexdigest() == meta["sha256"]
        d = gdal.Open(f'NETCDF:"{path}":SOILSAT_TOP')
        b = d.GetRasterBand(1)
        assert d.GetMetadata()["NC_GLOBAL#model_output_valid_time"] == (t - 8 * H).strftime(
            "%Y-%m-%d_%H:00:00"
        )
        assert int(b.GetMetadata()["NETCDF_DIM_time"]) * 60 == (t - 8 * H).timestamp()
        assert b.GetUnitType() == "1" and abs(b.GetScale() - 0.001) < 1e-9 and b.GetOffset() == 0
        x, dx, _, y, _, dy = d.GetGeoTransform()
        w0, s0, e0, n0 = json.loads((ROOT / "boxes.json").read_text())[c["city"]]
        ring = [[w0, s0], [w0, n0], [e0, n0], [e0, s0], [w0, s0]]
        g = projected(dict(type="Polygon", coordinates=[ring]), d.GetSpatialRef())
        W, E, S, N = g.GetEnvelope()
        i = math.floor((W - x) / dx) - 2
        j = math.floor((N - y) / dy) - 2
        w, h = math.ceil((E - x) / dx) - i + 2, math.ceil((S - y) / dy) - j + 2
        k = gdal.GetDriverByName("GTiff").Create(str(o), w, h, 1, gdal.GDT_Int32)
        k.SetProjection(d.GetProjection())
        k.SetGeoTransform([x + dx * i, dx, 0, y + dy * j, 0, dy])
        k.SetMetadata(
            dict(
                parent_sha256=meta["sha256"],
                valid=meta["valid"],
                field="SOILSAT_TOP",
                window=f"{i},{j},{w},{h}",
            )
        )
        k.GetRasterBand(1).WriteArray(b.ReadAsArray(i, j, w, h))
        k = None
    z = gdal.Open(str(o))
    assert (
        z.GetMetadata()["parent_sha256"] == meta["sha256"]
        and z.GetMetadata()["valid"] == meta["valid"]
    )
    a = z.ReadAsArray()
    return z, np.where((a >= 0) & (a <= 1000), a / 10, np.nan), meta["valid"]


if __name__ == "__main__":
    for e in json.loads((ROOT / "events.json").read_text()):
        d, a, valid = crop(
            e, ROOT / "nwm", datetime.strptime(e["end"], "%Y%m%d%H").replace(tzinfo=UTC)
        )
        print(e["id"], a.shape, valid)
