"""South Fork: test cell-count convention and source identity, not model skill."""

import csv
import json
import math
import sys
import zipfile
from pathlib import Path
from urllib.parse import urlencode

import numpy as np

from drainages import spatial
from sources import ROOT, R, get, save, sha


def load_archive(path):
    assert (
        sha(path.read_bytes()) == "aec47162ee522ce443f03d203f09d63c50996e258b646772b10b8abd75161957"
    )
    with zipfile.ZipFile(path) as z:
        prefix = "H9-Postfire-Research/"
        refs = json.loads(z.read(prefix + "input/sources.json"))
        for name in ["nmbas0data.json", "sscheck.json", "nm_registry.csv", "nm_basin_history.csv"]:
            b = z.read(prefix + ("input/" if name.endswith("json") else "validation/") + name)
            if name in refs:
                assert refs[name]["sha256"] == sha(b)
            (R / name).write_bytes(b)
        save(R / "fire-sources.json", {n: refs[n] for n in ["sscheck.json", "nmbas0data.json"]})


def number(geo):
    polygons = geo["coordinates"]
    if geo["type"] == "Polygon":
        polygons = [polygons]
    count = 0
    res = 0
    for polygon in polygons:
        for i, path in enumerate(polygon):
            f = np.array(path, dtype=float)[:, :2] * 10800
            res = max(res, float(np.max(abs(f - np.rint(f)))))
            x, y = np.rint(f.T).astype("i8")
            assert (x[0], y[0]) == (x[-1], y[-1])
            assert not np.any((np.diff(x) != 0) & (np.diff(y) != 0))
            count += (-1 if i else 1) * int(abs(np.dot(x[:-1], np.diff(y))))
    return count, res


def same(a, b):
    return all(abs(a[k] - b[k]) < 1e-5 for k in ("Area_km2", "I15_50", "I30_50", "T", "F", "S"))


def out(name, rows):
    with (ROOT / name).open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main():
    url = (
        "https://services2.arcgis.com/C8EMgrsFcRFL6LrL/arcgis/rest/services/SouthFork_SegmentDebrisFlowProbs/FeatureServer/0/query?"
        + urlencode(
            dict(where="1=1", outFields="*", outSR=4326, returnGeometry="true", f="geojson")
        )
    )
    seg = json.loads(get("segments.geojson", url))["features"]
    assert len(seg) == 1021
    f = json.loads((R / "nmbas0data.json").read_text())["features"]
    other = json.loads((R / "sscheck.json").read_text())["features"]
    regs = {int(i["basin"]): i for i in csv.DictReader((R / "nm_registry.csv").open())}
    history = {}
    for i in csv.DictReader((R / "nm_basin_history.csv").open()):
        history.setdefault((int(i["basin"]), int(i["minutes"])), []).append(i)
    rows = []
    timeline = []
    cell = (math.pi * 6371000 / 10800 / 180) ** 2
    for a in f:
        p = a["properties"]
        k = p["FID"]
        reg = regs[k]
        cells, res = number(a["geometry"])
        g = spatial(a["geometry"])
        area = g.Area() / 1e6
        source = p["Area_km2"]
        err = source * 1e6 - cell * cells
        (s,) = [x for x in seg if same(p, x["properties"])]
        line = spatial(s["geometry"])
        distance = g.Distance(line)
        overlap = g.Intersection(line).Length() / line.Length()
        alt = [x for x in other if same(p, x["properties"])]
        check = (
            100 * g.Intersection(spatial(alt[0]["geometry"])).Area() / g.Area()
            if len(alt) == 1
            else None
        )
        coverage = 100 * int(reg["classified"]) / int(reg["total"])
        ok = (
            reg["status"] == "compare"
            and coverage >= 90
            and check is not None
            and check >= 99
            and distance <= 25
            and res < 0.2
            and abs(err) < 0.1
        )
        row = dict(
            basin=k,
            segment=s["properties"]["FID"],
            cells=cells,
            max_vertex_offset_cells=round(res, 5),
            area_model_km2=round(source, 8),
            area_ground_km2=round(area, 8),
            residual_m2=round(err, 6),
            ratio=round(area / source, 6),
            segment_distance_m=round(distance, 3),
            segment_inside_pct=round(100 * overlap, 3),
            alternate_intersection_pct=round(check, 3) if check is not None else None,
            classified_pct=round(coverage, 3),
            screen=reg["status"],
            replay=int(ok),
        )
        for m in (15, 30):
            ref = p[f"I{m}_50"]
            assert abs(ref - float(reg["I" + str(m)])) < 0.0001
            x = history[k, m]
            if ok:
                assert len(x) == len({i["time"] for i in x}) == 17
                assert all(abs(float(i["reference"]) - ref) < 0.001 for i in x)
                expected = {
                    f"2025-07-08T{t // 60:02d}:{t % 60:02d}Z" for t in range(1110, 1351, 15)
                }
                assert {i["time"] for i in x} == expected
                assert all(math.isfinite(float(i["mean"])) and float(i["mean"]) >= 0 for i in x)
                if k in (125, 137):
                    for i in x:
                        timeline.append(
                            dict(
                                basin=k,
                                minutes=m,
                                end_utc=i["time"],
                                radar_mean_mm_h=i["mean"],
                                reference_mm_h=i["reference"],
                                crossed=int(float(i["mean"]) >= ref),
                            )
                        )
            row["reference_" + str(m)] = round(ref, 4) if ok else None
            row["crossed_" + str(m)] = int(any(float(i["mean"]) >= ref for i in x)) if ok else None
        rows.append(row)
    assert len(rows) == len({r["segment"] for r in rows}) == 192
    out("south-fork-audit.csv", rows)
    assert len(timeline) == 68
    out("south-fork-timing.csv", timeline)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        load_archive(Path(sys.argv[1]))
    main()
