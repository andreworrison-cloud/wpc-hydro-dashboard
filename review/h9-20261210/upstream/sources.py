"""Select six-hour storm samples without examining basin response."""

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
R = ROOT / "raw"
R.mkdir(exist_ok=True)
CITIES = json.loads((ROOT / "cities.json").read_text())
H = timedelta(hours=1)
UTC = timezone.utc


def sha(x):
    return hashlib.sha256(x).hexdigest()


def save(p, j):
    p.write_text(json.dumps(j, indent=2) + "\n")


def tagtime(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def get(name, url):
    p = R / name
    if p.exists():
        x = p.read_bytes()
        m = json.loads((R / (name + ".source")).read_text())
        assert m["url"] == url and sha(x) == m["sha256"]
        return x
    with urlopen(
        Request(url, headers={"User-Agent": "H9-hydrology-research/1.0"}), timeout=65
    ) as h:
        x = h.read(35 << 20)
        assert (
            len(x) and len(x) < 35 << 20 and len(x) == int(h.headers.get("Content-Length", len(x)))
        )
        save(
            R / (name + ".source"),
            dict(
                url=url,
                bytes=len(x),
                sha256=sha(x),
                accessed=tagtime(datetime.now(UTC)),
                modified=h.headers.get("Last-Modified"),
            ),
        )
        p.write_bytes(x)
        return x


def queries():
    for k, city, bbox, station, state, wfo in CITIES:
        yield (
            k + "-rain.csv",
            "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?"
            + urlencode(
                dict(
                    station=station,
                    network=state + "_ASOS",
                    year1=2025,
                    month1=4,
                    day1=1,
                    year2=2025,
                    month2=10,
                    day2=1,
                    data="p01i",
                    tz="Etc/UTC",
                    format="onlycomma",
                    latlon="yes",
                    report_type=3,
                    missing="M",
                    trace="T",
                )
            ),
        )
        for path, j in [
            ("time-series-metadata", dict(parameter_code="00060")),
            ("monitoring-locations", dict(agency_code="USGS", site_type_code="ST")),
        ]:
            yield (
                k + "-" + path + ".json",
                "https://api.waterdata.usgs.gov/ogcapi/v1/collections/"
                + path
                + "/items?"
                + urlencode(dict(f="json", bbox=bbox, limit=10000, **j)),
            )


def grab(a):
    try:
        print(a[0], len(get(*a)), flush=True)
    except Exception as e:
        print("gap", a[0], repr(e), flush=True)


def graball(a, n=4):
    with ThreadPoolExecutor(n) as pool:
        list(pool.map(grab, a))


if __name__ == "__main__":
    graball(queries())
