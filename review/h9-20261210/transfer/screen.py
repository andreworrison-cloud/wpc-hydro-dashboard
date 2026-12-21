"""Outcome-blind April–September 2025 sampling. Run before accessing river values."""

import csv
import json
from collections import defaultdict
from datetime import datetime

import pyproj

from sources import CITIES, ROOT, UTC, H, R, save, tagtime


def doc(k):
    v = json.loads((R / k).read_text())
    assert not any(a.get("rel") == "next" for a in v.get("links", []))
    return v["features"]


def inputs():
    events = []
    stations = []
    for k, city, bbox, station, state, wfo in CITIES:
        q = defaultdict(list)
        for a in csv.DictReader((R / (k + "-rain.csv")).open()):
            assert a["station"] == station
            v = a["p01i"]
            if v in ("M", "null", ""):
                continue
            t = datetime.strptime(a["valid"], "%Y-%m-%d %H:%M").replace(tzinfo=UTC)
            if not 45 <= t.minute <= 59:
                continue
            q[t.replace(minute=0)].append(0 if v == "T" else round(float(v) * 100))
            lon, lat = float(a["lon"]), float(a["lat"])
        rain = {t: v[0] for t, v in q.items() if len(v) == 1 and 0 <= v[0] < 3000}
        bins = []
        for t in sorted(rain):
            if t.hour % 6 or not all(t + i * H in rain for i in range(6)):
                continue
            cent = sum(rain[t + i * H] for i in range(6))
            if cent >= 25:
                bins.append((-cent, t))
        pool = []
        for neg, t in sorted(bins):
            if all(abs(t - start) >= 72 * H for _, start in pool):
                pool.append((neg, t))
        ranks = [0, 1, len(pool) // 2, 3 * len(pool) // 4]
        assert len(set(ranks)) == 4
        for ix in ranks:
            neg, t = pool[ix]
            events.append(
                dict(
                    city=k,
                    airport=station,
                    id=k + "-" + t.strftime("%m%d%H"),
                    start=tagtime(t),
                    end=(t + 6 * H).strftime("%Y%m%d%H"),
                    airport_in=-neg / 100,
                    rank=ix + 1,
                    pool=len(pool),
                )
            )
        sites = {r["properties"]["id"]: r for r in doc(k + "-monitoring-locations.json")}
        used = set()
        for a in doc(k + "-time-series-metadata.json"):
            z = a["properties"]
            key = z["monitoring_location_id"]
            if not (
                key in sites
                and z["primary"] == "Primary"
                and z["statistic_id"] == "00011"
                and z["computation_period_identifier"] == "Points"
                and z["parameter_code"] == "00060"
                and z["unit_of_measure"] == "ft^3/s"
                and z["begin"]
                and z["begin"] < "2025-04"
                and (z["end"] or "Z") > "2025-10"
                and not z["sublocation_identifier"]
            ):
                continue
            b = sites[key]["properties"]
            if not 5 <= (b["drainage_area"] or 0) <= 200:
                continue
            x, y = sites[key]["geometry"]["coordinates"][:2]
            if key in used:
                raise ValueError(key)
            used.add(key)
            km = pyproj.Geod(ellps="WGS84").inv(lon, lat, x, y)[2] / 1000
            stations.append(
                dict(
                    city=k,
                    site=key,
                    series=z["id"],
                    name=b["monitoring_location_name"],
                    area=b["drainage_area"],
                    lon=x,
                    lat=y,
                    km=round(km, 3),
                )
            )
    return events, sorted(stations, key=lambda s: (s["city"], s["km"], s["site"]))


if __name__ == "__main__":
    events, stations = inputs()
    save(ROOT / "events.json", events)
    save(ROOT / "candidates.json", stations)
    for k, *_ in CITIES:
        print(
            k,
            [(e["start"], e["airport_in"], e["pool"]) for e in events if e["city"] == k],
            sum(s["city"] == k for s in stations),
        )
