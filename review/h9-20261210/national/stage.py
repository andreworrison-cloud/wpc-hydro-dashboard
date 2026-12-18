"""Independent river stage, never a substitute for an impact label at the center point."""

import csv
import math
import statistics

from pull import CASES, ROOT, D, datetime, get, json, timedelta, timezone, urlencode

stations = {"hunt": "08165500", "ruidoso": "08387000", "jackson": "03280000"}


def stamp(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def work(c):
    n = c["id"]
    k = stations[n]
    t = datetime.strptime(c["end"], "%Y%m%d%H").replace(tzinfo=timezone.utc)
    spec = dict(
        f="json",
        monitoring_location_id="USGS-" + k,
        parameter_code="00065",
        datetime=stamp(t - timedelta(hours=9)) + "/" + stamp(t + timedelta(hours=6)),
        limit=5000,
    )
    url = "https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/items?" + urlencode(spec)
    get((n + "-stage.geojson", url))
    j = json.loads((D / (n + "-stage.geojson")).read_text())
    assert not any(x.get("rel") == "next" for x in j.get("links", []))
    return j


def check(c):
    n = c["id"]
    j = work(c)
    k = stations[n]
    H = timedelta(hours=1)
    t = datetime.strptime(c["end"], "%Y%m%d%H").replace(tzinfo=timezone.utc)
    obs = {}
    series = set()
    skipped = []
    for ft in j["features"]:
        a = ft["properties"]
        assert (
            a["monitoring_location_id"],
            a["parameter_code"],
            a["unit_of_measure"],
            a["statistic_id"],
        ) == ("USGS-" + k, "00065", "ft", "00011")
        series.add(a["time_series_id"])
        ts = datetime.fromisoformat(a["time"].replace("Z", "+00:00"))
        assert ts.tzinfo is not None and t - 9 * H <= ts <= t + 6 * H and ts not in obs
        if a["qualifier"] or a["value"] is None or a["approval_status"] != "Approved":
            skipped.append(str(a["qualifier"] or a["approval_status"]))
            continue
        assert math.isfinite(float(a["value"]))
        obs[ts] = float(a["value"])
    assert len(series) == 1
    before = sorted(u for u in obs if u < t - 6 * H)
    after = sorted(u for u in obs if u >= t - 6 * H)
    base = statistics.median(obs[u] for u in before)
    high = max(after, key=obs.get)
    times = before + after
    gap = max((b - a).total_seconds() for a, b in zip(times, times[1:])) / 60
    assert (
        before[0] <= t - 9 * H + H / 4
        and before[-1] >= t - 6 * H - H / 4
        and after[0] <= t - 6 * H + H / 4
    )
    status = (
        "partial"
        if after[-1] < t + 6 * H - H / 4 or gap > 30
        else ("end of window" if high == after[-1] else "interior")
    )
    return dict(
        case=n,
        site=k,
        series=next(iter(series)),
        approved_unflagged=len(obs),
        excluded=";".join(skipped),
        baseline_ft=round(base, 3),
        highest_sample_ft=obs[high],
        sample_utc=stamp(high),
        rise_ft=round(obs[high] - base, 3),
        max_internal_gap_min=gap,
        last_utc=stamp(after[-1]),
        status=status,
    )


if __name__ == "__main__":
    out = [check(c) for c in CASES if c["id"] in stations]
    with (ROOT / "stage.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
