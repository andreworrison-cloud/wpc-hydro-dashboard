"""Post hoc diagnostic over new cities. Do not promote features based on this archive."""

import math
from collections import defaultdict

import numpy as np

from diagnostics import allrows, compare, csvrows, fields, ranking, start
from metrics import table
from sources import CITIES, ROOT, H

dur = {(r["shift"], r["site"]): r for r in csvrows(ROOT / "duration.csv")}
assert len(dur) == 180
rows = [
    {**i, **dur[i["shift"], i["site"]]}
    for i in allrows
    if i["status"] == "approved" and i["edge"] == "0"
]
assert len(rows) == 125
for r in rows:
    for k in ["max60_in", "prior_in"]:
        r[k + "_ln"] = math.log1p(float(r[k]))
matched = []
for r in csvrows(ROOT / "matches.csv"):
    if r["usable"] != "1" or r["ratio"] != "1.25":
        continue
    a, b = [dur[r["shift"], r[x]] for x in ("first", "second")]
    x, y = [float(t["max60_in"]) for t in (a, b)]
    matched.append(
        dict(
            shift=r["shift"],
            first=r["first"],
            second=r["second"],
            prior_first=a["prior_in"],
            prior_second=b["prior_in"],
            abs_diff_prior=round(abs(float(a["prior_in"]) - float(b["prior_in"])), 6),
            hour_ratio=round(max(x, y) / min(x, y), 4),
            diff_peak=r["diff_peak"],
        )
    )
table("match-audit", matched)
checks = []
tests = {
    "rain": fields[:2],
    "rain_ground": fields[:4],
    "rain_ground_hour": fields[:4] + ["max60_in_ln"],
    "rain_ground_prior": fields[:4] + ["prior_in_ln"],
    "rain_ground_hour_prior": fields[:4] + ["max60_in_ln", "prior_in_ln"],
    "rain_ground_hour_prior_terrain": fields[:4]
    + ["max60_in_ln", "prior_in_ln", "slope_pct", "relief_m"],
}
for k, city, *_ in CITIES:
    test = [r for r in rows if r["city"] == k]
    train = [
        r for r in rows if r["city"] != k and all(abs(start(t) - start(r)) >= 72 * H for t in test)
    ]
    assert not ({r["site"] for r in train} & {r["site"] for r in test})
    for method, cols in tests.items():
        pred, truth = compare(train, test, cols)
        for r, p, y in zip(test, pred, truth):
            checks.append(
                dict(
                    city=k,
                    site=r["site"],
                    shift=r["shift"],
                    mode=method,
                    n_train=len(train),
                    pred_log=float(p),
                    obs_log=float(y),
                    err=float(abs(p - y)),
                    wet=float(r["pass2_in"]) >= 0.20,
                )
            )
table("exploratory-predictions", checks)
out = []
for k in [c[0] for c in CITIES] + ["all"]:
    for name in tests:
        for wet in [False, True]:
            sel = [
                x
                for x in checks
                if (k == "all" or x["city"] == k) and x["mode"] == name and (not wet or x["wet"])
            ]
            groups = defaultdict(list)
            for r in sel:
                groups[r["shift"]].append(r)
            ranks = [
                ranking([r["pred_log"] for r in a], [r["obs_log"] for r in a])
                for a in groups.values()
            ]
            ok = [x for x in ranks if x is not None]
            out.append(
                dict(
                    region=k,
                    mode=name,
                    wet_only=int(wet),
                    n=len(sel),
                    rankable=len(ok),
                    mae=round(float(np.mean([x["err"] for x in sel])), 5) if sel else None,
                    median_rank=round(float(np.median(ok)), 5) if ok else None,
                )
            )
table("exploratory", out)
