"""Evaluate fixed neighborhoods and frozen Oregon polygons without fitting or ranking."""

import csv
import math
import sys
from pathlib import Path

import numpy as np
import pyproj
from osgeo import gdal, ogr, osr
from pull import CASES, ROOT, D, datetime, hashlib, json, timedelta, timezone

sys.path.insert(0, str(ROOT.parent / "atlas"))
from basins import average, weights

gdal.UseExceptions()
ogr.UseExceptions()
UTC = timezone.utc
H = timedelta(hours=1)
geod = pyproj.Geod(ellps="WGS84")


def write(fn, rows):
    with (ROOT / fn).open("w") as f:
        a = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        a.writeheader()
        a.writerows(rows)


def ring(c, r):
    a = np.arange(360, dtype=float)
    x, y, _ = geod.fwd(a * 0 + c["lon"], a * 0 + c["lat"], a, 1000 * r + 0 * a)
    path = np.stack([x, y], axis=-1).tolist()
    return dict(type="Polygon", coordinates=[path + [path[0]]])


def projected(geo, crs):
    g = ogr.CreateGeometryFromJson(json.dumps(geo))
    src = osr.SpatialReference()
    src.ImportFromEPSG(4326)
    for s in src, crs:
        s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    g.Transform(osr.CoordinateTransformation(src, crs))
    return g


def projected_weights(geo, d, factor):
    ref = d.GetSpatialRef()
    g = projected(geo, ref)
    W, E, S, N = g.GetEnvelope()
    x, dx, _, y, _, dy = d.GetGeoTransform()
    assert (
        dx > 0
        and dy < 0
        and x <= W < E <= x + d.RasterXSize * dx
        and y + d.RasterYSize * dy <= S < N <= y
    )
    vec = ogr.GetDriverByName("Memory").CreateDataSource("")
    ly = vec.CreateLayer("polygon", srs=ref, geom_type=g.GetGeometryType())
    f = ogr.Feature(ly.GetLayerDefn())
    f.SetGeometry(g)
    ly.CreateFeature(f)
    h, w = d.RasterYSize, d.RasterXSize
    dst = gdal.GetDriverByName("MEM").Create("", w * factor, h * factor, 1, gdal.GDT_Byte)
    dst.SetProjection(ref.ExportToWkt())
    dst.SetGeoTransform((x, dx / factor, 0, y, 0, dy / factor))
    assert gdal.RasterizeLayer(dst, [1], ly, burn_values=[1]) == 0
    a = dst.ReadAsArray().reshape(h, factor, w, factor).sum(axis=(1, 3)).astype(float)
    assert abs(a.sum() * abs(dx * dy) / factor**2 / g.GetArea() - 1) < 0.01
    return a / a.sum()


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
        g = projected(ring(c, 15), d.GetSpatialRef())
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


def cover(n, geo, year):
    sp = np.load(D / (n + "-slope.npz"))
    sl = sp["data"].astype(float)
    sl[sl < 0] = np.nan
    slope, scov = average(sl * 100, weights(geo, sp["transform"], sl.shape))
    fields = []
    for name in ("land", "imperv"):
        p = D / (n + "-" + name + ".tif")
        assert ("time=" + str(year) + "-") in json.loads(Path(str(p) + ".json").read_text())["url"]
        d = gdal.Open(str(p))
        assert d.GetSpatialRef().GetAuthorityCode(None) == "5070"
        assert np.allclose(np.array(d.GetGeoTransform())[[1, 2, 4, 5]], [30, 0, 0, -30], atol=1e-5)
        fields.append((d.GetGeoTransform(), d.ReadAsArray()))
    assert np.allclose(fields[0][0], fields[1][0], rtol=0, atol=0.01)
    l, a = fields[0][1], fields[1][1]
    wt = projected_weights(geo, d, 1)
    known = np.isin(l, [11, 12, 21, 22, 23, 24, 31, 41, 42, 43, 52, 71, 81, 82, 90, 95])
    land = known & (l != 11)
    assert wt[land].sum() > 0.25
    total = wt[known].sum()
    val, cov = average(np.where(a <= 100, a, np.nan), wt * land / wt[land].sum())
    if total < 0.90:
        val = None
    return dict(
        nlcd_year=year,
        lc_cov_pct=round(100 * total, 2),
        land_pct=round(100 * wt[land].sum(), 2),
        imperv_land_pct=val,
        imp_cov_pct=cov,
        slope_pct=slope,
        slope_cov_pct=scov,
    )


