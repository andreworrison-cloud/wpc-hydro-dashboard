import json
import math
from urllib.parse import urlencode

import numpy as np
from osgeo import ogr

from drainages import geom, spatial, stations
from sources import CITIES, ROOT, graball, save


def boxes(proj):
    out = {}
    for c, *_ in CITIES:
        geos = [geom(s) for s in stations() if s["city"] == c]
        a = np.array(
            [
                (spatial(g) if proj else ogr.CreateGeometryFromJson(json.dumps(g))).GetEnvelope()
                for g in geos
            ]
        )
        out[c] = [float(x) for x in [a[:, 0].min(), a[:, 2].min(), a[:, 1].max(), a[:, 3].max()]]
    return out


def urls():
    for name, (w, s, e, n) in boxes(True).items():
        w, s = [x - 300 for x in [w, s]]
        e, n = [x + 300 for x in [e, n]]
        b = ",".join(
            str(fn((v - 15) / 30) * 30 + 15)
            for fn, v in zip([math.floor] * 2 + [math.ceil] * 2, [w, s, e, n])
        )
        t = "2024-01-01T00:00:00.000Z"
        for tag, k in [("imperv", "Fractional-Impervious-Surface"), ("land", "Land-Cover")]:
            item = k + "-Native_conus_year_data"
            args = dict(
                service="WCS",
                version="1.0.0",
                request="GetCoverage",
                coverage="mrlc_" + item + ":" + item,
                crs="EPSG:5070",
                bbox=b,
                resx=30,
                resy=30,
                format="GeoTIFF",
                time=t + "/" + t,
            )
            yield name + "-" + tag + ".tif", "https://www.mrlc.gov/geoserver/ows?" + urlencode(args)


if __name__ == "__main__":
    save(ROOT / "boxes.json", boxes(False))
    graball(urls(), 2)
