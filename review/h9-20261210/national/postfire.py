"""Recheck held-out published records; do not tune a threshold using these events."""

import collections
import csv
import hashlib
import itertools
import json
import statistics
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent
D = ROOT / "raw" / "fire"


def rows(n):
    with (D / (n + ".csv")).open() as f:
        return list(csv.DictReader(f))


def write(n, x):
    with (ROOT / (n + ".csv")).open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(x[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(x)


meta = json.loads((D / "sources.json").read_text())["fires.xlsx"]
p = D.parent / "fires.xlsx"
assert hashlib.sha256(p.read_bytes()).hexdigest() == meta["sha256"]
data = list(load_workbook(p, read_only=True, data_only=True).active.values)
assert data[0][8:12] == ("PropHM23", "dNBR/1000", "KF", "Response")
train = {(r[1].strip(), r[2].strip()) for r in data[1:] if r[4] == "Training"}
primary = [r for r in rows("pairs") if r["primary"] == "True"]
assert len(primary) == 398
groups = collections.defaultdict(list)
for r in primary:
    i = data[int(r["row"]) - 1]
    assert (
        i[4] in ("Test", "Test2") and (i[1].strip(), i[2].strip()) not in train and i[13] == "gauge"
    )
    assert (
        f"{i[1].strip()} / {i[2].strip()}" == r["id"]
        and int(i[3]) == int(r["year"])
        and int(i[11]) == int(r["y"])
    )
    assert i[3] > 2017 and abs(i[17] - float(r["peak"])) < 1e-6
    ref = 14.52 / (0.41 * i[8] + 0.67 * i[9] + 0.70 * i[10])
    assert abs(ref - float(r["ref"])) < 1e-6
    groups[r["id"], r["date"], i[17]].append((i[11], i[8], ref))

out = []
for (fire, date, peak), q in sorted(groups.items()):
    yes = [x for x in q if x[0]]
    no = [x for x in q if not x[0]]
    if not yes or not no:
        continue
    assert len(q) == len(
        set(
            r["site"]
            for r in primary
            if r["id"] == fire and r["date"] == date and abs(float(r["peak"]) - peak) < 1e-6
        )
    )

    def ordered(fn):
        scores = [
            0.5 if fn(a) == fn(b) else float(fn(a) > fn(b)) for a, b in itertools.product(yes, no)
        ]
        return round(statistics.mean(scores), 5)

    out.append(
        dict(
            fire=fire,
            event_key=date,
            peak_i15_mm_h=peak,
            observed=len(yes),
            no_debris=len(no),
            steep_mh_pct_observed=round(100 * statistics.median(y[1] for y in yes), 3),
            steep_mh_pct_no_debris=round(100 * statistics.median(y[1] for y in no), 3),
            steep_mh_pair_fraction=ordered(lambda x: x[1]),
            m1_pair_fraction=ordered(lambda x: -x[2]),
            above_in_observed=sum(peak >= i[2] for i in yes),
            above_in_no_debris=sum(peak >= i[2] for i in no),
        )
    )
write("fire-matches", out)
print(len(groups), "fire / storm key / peak groups;", len(out), "mixed")

# Two previously reviewed radar replays. A reference crossing is NOT an observed outcome.
summary = []
for region, intervals in [("nm", 17), ("co", 15)]:
    reg = {int(r["basin"]): r for r in rows(region + "_registry")}
    hist = collections.defaultdict(list)
    for a in rows(region + "_basin_history"):
        hist[int(a["basin"]), int(a["minutes"])].append(a)
    eligible = []
    ratios = []
    for b, r in reg.items():
        if r["status"] != "compare" or int(r["classified"]) / int(r["total"]) < 0.90:
            continue
        ratios.append(float(r["ratio"]))
        if not 0.90 <= ratios[-1] <= 1.10:
            continue
        cross = {}
        for m in [15, 30]:
            q = hist[b, m]
            assert len(q) == len({i["time"] for i in q}) == intervals and all(
                abs(float(i["reference"]) - float(r["I" + str(m)])) < 1e-5 for i in q
            )
            cross[m] = any(float(i["mean"]) >= float(i["reference"]) for i in q)
        eligible.append((b, cross[15], cross[30], 100 * int(r["mh"]) / int(r["classified"])))
    for u, v in [(True, True), (True, False), (False, True), (False, False)]:
        k = [h for b, x, y, h in eligible if x == u and y == v]
        if not eligible and not (u and v):
            continue
        summary.append(
            dict(
                region=region,
                registry=len(reg),
                class_and_geometry=len(ratios),
                median_area_ratio=round(statistics.median(ratios), 6),
                accepted=len(eligible),
                ends_per_duration=intervals,
                ever_i15=u if eligible else None,
                ever_i30=v if eligible else None,
                features=len(k) if eligible else None,
                median_mh_classified_pct=round(statistics.median(k), 2) if k else None,
            )
        )
write("fire-replay", summary)
