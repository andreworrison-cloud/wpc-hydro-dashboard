"""Fetch the preselected UTC endpoints only; no search over rainfall maxima."""

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
D = ROOT / "raw"
CASES = json.loads((ROOT / "cases.json").read_text())


def get(pair):
    tag, url = pair
    D.mkdir(exist_ok=True)
    p = D / tag
    if p.is_file():
        m = json.loads((D / (tag + ".json")).read_text())
        assert m["url"] == url and hashlib.sha256(p.read_bytes()).hexdigest() == m["sha256"]
        return
    try:
        with urlopen(
            Request(url, headers={"User-Agent": "H9-water-research/1.0"}), timeout=75
        ) as f:
            raw = f.read(32 << 20)
            if not 0 < len(raw) < 32 << 20 or len(raw) != int(
                f.headers.get("Content-Length", len(raw))
            ):
                raise ValueError("Length error")
            m = dict(
                url=url,
                read_utc=datetime.now(timezone.utc).isoformat(),
                bytes=len(raw),
                modified=f.headers.get("Last-Modified"),
                sha256=hashlib.sha256(raw).hexdigest(),
            )
        if tag.endswith("tif") and raw[:2] not in (b"II", b"MM"):
            raise ValueError(raw[:220])
        if tag.endswith(".gz") and raw[:2] != b"\x1f\x8b":
            raise ValueError(raw[:220])
        if tag.endswith(".geojson"):
            assert json.loads(raw)["type"] == "FeatureCollection"
        (D / (tag + ".json")).write_text(json.dumps(m, indent=2) + "\n")
        p.write_bytes(raw)
        print(tag, len(raw), flush=True)
    except Exception as e:
        print("GAP", tag, e, flush=True)


def rain():
    for c in CASES:
        n = c["id"]
        t = datetime.strptime(c["end"], "%Y%m%d%H")
        p = "MultiSensor_QPE_06H_Pass2_00.00"
        yield (
            n + ".grib2.gz",
            f"https://noaa-mrms-pds.s3.amazonaws.com/CONUS/{p}/{t:%Y%m%d}/MRMS_{p}_{t:%Y%m%d-%H0000}.grib2.gz",
        )
        params = dict(
            sts=(t - timedelta(hours=12)).strftime("%Y%m%d%H%M"),
            ets=(t + timedelta(hours=24)).strftime("%Y%m%d%H%M"),
            wfos=c["wfo"],
        )
        yield (
            n + ".geojson",
            "https://mesonet.agron.iastate.edu/geojson/lsr.php?" + urlencode(params),
        )


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(get, rain()))
