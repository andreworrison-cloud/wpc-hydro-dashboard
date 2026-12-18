"""Pin original National Water Model analyses two hours before each six-hour window."""

import base64
import sys
from pathlib import Path

from sources import R as D
from sources import (
    ThreadPoolExecutor,
    datetime,
    hashlib,
    json,
    timedelta,
    timezone,
    urlopen,
)

CASES = json.loads((D.parent / "events.json").read_text())

CACHE = Path(sys.argv[1])
CACHE.mkdir(exist_ok=True, parents=True)


def fetch(c):
    n = c["id"]
    t = datetime.strptime(c["end"], "%Y%m%d%H").replace(tzinfo=timezone.utc) - timedelta(hours=8)
    obj = f"nwm.{t:%Y%m%d}%2Fanalysis_assim%2Fnwm.t{t:%H}z.analysis_assim.land.tm00.conus.nc"
    p = D / (n + "-soil.json")
    q = f"https://storage.googleapis.com/storage/v1/b/national-water-model/o/{obj}"
    if p.exists():
        meta = json.loads(p.read_text())
    else:
        meta = json.load(urlopen(q, timeout=30))
    assert datetime.fromisoformat(meta["timeCreated"].replace("Z", "+00:00")) <= t + timedelta(
        hours=2
    )
    url = f"https://storage.googleapis.com/download/storage/v1/b/national-water-model/o/{obj}?generation={meta['generation']}&alt=media"
    path = CACHE / (n + ".nc")
    if not path.exists():
        data = urlopen(url, timeout=135).read(180 << 20)
    else:
        data = path.read_bytes()
    assert (
        len(data) == int(meta["size"])
        and base64.b64encode(hashlib.md5(data).digest()).decode() == meta["md5Hash"]
    )
    meta.update(valid=t.isoformat(), url=url, sha256=hashlib.sha256(data).hexdigest())
    p.write_text(
        json.dumps(
            {
                k: meta[k]
                for k in ["valid", "url", "generation", "timeCreated", "md5Hash", "size", "sha256"]
            },
            indent=2,
        )
        + "\n"
    )
    if not path.exists():
        path.write_bytes(data)
    print(n, len(data), flush=True)


def run(c):
    try:
        fetch(c)
    except Exception as e:
        print("GAP", c["id"], repr(e), flush=True)


with ThreadPoolExecutor(2) as e:
    list(e.map(run, CASES))
