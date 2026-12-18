"""Prior-year nominal Annual NLCD WCS windows aligned to native 30-m cells."""

import math

import pyproj
from pull import CASES, ThreadPoolExecutor, get, urlencode


def urls():
    p = pyproj.Transformer.from_crs(4326, 5070, always_xy=True)
    for c in CASES + [dict(id="oregon", end="2026121812")]:
        if c["id"] == "oregon":
            w, s, e, n = p.transform_bounds(-123.75, 45.31, -123.28, 45.70)
        else:
            x, y = p.transform(c["lon"], c["lat"])
            w, s, e, n = x - 15800, y - 15800, x + 15800, y + 15800
        b = ",".join(
            str(fn((a - 15) / 30) * 30 + 15)
            for fn, a in zip([math.floor] * 2 + [math.ceil] * 2, [w, s, e, n])
        )
        year = int(c["end"][:4]) - 1
        t = str(year) + "-01-01T00:00:00.000Z"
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
            yield (
                c["id"] + "-" + tag + ".tif",
                "https://www.mrlc.gov/geoserver/ows?" + urlencode(args),
            )


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(get, urls()))
