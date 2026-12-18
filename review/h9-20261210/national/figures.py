"""Publication figures from local numerics. All times UTC; no basemap downloads."""

import matplotlib as mpl
from evaluate import (
    CASES,
    ROOT,
    UTC,
    D,
    H,
    average,
    csv,
    datetime,
    json,
    np,
    pyproj,
    rain,
    ring,
    weights,
)

mpl.use("Agg")
from matplotlib import colors, patches
from matplotlib import patheffects as pe
from matplotlib import pyplot as plt

mpl.rcParams.update(
    {
        "font.family": "Open Sans",
        "axes.linewidth": 0.5,
        "axes.edgecolor": "#bacace",
        "text.color": "#183544",
        "xtick.color": "#425966",
        "ytick.color": "#425966",
    }
)
ink = "#153443"
teal = "#006c70"
gray = "#445f6c"
gold = "#b44c18"


def read(file):
    with (ROOT / (file + ".csv")).open() as f:
        return list(csv.DictReader(f))


def title(fig, t, sub):
    fig.text(
        0.043,
        0.952,
        "WPC   /   H9     •     NATIONAL CASE REVIEW                                         HISTORICAL   /   RESEARCH ONLY",
        size=11.5,
        color=teal,
        weight="bold",
    )
    fig.text(0.043, 0.895, t, size=27, weight="bold")
    fig.text(0.043, 0.855, sub, size=13, color=gray)


def val(x):
    return f"{float(x):.1f}%" if x else "—"


