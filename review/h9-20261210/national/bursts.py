"""Rolling within-window intensity at 15-minute steps on time-invariant support."""

from evaluate import CASES, UTC, D, H, datetime, json, np, rain, ring, weights, write

results = []
for c in CASES:
    t = datetime.strptime(c["end"], "%Y%m%d%H").replace(tzinfo=UTC)
    d = np.load(D / (c["id"] + "-quarter.npz"))
    a = d["data"]
    assert a.shape == (24, 56, 56)
    rec = json.loads(str(d["records"]))
    assert len(rec) == 24
    for j, m in enumerate(rec):
        if m["status"] == "ok":
            assert datetime.fromisoformat(m["valid"]) == t - (23 - j) * H / 4
        else:
            assert np.isnan(a[j]).all()
    z, gt = rain(c, t)
    assert np.allclose(gt, d["transform"])
    for radius in [5, 15]:
        w = weights(ring(c, radius), gt, z.shape)
        ok = np.isfinite(a).all(axis=0) & np.isfinite(z)
        support = w[ok].sum()
        row = dict(
            id=c["id"],
            km=radius,
            quarters=sum(m["status"] == "ok" for m in rec),
            common_pct=round(100 * support, 4),
        )
        for count in [1, 2, 4, 12, 24]:
            name = str(count * 15) + "m"
            value = end = None
            if support >= 0.90:
                series = np.average(a[:, ok], axis=1, weights=w[ok])
                moving = np.convolve(series, np.ones(count), mode="valid")
                value = round(float(moving.max() * 4 / count), 4)
                end = (t - (len(moving) - 1 - int(moving.argmax())) * H / 4).isoformat()
            row["peak_" + name + "_mm_h"] = value
            row["end_" + name] = end
        row["radar_6h_in"] = round(float(series.sum() / 25.4), 4) if support >= 0.90 else None
        results.append(row)
write("bursts.csv", results)
