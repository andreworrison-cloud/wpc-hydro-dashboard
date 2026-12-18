"""Join the seven existing prospective examples to the same pinned SPoRT grids."""

from evaluate import ROOT, UTC, Path, datetime, gdal, hashlib, json, math, np, sys, write

atlas = ROOT.parent / "atlas"
snapshot = json.loads((atlas / "snapshot.json").read_text())
fields = {}
for meta in snapshot["sources"][:3]:
    p = Path(sys.argv[1]) / (meta["name"] + ".tif")
    assert hashlib.sha256(p.read_bytes()).hexdigest() == meta["hash"]
    d = gdal.Open(str(p))
    assert d.GetSpatialRef().GetAuthorityCode(None) == "4326"
    assert np.allclose(d.GetGeoTransform(), [-124.94, 0.03, 0, 52.93, 0, -0.03])
    fields[meta["name"]] = d.ReadAsArray()


def pinned(name):
    p = Path(sys.argv[2]) / name
    assert (
        hashlib.sha256(p.read_bytes()).hexdigest()
        == json.loads((atlas / "opportunities-sources.json").read_text())[name]["sha256"]
    )
    return gdal.Open(str(p))


nd = pinned("paired-qpf.bin")
rows = []
points = []
for e in json.loads((atlas / "web/search.json").read_text())["examples"]:
    chosen = []
    assert len(e["points"]) == len(e["coords"]) == 9
    assert datetime.fromisoformat(e["start"].replace("Z", "+00:00")) > datetime.fromisoformat(
        snapshot["valid"].replace("Z", "+00:00")
    )
    stamp = int(datetime.fromisoformat(e["end"].replace("Z", "+00:00")).timestamp())
    lead = (stamp - int(datetime(2026, 12, 18, tzinfo=UTC).timestamp())) // 3600
    wp = pinned(f"p06m_2026121800f{lead:03d}.grb")

    def block(d, offset):
        (band,) = [
            d.GetRasterBand(b)
            for b in range(1, d.RasterCount + 1)
            if int(d.GetRasterBand(b).GetMetadata()["GRIB_VALID_TIME"]) == stamp
        ]
        return (
            band.ReadAsArray(e["grid_col"] - 5, e["grid_row"] - 5 + offset, 11, 11)[
                ::5, ::5
            ].ravel()
            / 25.4
        )

    for (lon, lat), (aw, an, rain), wpc, ndfd in zip(
        e["coords"], e["points"], block(wp, 220), block(nd, 0)
    ):
        assert round(float(wpc), 4) == aw and round(float(ndfd), 4) == an
        if not (rain and min(wpc, ndfd) >= 0.4):
            continue
        j, i = math.floor((52.93 - lat) / 0.03), math.floor((lon + 124.94) / 0.03)
        assert 0 <= j < 929 and 0 <= i < 1929
        a, b, k = [float(fields[f][j, i]) for f in ["current", "prior", "deepchange"]]
        ok = 0 <= a <= 100 and 0 <= b <= 100 and -100 <= k <= 100
        points.append(
            dict(
                county=e["county"],
                state=e["state"],
                start=e["start"],
                lon=lon,
                lat=lat,
                wpc=wpc,
                ndfd=ndfd,
                valid=snapshot["valid"],
                current=a if ok else None,
                prior=b if ok else None,
                deepchange=k if ok else None,
            )
        )
        if ok:
            chosen.append([wpc, ndfd, a, a - b, k])
    total = sum(
        x["start"] == e["start"] and x["county"] == e["county"] and x["state"] == e["state"]
        for x in points
    )
    assert total == e["hits"]
    ans = np.median(chosen, axis=0).round(3).tolist() if len(chosen) >= 0.90 * total else [None] * 5
    rows.append(
        dict(
            start=e["start"],
            end=e["end"],
            county=e["county"],
            state=e["state"],
            qpf_hits=total,
            common=len(chosen),
            soil_valid=snapshot["valid"],
            wpc_in=ans[0],
            ndfd_in=ans[1],
            shallow_rsm_pct=ans[2],
            day_pp=ans[3],
            deep_week_pp=ans[4],
        )
    )
write("rain-opportunities.csv", rows)
write("forecast-points.csv", points)
