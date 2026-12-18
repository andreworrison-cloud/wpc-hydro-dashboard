"""Freeze geometries before using discharge. One non-overlapping pool per city."""

import json
import sys
from collections import Counter

from osgeo import ogr, osr

from sources import CITIES, ROOT, R, save

ogr.UseExceptions()


def spatial(geo):
    a = osr.SpatialReference()
    a.ImportFromEPSG(4326)
    a.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    b = osr.SpatialReference()
    b.ImportFromEPSG(5070)
    g = ogr.CreateGeometryFromJson(json.dumps(geo))
    if not g.IsValid():
        g = g.MakeValid()
    g.Transform(osr.CoordinateTransformation(a, b))
    return g


def assess():
    areas = {}
    records = []
    for s in json.loads((ROOT / "candidates.json").read_text()):
        k = s["site"]
        p = R / (k + ".geojson")
        x = dict(**s, ratio=None, decision="missing polygon")
        records.append(x)
        if not p.exists():
            continue
        a = json.loads(p.read_bytes())["features"]
        if len(a) != 1:
            continue
        geom = a[0]["geometry"]
        g = spatial(geom)
        area = g.Area() / 2589988.110336
        x["ratio"] = round(area / s["area"], 5)
        if not 0.8 <= area / s["area"] <= 1.2:
            x["decision"] = "area disagreement"
            continue

        def shared(h):
            if not g.Intersects(h):
                return False
            intersection = g.Intersection(h)
            return (
                intersection.GetDimension() == 2
                and intersection.Area() / min(g.Area(), h.Area()) > 0.01
            )

        if any(shared(h) for h in areas.values()):
            x["decision"] = "overlap"
            continue
        x["decision"] = "selected"
        areas[k] = g
    return records


def geom(s):
    return json.loads((R / (s["site"] + ".geojson")).read_bytes())["features"][0]["geometry"]


def stations():
    return [
        r for r in json.loads((ROOT / "basins.json").read_text()) if r["decision"] == "selected"
    ]


if __name__ == "__main__":
    rows = assess()
    for city, *_ in CITIES:
        print(city, Counter(i["decision"] for i in rows if i["city"] == city))
    if "--freeze" in sys.argv:
        save(ROOT / "basins.json", rows)
