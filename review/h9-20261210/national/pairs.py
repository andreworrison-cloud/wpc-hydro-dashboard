"""Pair similar rain first, then inspect descriptive ground contrasts, never fit labels."""

from itertools import combinations

from evaluate import ROOT, csv, json, math, np, osr, projected, write

atlas = ROOT.parent / "atlas"
data = list(csv.DictReader((atlas / "cases.csv").open()))
assert len(data) == 120
areas = {}
albers = osr.SpatialReference()
albers.ImportFromEPSG(5070)
for path in ["silent-shifts/rain/basins.geojson", "charlotte-shifts/basins/basins.geojson"]:
    for f in json.loads((ROOT.parent / path).read_text())["features"]:
        x = projected(f["geometry"], albers)
        if not x.IsValid():
            x = x.MakeValid()
        areas[f["properties"]["site"]] = x
overlap = {}
for i, j in combinations(sorted(areas), 2):
    a, b = areas[i], areas[j]
    overlap[i, j] = a.Intersection(b).Area() / min(a.Area(), b.Area()) if a.Intersects(b) else 0
out = []
for city, shift in sorted({(r["city"], r["shift"]) for r in data}):
    event = sorted(
        [r for r in data if r["city"] == city and r["shift"] == shift], key=lambda q: q["site"]
    )
    assert len(event) == 10
    for tol in (1.15, 1.25, 1.5):
        pairs = []
        for a, b in combinations(event, 2):
            i, j = a["site"], b["site"]
            if overlap[i, j] > 0.01 or min(float(r["pass2_in"]) for r in (a, b)) < 0.2:
                continue
            if min(float(r["burst_in"]) for r in (a, b)) <= 0:
                continue

            def delta(key):
                return abs(math.log(float(a[key]) / float(b[key])))

            if max(delta("pass2_in"), delta("burst_in")) > math.log(tol) or delta(
                "area_mi2"
            ) > math.log(2):
                continue
            pairs.append((delta("pass2_in") + delta("burst_in"), i, j, a, b))
        used = set()
        for score, i, j, a, b in sorted(pairs):
            if i in used or j in used:
                continue
            used.update([i, j])
            eligible = all(r["peak"] and r["estimated"] == "0" and r["edge"] == "0" for r in (a, b))
            row = dict(
                city=city, shift=shift, ratio_limit=tol, first=i, second=j, eligible=int(eligible)
            )
            for name in (
                "area_mi2",
                "pass2_in",
                "burst_in",
                "sat_pct",
                "imperv_pct",
                "slope_pct",
                "peak",
            ):
                row["diff_" + name] = (
                    round(float(a[name]) - float(b[name]), 6)
                    if name != "peak" or eligible
                    else None
                )
            out.append(row)
write("similar-rain.csv", out)
stats = []
for tol in (1.15, 1.25, 1.5):
    for city in ("clt", "stl"):
        q = [r for r in out if r["ratio_limit"] == tol and r["city"] == city]
        e = [r for r in q if r["eligible"]]
        for name, threshold in [("sat_pct", 5), ("imperv_pct", 10), ("slope_pct", 0.25)]:
            a = [r for r in e if abs(r["diff_" + name]) >= threshold]
            changes = [x["diff_peak"] * np.sign(x["diff_" + name]) for x in a]
            stats.append(
                dict(
                    city=city,
                    ratio_limit=tol,
                    matched=len(q),
                    usable=len(e),
                    field=name,
                    min_diff_pp=threshold,
                    contrasts=len(a),
                    shifts=len({r["shift"] for r in a}),
                    larger_response=sum(x > 0 for x in changes),
                    median_change_cfs_mi2=round(float(np.median(changes)), 4) if changes else None,
                )
            )
write("ground-contrasts.csv", stats)