def rain(c, t):
    d = gdal.Open("/vsigzip/" + str(D / (c["id"] + ".grib2.gz")))
    b = d.GetRasterBand(1)
    m = b.GetMetadata()
    assert (d.RasterXSize, d.RasterYSize, d.RasterCount) == (7000, 3500, 1)
    assert np.allclose(d.GetGeoTransform(), [-130, 0.01, 0, 55, 0, -0.01], atol=1e-6, rtol=0)
    assert (
        m["GRIB_ELEMENT"] == "MultiSensor_QPE_06H_Pass2"
        and m["GRIB_UNIT"] == "[mm]"
        and "6-hour" in m["GRIB_COMMENT"]
    )
    assert m["GRIB_DISCIPLINE"] == "209" and m["GRIB_PDS_TEMPLATE_NUMBERS"].split()[:2] == [
        "6",
        "39",
    ]
    assert int(m["GRIB_VALID_TIME"]) == int(m["GRIB_REF_TIME"]) == int(t.timestamp())
    x, y = round((130 + c["lon"]) * 100) - 28, round((55 - c["lat"]) * 100) - 28
    z = b.ReadAsArray(x, y, 56, 56).astype(float)
    z[(z == b.GetNoDataValue()) | ~np.isfinite(z) | (z < 0)] = np.nan
    return z / 25.4, [-130 + 0.01 * x, 0.01, 0, 55 - 0.01 * y, 0, -0.01]


def reports(c, t):
    for ft in json.loads((D / (c["id"] + ".geojson")).read_text())["features"]:
        q = ft["properties"]
        if q["typetext"] != "FLASH FLOOD":
            continue
        assert q["wfo"] == c["wfo"]
        valid = datetime.fromisoformat(q["valid"].replace("Z", "+00:00"))
        issued = datetime.strptime(q["product_id"][:12], "%Y%m%d%H%M").replace(tzinfo=UTC)
        km = geod.inv(c["lon"], c["lat"], q["lon"], q["lat"])[2] / 1000
        if km <= 15 and t - 6 * H <= valid < t + 6 * H:
            yield dict(
                id=c["id"],
                distance_km=round(km, 4),
                within_5km=km <= 5,
                valid=q["valid"],
                issue=issued.isoformat(),
                period="in" if valid < t else "after",
                issued_by_end=issued <= t,
                source=q["source"],
                place=q["city"],
                lat=q["lat"],
                lon=q["lon"],
                product=q["product_id"],
            )


def main(cache):
    rows, logs = [], []
    for p in sorted(D.glob("*.json")):
        if not p.name.endswith("-soil.json"):
            assert (
                hashlib.sha256(p.with_suffix("").read_bytes()).hexdigest()
                == json.loads(p.read_text())["sha256"]
            )
    for c in CASES:
        t = datetime.strptime(c["end"], "%Y%m%d%H").replace(tzinfo=UTC)
        d, a, v = crop(c, cache, t)
        z, gt = rain(c, t)
        log = list(reports(c, t))
        logs.extend(log)
        for r in (5, 15):
            g = ring(c, r)
            w = weights(g, gt, z.shape)
            q, cov = average(z, w)
            s, sc = average(a, projected_weights(g, d, 40))
            ls = [i for i in log if (r == 15 or i["within_5km"]) and i["period"] == "in"]
            rows.append(
                dict(
                    id=c["id"],
                    radius_km=r,
                    start=(t - 6 * H).isoformat(),
                    end=t.isoformat(),
                    rain_in=q,
                    rain_cov_pct=cov,
                    soil_valid=v,
                    top_sat_pct=s,
                    sat_cov_pct=sc,
                    **cover(c["id"], g, t.year - 1),
                    in_window=len(ls),
                    issued_by_end=sum(i["issued_by_end"] for i in ls),
                )
            )
    write("neighborhoods.csv", rows)
    write("reports.csv", sorted(logs, key=lambda a: (a["id"], a["valid"], a["issue"])))
    sites = json.loads((ROOT.parent / "atlas/web/oregon.json").read_text())["stations"]
    write(
        "oregon.csv",
        [
            dict(site=i["site"], river=i["name"], **cover("oregon", i["geometry"], 2025))
            for i in sites
        ],
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else D)
