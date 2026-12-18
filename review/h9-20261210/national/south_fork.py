"""Separately confirm original gauge depths, polygon correspondence and burn area."""

from evaluate import (
    UTC,
    D,
    datetime,
    hashlib,
    json,
    np,
    ogr,
    osr,
    projected,
    timedelta,
    write,
)

P = D / "fire"
sources = json.loads((P / "sources.json").read_text())


def source(k):
    b = (P / k).read_bytes()
    assert hashlib.sha256(b).hexdigest() == sources[k]["sha256"]
    return json.loads(b)["features"]


codes = json.loads((P / "baer-key.json").read_text())["response"]["features"]
assert {q["attributes"]["gridcode"]: q["attributes"]["Severity"] for q in codes} == {
    1: "Unburned to Low",
    2: "Low",
    3: "Moderate",
    4: "High",
}


def geom(f):
    g = ogr.CreateGeometryFromJson(json.dumps(f["geometry"]))
    if not g.IsValid():
        before = g.GetArea()
        g = g.MakeValid()
        assert g.IsValid() and abs(g.GetArea() - before) < 0.01
    return g


ref = osr.SpatialReference()
ref.ImportFromEPSG(26913)
severity = sum([source(k + ".json") for k in ("soil0", "sfclass", "soil4")], [])
assert sorted(i["properties"]["FID"] for i in severity) == list(range(1, 5458))
mapped = [(geom(f), int(f["properties"]["gridcode"])) for f in severity]
assert set(h for _, h in mapped) == {1, 2, 3, 4}
pr = source("nmgeo.json")
alt = source("sscheck.json")
obs = source("nmgage.json")
stations = source("nms.json")
rad = np.load(D / "ruidoso-quarter.npz")
rows = []
for b, site in [(137, "USGS-332108105424930"), (125, "USGS-332133105415530")]:
    (f,) = [q for q in pr if q["properties"]["FID"] == b]
    g = geom(f)
    m = f["properties"]
    (other,) = [
        q
        for q in alt
        if all(abs(q["properties"][k] - m[k]) < 1e-6 for k in ("Area_km2", "I15_50", "I30_50"))
    ]
    h = projected(other["geometry"], ref)
    eq = osr.SpatialReference()
    eq.ImportFromEPSG(5070)
    z = g.Clone()
    z.Transform(osr.CoordinateTransformation(ref, eq))
    assert abs(z.Area() / g.Area() - 1) < 0.002
    area_ratio = g.Area() / 1e6 / m["Area_km2"]
    frac = g.Intersection(h).Area() / g.Area()
    assert frac > 0.99
    ar = np.zeros(5)
    for a, k in mapped:
        if g.Intersects(a):
            ar[k] += g.Intersection(a).Area()
    assert 0.90 <= ar.sum() / g.Area() <= 1.0001
    (st,) = [
        f
        for f in stations
        if f["properties"]["monitoring_location_id"] == site
        and f["properties"]["primary"] == "Primary"
        and f["properties"]["computation_identifier"] == "Decumulated"
    ]
    assert g.Contains(projected(st["geometry"], ref))
    records = [
        r["properties"] for r in obs if r["properties"]["time_series_id"] == st["properties"]["id"]
    ]
    x, dx, _, y, _, dy = rad["transform"]
    weight = np.zeros(rad["data"].shape[1:])
    for j, i in np.ndindex(weight.shape):
        e, n = x + i * dx, y + j * dy
        polygon = dict(
            type="Polygon",
            coordinates=[[[e, n], [e + dx, n], [e + dx, n + dy], [e, n + dy], [e, n]]],
        )
        cell = projected(polygon, ref)
        if g.Intersects(cell):
            weight[j, i] = g.Intersection(cell).Area() / g.Area()
    assert abs(weight.sum() - 1) < 1e-5
    for duration in [15, 30]:
        t = datetime(2025, 7, 8, 21, tzinfo=UTC)
        stamps = [t - timedelta(minutes=k) for k in range(0, duration, 5)]
        seq = [i for i in records if datetime.fromisoformat(i["time"]) in stamps]
        assert len(seq) == len(stamps) == len({a["time"] for a in seq})
        assert all(
            i["parameter_code"] == "00045"
            and i["unit_of_measure"] == "in"
            and i["monitoring_location_id"] == site
            and not i["qualifier"]
            and float(i["value"]) >= 0
            for i in seq
        )
        value = sum(float(i["value"]) for i in seq) * 25.4 * 60 / duration
        q = rad["data"][12 - duration // 15 : 12].sum(axis=0) * 60 / duration
        assert np.isfinite(q[weight > 0]).all()
        basin = np.average(q[weight > 0], weights=weight[weight > 0])
        rows.append(
            dict(
                basin=b,
                station=site,
                minutes=duration,
                utc=t.isoformat(),
                gauge_mm_h=round(value, 3),
                rain_status="/".join(sorted({i["approval_status"] for i in seq})),
                area_mean_radar_mm_h=round(basin, 3),
                area_km2=round(g.Area() / 1e6, 5),
                equal_area_km2=round(z.Area() / 1e6, 5),
                listed_area_km2=round(m["Area_km2"], 5),
                area_ratio=round(area_ratio, 6),
                reference_status="consistent area"
                if 0.90 <= area_ratio <= 1.10
                else "held for area discrepancy",
                share_in_other_map_pct=round(frac * 100, 3),
                classified_pct=round(ar.sum() * 100 / g.Area(), 3),
                mh_classified_pct=round(ar[3:].sum() * 100 / ar.sum(), 3),
            )
        )
write("south-fork.csv", rows)
