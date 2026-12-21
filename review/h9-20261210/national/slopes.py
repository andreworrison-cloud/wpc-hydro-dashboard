"""Same byte-range reader, elevations grid and checksum contract as atlas/terrain.py."""

import sys

from pull import CASES, ROOT, D

sys.path.insert(0, str(ROOT.parent / "atlas"))

import h5py
import numpy as np
from terrain import ETAG, URL, Blocks


def extract():
    with Blocks() as b, h5py.File(b, "r") as f:
        a = f["SLOPE"]
        assert a.attrs["standard_name"].decode() == "MERIT '1K' slope"
        scalar = lambda k: float(np.asarray(f.attrs[k]).item())
        dx, dy, lon, lat = map(
            scalar, ("DX", "DY", "SOUTH_WEST_CORNER_LON", "SOUTH_WEST_CORNER_LAT")
        )
        print(a.shape, a.chunks, dx, dy, lon, lat, flush=True)
        bounds = {
            c["id"]: (c["lon"] - 0.3, c["lat"] - 0.26, c["lon"] + 0.3, c["lat"] + 0.26)
            for c in CASES
        }
        bounds["oregon"] = (-123.8, 45.29, -123.24, 45.74)
        print(a.attrs.get("units"), flush=True)
        D.mkdir(exist_ok=True)
        for name, (w, s, e, n) in bounds.items():
            x0 = int(np.floor((w - lon) / dx)) - 1
            x1 = int(np.ceil((e - lon) / dx)) + 2
            y0 = int(np.floor((s - lat) / dy)) - 1
            y1 = int(np.ceil((n - lat) / dy)) + 2
            t = a[y0:y1, x0:x1][::-1].copy()
            assert list(t.shape) == [y1 - y0, x1 - x0]
            transform = [lon + (x0 - 0.5) * dx, dx, 0, lat + (y1 - 0.5) * dy, 0, -dy]
            np.savez_compressed(
                D / (name + "-slope.npz"),
                data=t,
                transform=transform,
                url=URL,
                etag=ETAG,
                units=str(a.attrs.get("units")),
            )
            print(name, t.shape, "blocks used", len(b.mem), np.nanmin(t), np.nanmax(t), flush=True)


if __name__ == "__main__":
    extract()
