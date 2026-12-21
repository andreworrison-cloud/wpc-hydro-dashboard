"""Render figures from verified grid crops and approved responses, no network needed."""

import csv

import matplotlib as mpl

mpl.use("Agg")
import numpy as np
import pyproj
from matplotlib import colors
from matplotlib import patheffects as pe
from matplotlib import pyplot as plt

from drainages import geom, stations
from sources import ROOT, UTC, H, R, datetime

ink = "#173444"
gray = "#426173"
blue = "#2462a4"
teal = "#007b71"
orange = "#be5417"
mpl.rcParams.update(
    {
        "font.family": "Open Sans",
        "font.size": 11,
        "text.color": ink,
        "axes.edgecolor": "#bacbd5",
        "axes.labelcolor": gray,
        "ytick.color": gray,
        "xtick.color": gray,
        "axes.spines.top": False,
        "axes.spines.right": False,
    }
)


def rows(n):
    with (ROOT / (n + ".csv")).open() as f:
        return list(csv.DictReader(f))


def title(f, tag, headline, subtitle):
    f.text(
        0.05,
        0.943,
        "H9     /     HYDROLOGIC SUSCEPTIBILITY                                      " + tag,
        fontsize=12,
        color=teal,
        weight="bold",
    )
    f.text(0.05, 0.875, headline, fontsize=25, weight="bold")
    f.text(0.05, 0.828, subtitle, fontsize=13, color=gray)


def kansas():
    f = plt.figure(figsize=(15.5, 10.4))
    title(
        f,
        "KANSAS CITY     •     17 JUL 2025",
        "The upstream rain that a six-hour comparison missed",
        "The 06–12 UTC totals were similar. Little Bull Creek had more rain before 06 UTC and a stronger burst during the window.",
    )
    vals = rows("kansas-city")
    ts = rows("kc-series")
    rd = np.load(R / "kc-071706-radar.npz")
    pr = np.load(R / "kc-071706-previous.npz")
    x, dx, _, y, _, dy = rd["transform"]
    _, h, w = rd["mm"].shape
    xg, yg = np.meshgrid(x + np.arange(w + 1) * dx, y + np.arange(h + 1) * dy)
    cm = colors.ListedColormap(
        [
            "#f1f4f2",
            "#bedfe1",
            "#73c6c8",
            "#1a998e",
            "#11677b",
            "#393d86",
            "#884a91",
            "#cc426b",
            "#f49451",
            "#ffdc89",
        ]
    )
    limits = [0, 0.25, 0.5, 1, 1.5, 2, 2.5, 3, 4, 5, 6]
    norm = colors.BoundaryNorm(limits, cm.N, clip=True)
    for j, v in enumerate(vals):
        s = next(q for q in stations() if q["site"] == v["site"])
        g = geom(s)
        assert g["type"] == "Polygon"
        tf = pyproj.Transformer.from_crs(
            "EPSG:4326",
            f"+proj=aeqd +lat_0={s['lat']} +lon_0={s['lon']} +datum=WGS84 +units=km",
            always_xy=True,
        )
        X, Y = tf.transform(xg, yg)
        u, vv = tf.transform(*np.array(g["coordinates"][0]).T)
        mx = (u.min() + u.max()) / 2
        my = (vv.min() + vv.max()) / 2
        top = 0.762 - j * 0.313
        name = ["Adair Creek, MO", "Little Bull Creek, KS"][j]
        f.text(0.05, top, name + "   /   " + s["site"], weight="bold", fontsize=14)
        for i, (a, interval, key) in enumerate(
            [(pr["mm"], "00–06", "prev6_in"), (rd["mm"][24], "06–12", "pass2_in")]
        ):
            ax = f.add_axes([0.05 + i * 0.195, top - 0.265, 0.172, 0.225])
            mesh = ax.pcolormesh(X, Y, a / 25.4, norm=norm, cmap=cm, shading="flat")
            ax.plot(
                u,
                vv,
                c=ink,
                lw=1.6,
                path_effects=[pe.withStroke(linewidth=3.5, foreground="white"), pe.Normal()],
            )
            ax.scatter([0], [0], s=64, c=ink, edgecolors="white", linewidths=1.5, zorder=4)
            ax.set(
                xlim=(mx - 6.4, mx + 6.4),
                ylim=(my - 6.4, my + 6.4),
                aspect="equal",
                xticks=[],
                yticks=[],
            )
            ax.set_title(f"{interval} UTC   /   {float(v[key]):.2f} in", fontsize=11, pad=5)
            ax.plot([mx - 5.8, mx - 3.8], [my - 5.7] * 2, c=ink, lw=2)
            ax.text(
                mx - 4.8,
                my - 5.38,
                "2 km",
                size=8,
                ha="center",
                path_effects=[pe.withStroke(linewidth=2, foreground="white")],
            )
        rec = next(
            a for a in rows("responses") if a["site"] == s["site"] and a["shift"] == "kc-071706"
        )
        ax = f.add_axes([0.492, top - 0.238, 0.451, 0.202])
        ax.axvspan(6, 12, color="#edf3f7")

        def hr(t):
            return (
                datetime.fromisoformat(t.replace("Z", "+00:00")) - datetime(2025, 7, 17, tzinfo=UTC)
            ) / H

        xx, yy = zip(
            *sorted(
                (
                    hr(a["utc"]),
                    (float(a["discharge_cfs"]) - float(rec["baseline_cfs"]))
                    / float(rec["area_mi2"]),
                )
                for a in ts
                if a["site"] == s["site"] and a["discharge_cfs"]
            )
        )
        ax.plot(xx, yy, c=blue, lw=2.7)
        ax.set(
            xlim=(3, 18),
            xticks=np.arange(3, 19, 3),
            ylim=(-30, 690),
            yticks=[0, 200, 400, 600],
            ylabel="Rise (ft³/s per mi²)",
        )
        ax.yaxis.grid(True, alpha=0.23)
        peak = float(v["peak"])
        time = hr(v["max_time"])
        ax.scatter(time, peak, c=orange, s=66, zorder=4)
        ax.text(
            time + 0.36,
            peak + 15,
            f"{peak:.0f} at {v['max_time'][11:16]} UTC",
            weight="bold",
            color=orange,
        )
        ax.set_title(
            f"Peak radar rainfall    /    15 min: {float(v['max15_in']):.2f} in      1 h: {float(v['max60_in']):.2f} in",
            loc="left",
            fontsize=12,
            weight="bold",
        )
    f.colorbar(
        mesh,
        cax=f.add_axes([0.05, 0.115, 0.363, 0.018]),
        orientation="horizontal",
        ticks=limits,
        extend="max",
    )
    f.text(0.05, 0.149, "Six-hour MRMS MultiSensor Pass 2 (inches)", weight="bold")
    f.text(0.49, 0.149, "Approved USGS discharge relative to the 03–06 UTC median", weight="bold")
    f.text(0.49, 0.109, "Hours UTC   /   Shading marks the 06–12 UTC comparison.")
    f.text(
        0.05,
        0.049,
        "Basin outlines and gages • North up • Map titles show basin means. Burst depths use radar-only estimates. Stream rise is not an impact rating.",
        color=gray,
        fontsize=11,
    )
    f.savefig(ROOT / "kansas-city.png", dpi=155)
    plt.close(f)


