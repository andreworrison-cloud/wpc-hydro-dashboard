"""Apply the same completeness checks before inspecting response across sites."""

import csv
import json
import math
import statistics
import sys
from datetime import datetime

import numpy as np


from cropsoil import crop
from drainages import geom, stations
from sources import ROOT, UTC, H, R, tagtime

sys.path.insert(0, str(ROOT.parent / "national"))
from evaluate import average, gdal, projected, projected_weights, weights


def table(name, rows):
    with (ROOT / (name + ".csv")).open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def subset(d, g):
    s = d.GetSpatialRef()
    x, dx, _, y, _, dy = d.GetGeoTransform()
    W, E, S, N = projected(g, s).GetEnvelope()
    i, j = math.floor((W - x) / dx) - 1, math.floor((N - y) / dy) - 1
    w, h = math.ceil((E - x) / dx) - i + 1, math.ceil((S - y) / dy) - j + 1
    assert 0 <= i < i + w <= d.RasterXSize and 0 <= j < j + h <= d.RasterYSize
    z = gdal.GetDriverByName("MEM").Create("", w, h, 1, gdal.GDT_Byte)
    z.SetProjection(d.GetProjection())
    z.SetGeoTransform([x + i * dx, dx, 0, y + j * dy, 0, dy])
    return z, (i, j, w, h)


def ground(s):
    g = geom(s)
    k = s["city"]
    d = gdal.Open(str(R / (k + "-land.tif")))
    a = gdal.Open(str(R / (k + "-imperv.tif")))
    assert np.allclose(d.GetGeoTransform(), a.GetGeoTransform(), atol=0.01, rtol=0)
    assert all(
        v.GetSpatialRef().GetAuthorityCode(None) == "5070"
        and abs(v.GetGeoTransform()[1] - 30) < 1e-4
        for v in [d, a]
    )
    z, box = subset(d, g)
    wt = projected_weights(g, z, 1)
    l = d.GetRasterBand(1).ReadAsArray(*box)
    imp = a.GetRasterBand(1).ReadAsArray(*box)
    ok = np.isin(l, [11, 12, 21, 22, 23, 24, 31, 41, 42, 43, 52, 71, 81, 82, 90, 95])
    land = ok & (l != 11)
    val, ic = average(np.where(imp <= 100, imp, np.nan), wt * land / wt[land].sum())
    assert wt[ok].sum() >= 0.9 and wt[land].sum() > 0.25
    sp = np.load(R / (k + "-slope.npz"))
    el = np.load(R / (k + "-elevation.npz"))
    assert np.array_equal(sp["transform"], el["transform"])
    slope = sp["data"].astype(float)
    zz = el["data"].astype(float)
    wt = weights(g, sp["transform"], slope.shape)
    mean, sc = average(np.where(slope >= 0, slope * 100, np.nan), wt)
    valid = (zz > -500) & np.isfinite(zz) & (wt > 0)
    rank = np.argsort(zz[valid])
    a = np.cumsum(wt[valid][rank])

    def percentile(q):
        return zz[valid][rank][np.searchsorted(a, a[-1] * q)]

    relief = round(float(percentile(0.9) - percentile(0.1)), 2) if a.size and a[-1] >= 0.9 else None
    return dict(
        site=s["site"],
        city=k,
        name=s["name"],
        area_mi2=s["area"],
        area_ratio=s["ratio"],
        imperv_pct=val,
        imp_cov_pct=ic,
        slope_pct=mean,
        slope_cov_pct=sc,
        relief_m=relief,
        elev_cov_pct=round(100 * wt[valid].sum(), 4),
    )


