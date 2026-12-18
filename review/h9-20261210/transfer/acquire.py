import json
import sys
from datetime import datetime
from urllib.parse import urlencode

from screen import inputs
from sources import CITIES, ROOT, UTC, H, graball, tagtime

events, stations = inputs()
assert events == json.loads((ROOT / "events.json").read_text()) and stations == json.loads(
    (ROOT / "candidates.json").read_text()
)


def urls(kind):
    if kind == "basin":
        for s in stations:
            k = s["site"]
            yield (
                k + ".geojson",
                "https://api.water.usgs.gov/nldi/linked-data/nwissite/" + k + "/basin",
            )
    else:
        for e in events:
            end = datetime.strptime(e["end"], "%Y%m%d%H").replace(tzinfo=UTC)
            if kind == "flow":
                box = next(c[2] for c in CITIES if c[0] == e["city"])
                arg = dict(
                    f="json",
                    bbox=box,
                    parameter_code="00060",
                    datetime=tagtime(end - 9 * H) + "/" + tagtime(end + 6 * H),
                    limit=10000,
                )
                yield (
                    e["id"] + "-flow.json",
                    "https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/items?"
                    + urlencode(arg),
                )
            if kind == "pass":
                for dt in [0, 6]:
                    t = end + dt * H
                    p = "MultiSensor_QPE_06H_Pass2_00.00"
                    yield (
                        e["id"] + f"-{dt}.gz",
                        f"https://noaa-mrms-pds.s3.amazonaws.com/CONUS/{p}/{t:%Y%m%d}/MRMS_{p}_{t:%Y%m%d-%H0000}.grib2.gz",
                    )
            if kind == "quarter":
                for j in range(24):
                    t = end - (23 - j) * H / 4
                    p = "RadarOnly_QPE_15M_00.00"
                    yield (
                        e["id"] + f"-q{j:02d}.gz",
                        f"https://noaa-mrms-pds.s3.amazonaws.com/CONUS/{p}/{t:%Y%m%d}/MRMS_{p}_{t:%Y%m%d-%H%M00}.grib2.gz",
                    )


if __name__ == "__main__":
    kind = sys.argv[1]
    if kind == "quarter":
        import sources

        sources.R = ROOT / "cache"
        sources.R.mkdir(exist_ok=True)
    graball(urls(kind), 5 if kind in ["pass", "quarter"] else 3)
