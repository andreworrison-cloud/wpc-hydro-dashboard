"""Unretuned transport check vs a two-metro model; keep responses separate."""

import csv
import sys
import math
from collections import defaultdict
from datetime import datetime
from itertools import combinations

import numpy as np
from scipy.stats import spearmanr


from metrics import table
from sources import CITIES, ROOT, UTC, H

sys.path.insert(0, str(ROOT.parent / "atlas"))
from transfer import compare


def csvrows(p):
    return list(csv.DictReader(p.open()))


pool = csvrows(ROOT.parent / "atlas/cases.csv")
old = [x for x in pool if x["peak"] and x["estimated"] == x["edge"] == "0"]
allrows = csvrows(ROOT / "responses.csv")
assert len(old) == 98 and len(allrows) == 180
fields = ["radar_in", "burst_in", "sat_pct", "imperv_pct", "slope_pct"]
assert not ({"USGS-" + r["site"] for r in old} & {r["site"] for r in allrows})


def cutoff(r):
    return datetime.strptime(r["shift"], "%Y%m%dT%HZ").replace(tzinfo=UTC)


def start(r):
    return datetime.fromisoformat(r["start"].replace("Z", "+00:00"))


def ranking(x, y):
    if len(x) < 3 or len(set(x)) < 2 or len(set(y)) < 2:
        return None
    return float(spearmanr(x, y).statistic)


def score():
    details = []
    for k, city, *_ in CITIES:
        test = [
            r
            for r in allrows
            if r["city"] == k and r["status"] == "approved" and all(r[f] for f in fields)
        ]
        train = [r for r in old if all(abs(start(t) - cutoff(r)) >= 72 * H for t in test)]
        assert len(train) >= 40
        for n in (2, 4, 5):
            pred, truth = compare(train, test, fields[:n])
            for r, p, y in zip(test, pred, truth):
                details.append(
                    dict(
                        city=k,
                        shift=r["shift"],
                        site=r["site"],
                        fields=n,
                        train=len(train),
                        edge=int(r["edge"]),
                        pass2_in=float(r["pass2_in"]),
                        following_in=float(r["following_in"]),
                        pred_log=float(p),
                        obs_log=float(y),
                        error=float(abs(p - y)),
                    )
                )
    table("heldout", details)
    stats = []
    for k in [c[0] for c in CITIES] + ["all"]:
        for subset in ("interior", "all_approved", "wet_interior", "little_following"):
            for n in (2, 4, 5):
                a = [
                    i
                    for i in details
                    if (k == "all" or i["city"] == k)
                    and i["fields"] == n
                    and (subset == "all_approved" or not i["edge"])
                    and (subset != "wet_interior" or i["pass2_in"] >= 0.2)
                    and (subset != "little_following" or i["following_in"] < 0.2)
                ]
                by = defaultdict(list)
                for i in a:
                    by[i["shift"]].append(i)
                ranks = [
                    ranking([r["pred_log"] for r in z], [r["obs_log"] for r in z])
                    for z in by.values()
                ]
                good = [x for x in ranks if x is not None]
                stats.append(
                    dict(
                        region=k,
                        subset=subset,
                        fields=n,
                        n=len(a),
                        train=a[0]["train"] if a and k != "all" else None,
                        mae=round(float(np.mean([i["error"] for i in a])), 5) if a else None,
                        rankable=len(good),
                        median_rank=round(float(np.median(good)), 4) if good else None,
                    )
                )
    table("scores", stats)


def match():
    res = []
    for k in sorted({r["shift"] for r in allrows}):
        for limit in (1.15, 1.25, 1.50):
            choices = []
            for a, b in combinations(
                sorted([r for r in allrows if r["shift"] == k], key=lambda r: r["site"]), 2
            ):
                if not all(
                    r["pass2_in"] and float(r["pass2_in"]) >= 0.2 and float(r["burst_in"]) > 0
                    for r in (a, b)
                ):
                    continue

                def gap(f):
                    return abs(math.log(float(a[f]) / float(b[f])))

                if gap("area_mi2") > math.log(2) or max(
                    gap("pass2_in"), gap("burst_in")
                ) > math.log(limit):
                    continue
                choices.append((gap("pass2_in") + gap("burst_in"), a["site"], b["site"], a, b))
            used = set()
            for _, i, j, a, b in sorted(choices):
                if {i, j} & used:
                    continue
                used.update([i, j])
                ok = all(r["status"] == "approved" and r["edge"] == "0" for r in [a, b])
                row = dict(
                    shift=k,
                    city=a["city"],
                    ratio=limit,
                    first=i,
                    second=j,
                    usable=int(ok),
                    little_following=int(max(float(x["following_in"]) for x in [a, b]) < 0.2),
                )
                for f in (
                    "pass2_in",
                    "burst_in",
                    "imperv_pct",
                    "slope_pct",
                    "sat_pct",
                    "relief_m",
                    "peak",
                ):
                    row["diff_" + f] = (
                        round(float(a[f]) - float(b[f]), 6)
                        if a[f] and b[f] and (f != "peak" or ok)
                        else None
                    )
                res.append(row)
    table("matches", res)
    stats = []
    for limit in (1.15, 1.25, 1.50):
        for k in [c[0] for c in CITIES] + ["all"]:
            p = [q for q in res if q["ratio"] == limit and (k == "all" or q["city"] == k)]
            for f, t in [("imperv_pct", 10), ("sat_pct", 5), ("slope_pct", 0.25), ("relief_m", 50)]:
                a = [q for q in p if q["usable"] and abs(q["diff_" + f]) >= t]
                vals = [np.sign(q["diff_" + f]) * q["diff_peak"] for q in a]
                stats.append(
                    dict(
                        region=k,
                        ratio=limit,
                        field=f,
                        min_gap=t,
                        paired=len(p),
                        usable=sum(q["usable"] for q in p),
                        contrasts=len(a),
                        distinct_pairs=len({(q["first"], q["second"]) for q in a}),
                        distinct_windows=len({q["shift"] for q in a}),
                        greater=sum(v > 0 for v in vals),
                        ties=sum(v == 0 for v in vals),
                        median_dQ=round(float(np.median(vals)), 4) if vals else None,
                    )
                )
    table("contrasts", stats)


if __name__ == "__main__":
    score()
    match()