def discharge(s, t, records):
    ts = {}
    n = 0
    flags = set()
    provisional = 0
    for a in records:
        if a["time_series_id"] != s["series"]:
            continue
        assert (
            a["monitoring_location_id"] == s["site"]
            and a["unit_of_measure"] == "ft^3/s"
            and a["statistic_id"] == "00011"
            and a["parameter_code"] == "00060"
        )
        j = datetime.fromisoformat(a["time"].replace("Z", "+00:00"))
        assert t - 3 * H <= j <= t + 12 * H and j not in ts
        n += 1
        if a["approval_status"] != "Approved":
            provisional += 1
            continue
        if a["value"] is None or not np.isfinite(float(a["value"])) or float(a["value"]) < 0:
            continue
        flags.update(a["qualifier"] or [])
        ts[j] = float(a["value"])
    before = sorted(j for j in ts if j < t)
    after = sorted(j for j in ts if j >= t)

    def complete(times, left, right):
        return bool(
            times
            and times[0] - left <= H / 4
            and right - times[-1] <= H / 4
            and all(b - a <= H / 2 for a, b in zip(times, times[1:]))
            and all(
                any(left + i * H / 2 <= j < left + (i + 1) * H / 2 for j in times)
                for i in range(int(2 * (right - left) / H))
            )
        )

    reason = "approved"
    if not n:
        reason = "no observations"
    elif provisional:
        reason = "nonapproved"
    elif not complete(before, t - 3 * H, t) or not complete(after, t, t + 12 * H):
        reason = "time gaps"
    elif flags - {"REVISED"}:
        reason = "qualified"
    baseline = high = rise = pt = edge = None
    if reason == "approved":
        baseline = statistics.median(ts[j] for j in before)
        high = max(ts[j] for j in after)
        pt = tagtime(next(j for j in after if ts[j] == high))
        edge = int(any(j >= t + 11.5 * H and ts[j] == high for j in after))
        rise = round((high - baseline) / s["area"], 5)
    return dict(
        samples=n,
        nonapproved=provisional,
        qualifiers="|".join(sorted(flags)),
        status=reason,
        baseline_cfs=baseline,
        highest_cfs=high,
        peak_utc=pt,
        edge=edge,
        peak=rise,
    )


def event(e, static):
    end = datetime.strptime(e["end"], "%Y%m%d%H").replace(tzinfo=UTC)
    k = e["id"]
    p = R / (k + "-radar.npz")
    d, a, v = crop(e, ROOT / "nwm", end)
    radar = np.load(p)
    mm = radar["mm"]
    m = json.loads(str(radar["meta"]))
    assert mm.shape[0] == len(m) == 26 and all(
        m[i]["valid"] == tagtime(end + (i - 23) * H / 4) for i in range(24)
    )
    assert m[24]["valid"] == tagtime(end) and m[25]["valid"] == tagtime(end + 6 * H)
    records = [
        r["properties"] for r in json.loads((R / (k + "-flow.json")).read_text())["features"]
    ]
    assert not any(
        l.get("rel") == "next"
        for l in json.loads((R / (k + "-flow.json")).read_text()).get("links", [])
    )
    rows = []
    for s in stations():
        if s["city"] != e["city"]:
            continue
        g = geom(s)
        z, (i, j, w, h) = subset(d, g)
        soil, cov = average(a[j : j + h, i : i + w], projected_weights(g, z, 20))
        wt = weights(g, radar["transform"], mm.shape[1:])
        ok = np.isfinite(mm).all(axis=0) & (wt > 0)
        support = wt[ok].sum()
        P = P2 = B = B30 = T = None
        if support >= 0.90:
            depth = np.average(mm[:, ok], axis=1, weights=wt[ok]) / 25.4
            P, P2, T, B, B30 = [
                round(float(u), 5)
                for u in (
                    depth[24],
                    depth[25],
                    depth[:24].sum(),
                    depth[:24].max(),
                    np.convolve(depth[:24], [1, 1], mode="valid").max(),
                )
            ]
        rows.append(
            dict(
                shift=k,
                start=e["start"],
                **static[s["site"]],
                sat_pct=soil,
                sat_cov_pct=cov,
                rain_cov_pct=round(100 * support, 5),
                pass2_in=P,
                following_in=P2,
                radar_in=T,
                burst_in=B,
                burst30_in=B30,
                **discharge(s, end - 6 * H, records),
            )
        )
    return rows


if __name__ == "__main__":
    static = {s["site"]: ground(s) for s in stations()}
    table("ground", list(static.values()))
    print("ground", len(static), flush=True)
    if "--static" not in sys.argv:
        rows = []
        for e in json.loads((ROOT / "events.json").read_text()):
            rows.extend(event(e, static))
            print(e["id"], len(rows), flush=True)
        assert len(rows) == 4 * len(stations())
        table("responses", rows)