def regional():
    f = plt.figure(figsize=(15, 8.6))
    title(
        f,
        "FOUR NEW METROS     •     APR–SEP 2025",
        "Smaller errors did not always mean better basin rankings",
        "Models learned from Charlotte and St. Louis. The comparison uses completed rainfall and approved stream observations.",
    )
    names = ["Houston", "Baltimore", "Denver", "Kansas City", "Pooled"]
    tags = ["hou", "bal", "den", "kc", "all"]
    data = [r for r in rows("scores") if r["subset"] == "interior"]
    for col, (field, tag, lab) in enumerate(
        [
            (
                "mae",
                "Magnitude error   /   lower is better",
                "Mean absolute error in log(1 + rise)",
            ),
            (
                "median_rank",
                "Basin ranking   /   higher is better",
                "Median within-window Spearman correlation",
            ),
        ]
    ):
        ax = f.add_axes([0.155 + 0.447 * col, 0.25, 0.33, 0.402])
        ax.set_title(tag, loc="left", weight="bold", pad=16, fontsize=13)
        ax.set(ylim=(-0.5, 4.5), xlim=(0.0, 1), xticks=np.arange(0, 1.1, 0.2), xlabel=lab)
        ax.axhspan(-0.5, 0.5, color="#edf3f7")
        ax.set_axisbelow(True)
        ax.xaxis.grid(True, color="#d5dfe5", lw=0.75)
        labels = []
        for i, t in enumerate(tags):
            subset = [r for r in data if r["region"] == t]
            labels.append(
                (names[i] + "  " + subset[0]["n"])
                if not col
                else subset[0]["rankable"] + " windows"
            )
            x = [float(q[field]) for q in subset]
            y = np.array([0.155, 0, -0.155]) + 4 - i
            ax.plot(x, y, lw=1.4, color="#8599ac")
            for j, (color, marker, legend) in enumerate(
                [
                    (blue, "o", "Radar rain + 15 min burst"),
                    (teal, "s", "Add soil saturation + impervious cover"),
                    (orange, "^", "Also add mean slope"),
                ]
            ):
                ax.scatter(
                    x[j],
                    y[j],
                    c=color,
                    marker=marker,
                    s=88,
                    zorder=3,
                    edgecolor="white",
                    label=legend if not col and i == 0 else None,
                )
        ax.set_yticks(range(4, -1, -1), labels)
        ax.tick_params(axis="y", length=0, pad=10)
    f.legend(loc="center", bbox_to_anchor=(0.51, 0.751), ncol=3, frameon=False, fontsize=12)
    f.text(
        0.05,
        0.115,
        "125 basin observations in 16 windows   /   14 windows had enough basins and variation to compare rankings.",
        weight="bold",
        fontsize=12,
    )
    f.text(
        0.05,
        0.06,
        "Denver: only 2 of 22 observations had ≥0.20 in of six-hour basin rain. These are retrospective stream responses, not flash-flood predictions.",
        color=gray,
    )
    f.savefig(ROOT / "transfer.png", dpi=155)
    plt.close(f)


if __name__ == "__main__":
    kansas()
    regional()
