# H9 | Geographic susceptibility explorer v0.1
**18 December 2026 · Research branch · Offline historical replay**

[Download the self-contained explorer](H9-Watershed-Explorer.html) (use GitHub's download button, then open in a current browser) · [High-resolution map preview](watershed-preview.png) · [Next-hour response verification](rank-preview.png)

![Two sample watershed maps, soil saturation fill and 1-hour rainfall marker](watershed-preview.png)

## Purpose

Give forecasters a geographic view that distinguishes underlying watershed conditions from rainfall evolving over individual upstream drainages. This is a first research prototype: no composite susceptibility weights, flood-clearance categories, probability, warning thresholds or operational alerting. A negative or unavailable forecast surplus never hides the underlying map.

Six sampled regions (Houston, Baltimore, Denver, Kansas City, Blue Ridge, west-central Florida) contain 79 previously selected nonoverlapping USGS upstream drainage polygons. There are 26 six-hour historical shifts, 350 basin-shift records, using the existing [transfer](../transfer/README.md) and [independent terrain-regime](../upstream/README.md) research. No new events selected on the outcome. This is national in development scope, not contiguous CONUS coverage. Gaps outside the 79 basins have no inferred values. Burn-scar membership/recovery is not established in these footprints; the separate [postfire research](../postfire-inventory/README.md) remains the pathway for appropriately reviewed basin-specific threshold context.

### Use the viewer

1. Select a region and historical UTC shift.
2. Choose one basin fill: NWM 0–40 cm soil saturation, NLCD impervious cover, mean MERIT slope, or preceding six-hour MRMS MultiSensor Pass 2 rainfall. These are source-specific physical units, no percentiles or weights, and monotonic map colors have descriptive breaks only. Static layers are fixed; the NWM analysis is fixed at two hours before start, not updated during the six hours.
3. Choose the outlet marker for radar-only 15/30/60/180-minute rolling basin-mean rainfall. It represents area-average rainfall, not a gauge measurement at the outlet. Zoom and pan, click a basin or table row, and inspect the source times and coverage. State boundaries are the simplified existing repository reference; intentionally not a substitute for detailed shorelines or administrative data.
4. Move the five-minute slider. Each trailing accumulation requires every quarter, native spatial intersection and at least 90% drainage coverage. The most recent archived available quarter is the end of the window, with its valid time and age exposed. If the most recent quarter is >30 min old, hide the entire selected radar window. 30 min is a provisional research freshness screen; no stale backfill or partial-window scaling. Previous-shift radar quarters were not preserved in this evidence, so the 1-/3-hour displays warm up rather than padding. Preceding Pass 2 is hidden until its archived modification time. Unknown values are gray or hatched.
5. Select **Later review** to see the final six-hour Pass 2, subsequently approved USGS peak rise (edge flags preserved), and signed six-hour HRRR vs nominal FFG in the five shifts with those archived comparisons. These outcomes and the later-modified FFG are suppressed in replay. The actual research HTML contains the outcomes for retrospective use; this is a visual separation, not blind experimental randomization.

The archive modification timestamps are source-specific publication proxies; actual original receipt and WPC workstation lag were not observed. NWM creation time likewise does not certify availability. Never score this replay as prospective lead-time verification. Present-day operational freshness policy will need actual receipts. Rain histories and USGS response are independent from map symbology.

## Coverage

The 72 five-minute evaluation slots per shift (not zero-time) give 25,200 potential basin-slots per duration. For each slot the newest available quarter is checked for age and the preceding contiguous quarters for availability and common support. Warm-up includes no published quarter or too few quarters since the start; missing is a gap or insufficient spatial support after warm-up; stale is the >30-min cutoff. Categories are exclusive.

| Rolling duration | Available | Warm-up | Stale | Missing |
|---|---:|---:|---:|---:|
| 15 min | 23,258 | 1,130 | 812 | 0 |
| 30 min | 22,252 | 2,128 | 812 | 8 |
| 1h | 20,120 | 4,376 | 696 | 8 |
| 3h | 12,176 | 12,676 | 340 | 8 |

These are archive-proxy slots including dry weather; not measured service uptime. One Florida drainage has <90% soil coverage in all five shifts (86% in the July 14 case) and is explicitly unknown rather than imputed. See [all availability](availability.csv) and [audit](audit.json). Original subgrid fractional weighting uses the 0.01° MRMS native lattice, 40×40 subcells and latitude correction; no interpolated fine-scale rainfall.

## Independent next-hour response diagnostic

![Short-duration rain versus individual ground fields for ranking subsequent stream rise](rank-preview.png)

This is a desk research check of each *individual* field, not a score. For the first five hours of each shift, at five-minute spacing, compare the archive-proxy trailing rain available at that clock to subsequent approved USGS rise in the next hour. Baseline is the latest observed approved discharge at or before the cutoff (within 15 minutes). Require an actual future series ending within 15 minutes of the one-hour horizon with no >30-minute gaps, no provisional/invalid/qualified records within the support window (REVISED allowed), and compute max(0, future peak minus baseline) per unit area. A zero rise is not a verified absence of flash flooding. Observations are used only for later outcomes; no future values influence map color.

Use identical eligible basins for all fields: all four trailing rain durations, soil, imperviousness, slope and outcome present, ≥3 basins and nonconstant positive observed response. Of 1,560 possible first-five-hour shift-slots, 604 had a comparable response, and 546 slots across 25 shifts also had rank variation in all seven fields. Unique top available in all candidates at 543 of those slots. The median correlation is the median across shifts of each within-shift median, so long-lived cases do not dominate it; top counts are descriptive correlated slot counts.

| Individual field | Median within-shift Spearman | Top basin matched / 543 |
|---|---:|---:|
| 15 min rainfall | 0.271 | 124 |
| 30 min rainfall | 0.226 | 126 |
| 1h rainfall | 0.241 | 107 |
| 3h rainfall | 0.179 | 91 |
| Earlier soil saturation | 0.089 | 107 |
| Imperviousness | 0.089 | 75 |
| Mean slope | −0.057 | 28 |

The local short burst deserves its own prominent display. All ranks are modest and cannot support selecting a single basin or declaring absence of hazard. The same historical shifts were used to develop the prototype, so this is exploratory, not independent forecast skill or warning lead; repeated slots and neighboring basins are correlated. No impact labels and no retrospective warnings inferred. Next: prospectively record actual receipt clocks when wet opportunities emerge, score across predeclared independent storms and regions with basin/impact verification, and compare component interactions against rain-only and existing FFG baselines. Extend areas using a national hydrologic unit strategy (outlet identity, overlapping upstream areas, coverage and small flashy drainages), then add verified burn-scar and rain-phase/snow context. NLDAS-3 dynamic land outputs can be plugged in as separate source fields once available.

[Rank metrics](rank-summary.csv) · [Individual shift/slot diagnostics](rank-slots.csv) · [All candidate slots and missing opportunities](rank-coverage.csv)

## Reproduction and delivery

Use the two previously archived private numerical bundles named in [transfer methods](../transfer/METHODS.md) and [the additional terrain experiment](../upstream/README.md). The saved archive input ledgers include kernel sources and valid times. With those restored as before, run:

```sh
cd review/h9-20261210
sha256sum -c geographic-prototype/input-sha256.txt
sha256sum -c geographic-prototype/flow-input-sha256.txt
cd geographic-prototype
/usr/bin/python3 build.py
/usr/bin/python3 verify.py
/usr/bin/python3 figures.py
/usr/bin/python3 package.py
node check.mjs
sha256sum -c SHA256SUMS
```

The page embeds compressed numerical display data and existing simplified state shapes (the original repository asset is review/vendor/us-states.json; the copy here has a trailing newline). It requires a browser supporting DecompressionStream (modern Chrome, Edge, Firefox, Safari). No network, tiles, CDN, backend, or publishing jobs are required to open the saved HTML. The full uncompressed data JSON is regenerated from the pinned evidence, not separately stored in Git. Input and output hashes and the browser-independent JavaScript control harness are preserved. Local Chromium's executable was absent, so full real browser/mobile visual acceptance remains open; the embedded JavaScript did execute in the Node harness, and both static review figures were inspected. No change to the operational dashboard.
