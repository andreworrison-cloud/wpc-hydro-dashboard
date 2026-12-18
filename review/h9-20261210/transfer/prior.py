"""A post hoc check. No changes to selection or primary scores."""

import json
import sys
from datetime import datetime

import numpy as np

from drainages import geom, stations
from metrics import average, table, weights
from sources import ROOT, R, graball
from support import prior_grid


def prior(e):
    t = datetime.fromisoformat(e["start"])
    tag = "kc-previous.gz" if e["id"] == "kc-071706" else e["id"] + "-prior.gz"
    p = "MultiSensor_QPE_06H_Pass2_00.00"
    return (
        tag,
        f"https://noaa-mrms-pds.s3.amazonaws.com/CONUS/{p}/{t:%Y%m%d}/MRMS_{p}_{t:%Y%m%d-%H0000}.grib2.gz",
    )


events = json.loads((ROOT / "events.json").read_text())


def main():
    out = {}
    for e in events:
        k = e["id"]
        tag, url = prior(e)
        assert json.loads((R / (tag + ".source")).read_text())["url"] == url
        prev = prior_grid(e, tag)
        rad = np.load(R / (k + "-radar.npz"))
        gt = rad["transform"]
        h, w = prev.shape
        for s in stations():
            if s["city"] != e["city"]:
                continue
            wg = weights(geom(s), gt, (h, w))
            val, cov = average(prev / 25.4, wg)
            ix = wg > 0
            depth = np.average(rad["mm"][:24, ix], axis=1, weights=wg[ix]) / 25.4
            out[k, s["site"]] = dict(
                shift=k,
                site=s["site"],
                prior_in=val,
                prior_cov_pct=cov,
                max60_in=round(float(np.convolve(depth, np.ones(4), mode="valid").max()), 6),
            )
    table("duration", list(out.values()))


if __name__ == "__main__":
    if "--get" in sys.argv:
        graball([prior(e) for e in events])
    else:
        main()
