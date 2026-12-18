# H9 landscape and rainfall desk | research v0.2

**December 18, 2026 — retrospective research only.** [Download self-contained HTML](H9-Landscape-Rainfall-Desk.html) (download and open in a modern browser) · [High-resolution case comparison](desk-preview.jpg) · [Forecast window table](forecast-windows.csv) · [Gauge-duration comparison](gauge-duration-summary.csv).

The dual-map desk gives forecasters two independent tasks: examine watershed ground conditions and interrogate the precipitation forcing that could exploit them. Both retain the same geographic extent, zoom, pan, selected site and evaluation clock. No composite susceptibility score, probability, flood-clearance category or alert. Ground is never conditioned on QPF or surplus sign.

## What's inside

- Ten regions, 114 distinct monitored drainages (95 previous + 19 new), 37 six-hour historical shifts (2024, 2025, 2026). The 0.5–<5 and 5–200 mi² cohorts are distinct; overlapping upstream areas are not summed. Zion is retained with zero eligible drainages and its larger North Fork gauge in later review. These are sampled domains, not contiguous national coverage.
- Select NWM 0–40 cm saturation (fixed earlier analysis), 2024 NLCD imperviousness, MERIT slope, or preceding 6h MRMS Pass 2 as basin fill. Outlet circles show 15/30/60/180-minute area-weighted basin rain, not point rain at outlet. 2024/2026 shifts have three-hour input warm-up; 2025 has only saved quarters after start. Gate by archive modification/valid time, 30-minute age, contiguous coverage and >=90% weighted area. Unknown stays unknown.
- Independent HRRR rainfall: frozen cycle initialized three hours before shift, 1/3/6-hour accumulations and exact UTC start/end. Forecast availability does not depend on future radar or FFG. Full window is fixed at initialization; later desk clocks label windows elapsed/in progress rather than suggesting a new forecast.
- Signed QPF minus matching-duration nominal FFG is **Later review** only: all archived FFG objects were modified after their shifts. Show paired QPF, FFG, signed value and common-area fraction above guidance at >=90% support. No inference of flood probability.
- Later 6h Pass 2, USGS rises, report points and gauge context appear only in Later review. 2025 approved shift peak rises follow original 12h search; 2024/26 maxima use original 30/60-minute subsequent rise diagnostic. Mixed approval sensitivity is distinct. Zion peak 5,920 ft³/s and 15.09 ft at 20Z are approved; its precipitation is provisional. No report or rise does not prove no flood.
- Burn severity, spectral change and independent postfire references stay separate until a drainage is explicitly matched. The [Bond Fire independent check](../postfire-inventory/README.md) missed five of eight observed debris flows with the 15-minute reference; it cannot be repurposed as a broad flood cue. No recovery or clearance inferred.

## Forecast arithmetic and transfer

New 2026 HRRR uses the five existing [forward-year windows](../h9-forward/cases.json), with no outcome-based reselection. All new range retrievals succeeded. The original five 2025 forecast cases are unchanged. Validate GRIB cycle, valid hour, explicit one-hour accumulations, units, range hashes, land and phase flags. Bind nominal FFG to latest archived snapshot strictly before shift start; check archive modification separately. Endpoint phase screening cannot certify liquid rain throughout an hour.

Display nearest-cell HRRR and guidance on native 0.01° radar lattice, without adding model detail. Forecast mask depends on model land, valid precipitation and phase endpoints only. Nominal surplus adds valid FFG but no later radar or Pass 2. Verification intersects observed fields separately. Counts are cropped-domain cell-windows, not independent storms, area, operational detection rate or skill. All 110 HRRR window clocks precede shift start; all ten FFG archive objects postdate their shifts.

| New frozen 2026 sample | Windows | Common cell-windows | Forecast above nominal FFG | Radar above nominal FFG | Overlap |
|---|---:|---:|---:|---:|---:|
| 1h | 30 | 361,019 | 25 | 235 | 0 |
| 3h | 20 | 233,733 | 0 | 297 | 0 |
| 6h | 5 | 56,542 | 0 | 80 | 0 |

Six-hour Pass 2 has 97 observed positive cells (Cincinnati July 17: 10; Zion: 65; Tucson: 22); none overlapped positive forecast surplus. Pittsburgh radar-only had two positive cells while Pass 2 had zero. Calendar comparison had zero positives in both. Recomputed 2025 matched counts agree exactly with original report. Negative surplus cannot mask ground or brief rainfall: forecast misses and threshold limitations remain possible. Archive retrieval cannot recover missing original FFG receipt clocks.

## Independent gauge duration cross-check

New 15/30/60/180-minute native-pixel versus USGS decumulated rainfall sums require every preceding matched quarter in the six-hour window. All three rainfall series are provisional. Peaks are maxima over matching contiguous windows, possibly at distinct endpoints (recorded).

| Station | 15m gauge / radar (in) | 30m gauge / radar (in) | 60m gauge / radar (in) | 180m gauge / radar (in) |
|---|---:|---:|---:|---:|
| Pittsburgh 03085734 | 0.35 / 0.52 | 0.42 / 0.71 | 0.45 / 0.73 | 0.45 / 0.73 |
| Tucson 09484000 | 0.13 / 0.13 | 0.20 / 0.20 | 0.32 / 0.28 | 0.48 / 0.47 |
| Zion 09405500 | 0.63 / 0.33 | 1.04 / 0.63 | 1.06 / 0.63 | 1.10 / 0.63 |

Zion's 30-minute peak equates to 2.08 in/hr gauge versus 1.26 in/hr radar. Pittsburgh 0.84 vs 1.42 in/hr. Equivalent rates only for those half-hour windows. Three points do not establish regional bias, threshold, hydrologic causation or receipt lead. Each station has 24, 23, 21 and 13 pairs respectively; overlapping windows are dependent. [All matched intervals](gauge-duration-windows.csv).

## Reproduction and next steps

Restore earlier numerical evidence from [geographic prototype](../geographic-prototype/README.md), [multiscale study](../h9-interactions/README.md), [2024 cases](../h9-independent/README.md), [2026 study](../h9-forward/README.md) and [surplus stress test](../surplus-windows/README.md). The [new Drive bundle](archive.json) contains new range bytes, source metadata, display JSON, gauge tables and input hashes. System Python GDAL/NumPy/SciPy/PIL/matplotlib: fetch_forward.py (optional if source archive restored), assemble.py, gauge_duration.py, preview.py, package.py. Run node check.mjs to execute actual embedded JS and gzip payload; 37 shifts, 407 shift/window combinations, scale, timing, negative surplus, unknown and review separation passed. Static maps visually inspected. Local Chromium executable absent; real browser/mobile acceptance still pending.

Next: second deterministic forecast (RRFS where archives support identical windows and constraints), actual in-slot FFG receipts, more independently approved gauge outcomes and small-basin coverage, spatially matched postfire references and HUC12 context with ungauged coverage explicitly separate. Dynamic NLDAS-3 remains a separate future input. No operational dashboard, main branch, schedules or alerts changed.
