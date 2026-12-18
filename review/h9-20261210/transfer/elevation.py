import json, sys
from sources import ROOT, R

sys.path.insert(0, str(ROOT.parent / "atlas"))
from terrain import ETAG, URL, Blocks, h5py, np


def extract():
    with Blocks() as b, h5py.File(b, "r") as f:
        a = f["ELEVATION"]
        print(a.shape, str(a.attrs.get("standard_name")), str(a.attrs.get("units")), flush=True)
        assert a.shape == (6500, 11700)
        scalar = lambda k: float(np.asarray(f.attrs[k]).item())
        dx, dy, lon, lat = map(
            scalar, ("DX", "DY", "SOUTH_WEST_CORNER_LON", "SOUTH_WEST_CORNER_LAT")
        )
        print(a.shape, a.chunks, dx, dy, lon, lat, flush=True)
        for name, (w, s, e, n) in json.loads((ROOT / "boxes.json").read_text()).items():
            x0 = int(np.floor((w - lon) / dx)) - 1
            x1 = int(np.ceil((e - lon) / dx)) + 2
            y0 = int(np.floor((s - lat) / dy)) - 1
            y1 = int(np.ceil((n - lat) / dy)) + 2
            t = a[y0:y1, x0:x1][::-1].copy()
            assert list(t.shape) == [y1 - y0, x1 - x0]
            transform = [lon + (x0 - 0.5) * dx, dx, 0, lat + (y1 - 0.5) * dy, 0, -dy]
            np.savez_compressed(
                R / (name + "-elevation.npz"), data=t, transform=transform, url=URL, etag=ETAG
            )
            print(name, t.shape, "blocks used", len(b.mem), np.nanmin(t), np.nanmax(t), flush=True)


if __name__ == "__main__":
    extract()