def maps():
    fig = plt.figure(figsize=(15.4, 10.6))
    title(
        fig,
        "How much rain does a wider view hide?",
        "Six-hour MRMS MultiSensor Pass 2 totals. Circles are 5 and 15 km from a fixed point, not upstream drainage areas.",
    )
    cmap = colors.ListedColormap(
        [
            "#f2f5f4",
            "#cde8f1",
            "#7cc6df",
            "#3386c5",
            "#13529b",
            "#473c91",
            "#8d3484",
            "#cc3d68",
            "#f28750",
            "#ffd689",
        ]
    )
    bounds = [0, 0.25, 0.5, 1, 2, 3, 4, 6, 8, 10, 12]
    norm = colors.BoundaryNorm(bounds, cmap.N, clip=True)
    bg = read("neighborhoods")
    rates = read("bursts")
    reports = read("reports")
    for j, c in enumerate(CASES):
        n = c["id"]
        t = datetime.strptime(c["end"], "%Y%m%d%H").replace(tzinfo=UTC)
        area = [a for a in bg if a["id"] == n]
        q = [a for a in rates if a["id"] == n]
        l = 0.045 + 0.313 * (j % 3)
        top = 0.797 - 0.338 * (j // 3)
        fig.text(l, top, c["name"], size=16.2, weight="bold")
        fig.text(
            l,
            top - 0.026,
            f"{t - 6 * H:%d %b %Y}   /   {t - 6 * H:%H}–{t:%H} UTC",
            size=11,
            color=gray,
        )
        ax = fig.add_axes([l, top - 0.249, 0.143, 0.207])
        a, tr = rain(c, t)
        x = tr[0] + np.arange(57) * tr[1]
        y = tr[3] + np.arange(57) * tr[5]
        trf = pyproj.Transformer.from_crs(
            "EPSG:4326",
            f"+proj=aeqd +lat_0={c['lat']} +lon_0={c['lon']} +datum=WGS84 +units=km",
            always_xy=True,
        )
        xx, yy = trf.transform(*np.meshgrid(x, y))
        im = ax.pcolormesh(xx, yy, a, cmap=cmap, norm=norm, shading="flat")
        for radius in [15, 5]:
            ax.add_patch(
                patches.Circle(
                    (0, 0),
                    radius,
                    fc="none",
                    ec="white",
                    lw=1.3,
                    path_effects=[pe.withStroke(linewidth=2.4, foreground="#0a2132")],
                )
            )
        for row in reports:
            if row["id"] != n or row["period"] != "in":
                continue
            ax.plot(
                *trf.transform(float(row["lon"]), float(row["lat"])),
                "o",
                ms=5.2,
                mec=ink,
                mew=0.95,
                mfc="#fcf1a1",
            )
        ax.set(xlim=(-18, 18), ylim=(-18, 18), aspect="equal", xticks=[], yticks=[])
        for k, s in enumerate(["5 km", "15 km"]):
            a1 = area[k]
            q1 = q[k]
            x1 = l + 0.159 + 0.069 * k
            fig.text(x1, top - 0.066, s, color=teal, weight="bold", size=11.5)
            fig.text(x1, top - 0.106, f"{float(a1['rain_in']):.2f}″", size=16, weight="bold")
            fig.text(x1, top - 0.171, f"{float(q1['peak_15m_mm_h']):.1f}", size=14, weight="bold")
            fig.text(x1, top - 0.237, f"{float(q1['peak_30m_mm_h']):.1f}", size=14, weight="bold")
        for y0, tag in ((0.135, "Peak 15 min • mm/h"), (0.202, "Peak 30 min • mm/h")):
            fig.text(l + 0.159, top - y0, tag, size=9.8, color=gray)
        fig.text(
            l,
            top - 0.278,
            "5 km   /   Soil "
            + val(area[0]["top_sat_pct"])
            + "   •   Impervious "
            + val(area[0]["imperv_land_pct"]),
            size=10.5,
            color=gray,
        )
    cb = fig.colorbar(
        im,
        cax=fig.add_axes([0.045, 0.118, 0.576, 0.018]),
        orientation="horizontal",
        ticks=bounds,
        extend="max",
    )
    cb.set_ticklabels(["0", ".25", ".5", "1", "2", "3", "4", "6", "8", "10", "12"])
    fig.text(0.045, 0.15, "Six-hour rainfall  /  inches", weight="bold", size=11.5)
    fig.add_artist(
        plt.Line2D(
            [0.66],
            [0.155],
            marker="o",
            markersize=7,
            markeredgecolor=ink,
            markerfacecolor="#fcf1a1",
            transform=fig.transFigure,
        )
    )
    fig.text(0.672, 0.15, "Flash-flood report during window", size=11.5, weight="bold")
    fig.text(0.656, 0.12, "Archive locations may overlap. North is up.", size=10.4, color=gray)
    fig.text(
        0.045,
        0.052,
        "Rates: MRMS radar only, averaged over each circle before finding the peak. Soil: NWM top two layers, two hours before start.",
        size=10.7,
        color=gray,
    )
    fig.text(
        0.045,
        0.028,
        "Impervious: prior-year Annual NLCD, mapped land only. Dash: insufficient coverage. Cases chosen for known flooding; no skill estimate.",
        size=10.7,
        color=gray,
    )
    fig.savefig(ROOT / "six-events.png", dpi=180)
    plt.close(fig)


def rises():
    import matplotlib.dates as md

    fig = plt.figure(figsize=(15.4, 10.6))
    title(
        fig,
        "What the river gauges recorded",
        "Local rain and downstream stage use different footprints. Change is measured from each site’s three-hour median before the window.",
    )
    for j, row in enumerate(read("stage")):
        n = row["case"]
        c = next(x for x in CASES if x["id"] == n)
        t = datetime.strptime(c["end"], "%Y%m%d%H").replace(tzinfo=UTC)
        doc = json.loads((D / (n + "-stage.geojson")).read_text())
        obs = [x["properties"] for x in doc["features"]]
        y = sorted(
            (datetime.fromisoformat(r["time"]), float(r["value"]) - float(row["baseline_ft"]))
            for r in obs
            if r["approval_status"] == "Approved" and not r["qualifier"] and r["value"] is not None
        )
        ax = fig.add_axes([0.274, 0.624 - 0.246 * j, 0.618, 0.185])
        ax.set_ylim(-1.6, 31)
        ax.set_xlim(t - 9 * H, t + 6 * H)
        ax.axvspan(t - 6 * H, t, color="#e3f0ec")
        ax.axhline(0, color="#93a6ab", lw=0.8)
        ax.set_yticks([0, 10, 20, 30])
        ax.set_ylabel("Rise  /  ft", size=11, color=teal)
        ax.grid(axis="y", lw=0.6, color="#b6c7cf", alpha=0.6)
        ax.set_xticks([t + k * H for k in range(-9, 7, 3)])
        ax.xaxis.set_major_formatter(md.DateFormatter("%d %b\n%HZ", tz=UTC))
        ax.tick_params(axis="both", labelsize=10, length=0, pad=5)
        for k, (stamp, value) in enumerate(y):
            ax.plot(stamp, value, "o", ms=3.4, color=teal)
            if k > 0 and stamp - y[k - 1][0] <= H / 4:
                ax.plot([y[k - 1][0], stamp], [y[k - 1][1], value], color=teal, lw=2)
        if row["status"] == "partial":
            ax.axvspan(y[-1][0], t + 6 * H, color="#c3c2c0", alpha=0.25)
            ax.text(
                0.82,
                0.46,
                "Stage unavailable",
                transform=ax.transAxes,
                ha="center",
                weight="bold",
                color=gray,
            )
        q = np.load(D / (n + "-quarter.npz"))
        w = weights(ring(c, 5), q["transform"], q["data"].shape[1:])
        z = np.array([average(a * 4, w)[0] for a in q["data"]])
        ax2 = ax.twinx()
        ax2.bar(
            [t - (24 - i) * H / 4 for i in range(24)],
            z,
            width=0.24 / 24,
            align="edge",
            color="#cf682a",
            alpha=0.76,
            lw=0,
        )
        ax2.set(ylim=(0, 100), yticks=[0, 25, 50, 75, 100])
        ax2.tick_params(length=0, pad=6, colors=gold)
        ax2.set_ylabel("Rain  /  mm/h", color=gold, size=11)
        ax.set_zorder(2)
        ax2.set_zorder(1)
        ax.patch.set_visible(False)
        ax.patches[0].set_alpha(0.32)
        p = 0.778 - j * 0.246
        fig.text(0.043, p, c["name"], size=16, weight="bold")
        fig.text(
            0.043, p - 0.026, "USGS " + row["site"] + "   /   " + str(t.year), size=11, color=gray
        )
        fig.text(
            0.043,
            p - 0.081,
            f"+{float(row['rise_ft']) + 1e-9:.2f} ft",
            size=22,
            color=teal,
            weight="bold",
        )
        fig.text(
            0.043,
            p - 0.111,
            {
                "jackson": "Still rising at cutoff",
                "hunt": "Last unflagged sample",
                "ruidoso": "Highest sampled rise",
            }[n],
            size=12,
            color=ink,
            weight="bold",
        )
        fig.text(
            0.043,
            p - 0.137,
            {
                "jackson": "North Fork Kentucky River",
                "hunt": "Guadalupe River",
                "ruidoso": "Rio Ruidoso at Hollywood",
            }[n],
            size=10.7,
            color=gray,
        )
    fig.text(
        0.043,
        0.06,
        "Teal dots: approved USGS stage, qualifiers excluded. Orange bars: 15-minute MRMS radar-only rates within 5 km of the study point.",
        size=11,
        color=gray,
    )
    fig.text(
        0.043,
        0.034,
        "UTC. Stage samples more than 15 minutes apart are not connected. Sample maxima may miss the crest. Timing differences do not establish lead time.",
        size=10.5,
        color=gray,
    )
    fig.savefig(ROOT / "river-rise.png", dpi=165)
    plt.close(fig)


if __name__ == "__main__":
    maps()
    rises()
