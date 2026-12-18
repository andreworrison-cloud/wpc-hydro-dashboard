"""Diagnose the largest opposite-direction impervious contrast, not a new holdout."""

import csv
import json
from datetime import datetime

import numpy as np
import pyproj

from drainages import geom, spatial, stations
from metrics import table, weights
from sources import ROOT, UTC, H, R
from support import prior_grid


def main():
    data = list(csv.DictReader((ROOT / "responses.csv").open()))
    evt = "kc-071706"
    rad = np.load(R / (evt + "-radar.npz"))
    gt = rad["transform"]
    (event,) = [j for j in json.loads((ROOT / "events.json").read_text()) if j["id"] == evt]
    prev = prior_grid(event, "kc-previous.gz")
    h, w = prev.shape
    doc = json.loads((R / (evt + "-flow.json")).read_text())
    gauge = json.loads((R / "kc-raincheck.json").read_text())
    lsr = json.loads((R / "kc-reports.geojson").read_text())
    out = []
    ts = []
    for s in stations():
        if s["site"] not in ["USGS-06893830", "USGS-06914990"]:
            continue
        (record,) = [i for i in data if i["shift"] == evt and i["site"] == s["site"]]
        g = geom(s)
        wg = weights(g, gt, (h, w))
        mask = wg > 0
        assert np.isfinite(prev[mask]).all() and np.isfinite(rad["mm"][:, mask]).all()
        mr = np.average(rad["mm"][:, mask], axis=1, weights=wg[mask]) / 25.4
        before = np.average(prev[mask], weights=wg[mask]) / 25.4
        row = dict(
            site=s["site"],
            prev6_in=round(float(before), 4),
            pass2_in=record["pass2_in"],
            after6_in=record["following_in"],
        )
        valid = json.loads(str(rad["meta"]))
        flow = [
            r["properties"]
            for r in doc["features"]
            if r["properties"]["time_series_id"] == s["series"]
        ]
        assert all(i["approval_status"] == "Approved" and not i["qualifier"] for i in flow)
        for i in flow:
            ts.append(
                dict(site=s["site"], utc=i["time"], discharge_cfs=i["value"], quarter_in=None)
            )
        for j, v in enumerate(mr[:24]):
            ts.append(
                dict(
                    site=s["site"],
                    utc=valid[j]["valid"],
                    discharge_cfs=None,
                    quarter_in=round(v, 6),
                )
            )
        for count in [1, 2, 4, 12]:
            vals = np.convolve(mr[:24], np.ones(count), mode="valid")
            row[f"max{count * 15}_in"] = round(float(vals.max()), 5)
            row[f"end{count * 15}_utc"] = valid[int(vals.argmax()) + count - 1]["valid"]
        start = datetime(2025, 7, 17, 6, tzinfo=UTC)

        def dist(f):
            return (
                pyproj.Geod(ellps="WGS84").inv(
                    s["lon"], s["lat"], *f["geometry"]["coordinates"][:2]
                )[2]
                / 1000
            )

        ff = [
            f
            for f in lsr["features"]
            if f["properties"]["typetext"] == "FLASH FLOOD"
            and start <= datetime.fromisoformat(f["properties"]["valid"]) < start + 6 * H
        ]
        row["within_ff_rows"] = sum(spatial(g).Contains(spatial(f["geometry"])) for f in ff)
        row["nearest_ff_from_outlet_km"] = round(min(map(dist, ff)), 2)
        row["rain_sites_inside"] = len(
            {
                f["properties"]["monitoring_location_id"]
                for f in gauge["features"]
                if spatial(g).Contains(spatial(f["geometry"]))
            }
        )
        row.update(
            peak=record["peak"],
            max_time=record["peak_utc"],
            sat_pct=record["sat_pct"],
            imp_pct=record["imperv_pct"],
            slope_pct=record["slope_pct"],
        )
        out.append(row)
    table("kansas-city", out)
    table("kc-series", ts)


if __name__ == "__main__":
    main()
