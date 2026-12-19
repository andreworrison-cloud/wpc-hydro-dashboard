# H9 research | Postfire basin thresholds and Gulf Coast paired cases — 19 December 2026

**Research only.** Historical susceptibility is distinct from rainfall forcing. No new alert thresholds, no active monitor, no operational publisher or dashboard changes.

## 1. Postfire assessment access and short-duration comparison

Recovered the [official USGS postfire dashboard](https://usgs.maps.arcgis.com/apps/dashboards/c09fa874362e48a9afe79432f2efe6fe) locations and underlying [hosted feature service](https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/USGS_Post_Fire_Hazard_Assessment_Data/FeatureServer): 59 Eaton (v1.0, assessment Jan 19 2025), 198 Palisades (v1.1, Jan 15 2025), and 562 Bridge (v1.0, Sept 28 2024) basin polygons and corresponding outlet records. The static scenarios are peak 15-minute average rates of 40, 24, and 34 mm/h respectively. These scenarios are not realized probabilities for Dec 2026. The official service has probability/volume/combined hazard categories, not numerical I50/I75. Exact linked ScienceBase catalog and ZIP attempts all returned HTTP 403 on Dec 19 23:50Z. Preserve that gap.

A [separately hosted public UCSD ArcGIS layer](https://www.arcgis.com/home/item.html?id=fc656c1fff824253b1b5ebe6c4de4613), created Jan 28 2025, contains individual Eaton numerical I15/I30/I60 at modeled 50% and 75% probabilities and basin attributes. All 59 geometries have unique best matches to the official Eaton v1.0 polygons (intersection-over-union rounds to 1.00000) and matching 40 mm/h probability category. This is strong spatial corroboration of origin, **not direct verification of numerical threshold version**. The [official USGS design-storm plate](https://landslides.usgs.gov/static/landslides-realtime/fires/eat2025/image.pdf) confirms scenario units; [USGS method documentation](https://ghsc.code-pages.usgs.gov/lhp/wildcat/api/config/assess.html) explains duration and probability levels. Use secondary numerical references for research with provenance, not operational thresholds; age/recovery and storm-specific transferability are unresolved. No numeric Palisades or Bridge thresholds recovered.

Historical Eaton I15_50 ranges 16.00–64.54 mm/h; I30_50 ranges 12.70–47.00 mm/h. On the existing frozen 1 Dec 2026 12–18Z shift, use complete quarter-hour MRMS RadarOnly on its 0.01° grid, 120x polygon supersampling with cosine latitude area adjustment, >=90% valid basin area per interval. 59/59 have valid peak comparisons; none of the basin-mean radar peaks cross secondary I50 at either duration (largest ratios 0.50 and 0.57). 14/59 polygons have only one radar grid cell with nonzero weight; 38/59 have effective weighted cell count <2 (1/sum(w²)), not independent samples. No subgrid precision or safety inference.

Three California Geological Survey gauges recovered via [CDEC historical records](https://cdec.water.ca.gov/dynamicapp/staMeta?station_id=XWP): XWP Eaton, XFA Palisades/Topanga and XKZ Bridge/Shoemaker Canyon. Each gauge point intersects exactly one official assessment polygon. CDEC event sensor 2 is accumulated inches; local Pacific timestamps converted to UTC (December PST), both exact quarter-aligned observed endpoints required, exclude counter resets, flagged/missing/conflicting values. No interpolation, no synthetic zero, no claim of completeness or approval status, no historical receipt clock. Source station data indicate XWP began October 2025, so it cannot verify the February storm. Values below are largest **sampled matched** intervals, not certified storm maxima. Compare the same end time and native radar pixel, not the basin-average radar.

| Station | 15-min gauge / same radar (in) | valid / possible | 30-min gauge / same radar (in) | valid / possible |
|---|---:|---:|---:|---:|
| Eaton XWP | 0.31 / 0.083 (14:30Z) | 6/24 | 0.53 / 0.189 (14:30Z) | 6/23 |
| Palisades XFA | 0.15 / 0.067 (16:15Z) | 5/24 | 0.20 / 0.114 (16:30Z) | 4/23 |
| Bridge XKZ | 0.17 / 0.063 (15:00Z) | 7/24 | 0.22 / 0.075 (14:45Z) | 7/23 |

At Eaton the 14:30Z endpoints differ by 0.31 and 0.53 inches; all intermediate event records are 5 minutes apart. Gauge equivalent rates are 31.50 and 26.92 mm/h versus secondary I50 of 17.63 and 13.96 mm/h for segment 1119 (official OBJECTID 29410). Point ratios 1.79 and 1.93; radar basin peak ratios 0.45 and 0.52. Gauge represents point intensity, not uniform basin input. This contrast warrants explicit dual evidence and a source-disagreement display. It is not verification of a debris-flow occurrence in basin 1119, a current threshold, or alert lead time. The 14:36Z Sandy and 15:15Z Eaton warnings and previous road reports are distinct evidence, not matched source basins. At XFA full shift exact endpoints yielded 0.40 in vs 0.807 radar point; XWP/XKZ lack full-shift endpoint pairs, so no six-hour gauge totals. Check all durations and endpoint gaps in CSV.

![Postfire basin reference and gauge/radar comparison](eaton-short-duration.jpg)

### Independent outcome pathway

[Geyman et al. lidar dataset v2](https://doi.org/10.5281/zenodo.17836579), published 5 Dec 2025, provides basin-associated measured sediment delivery during the Feb 13 2025 Eaton storm: 25 records (all positive reported storm volumes, range 49–222,290 m³). The authors explicitly modified USGS catchment boundaries. The spreadsheet drainage ID is not established as the USGS segment ID. Preserve study location, study ID, measurement and uncertainty separately. For 4 of 25 rows the archived storm volume does not reconcile to within 1 m³ with the two components described in the README; retain the reported values and differences, do not silently recompute or aggregate them for calibration. Need spatial crosswalk to measured catchments, contemporaneous rainfall and resolution of discrepancy before using these observations as labels. No matching to December 2026 outcomes.

## 2. New national forecast research case and calendar comparison

Frozen event/control selection hash: `57348db6eac7c538a8b89c65d5e5e76db08fec5e40c828223d7884c0c73ec7d3`. [WPC MPD 1615](https://origin-east-www-wpc.woc.noaa.gov/metwatch/metwatch_mpd_multi.php?md=1615&yr=2026), 06:50Z Dec 4, identifies training heavy rainfall near Lucedale/Jackson; fixed synoptic shift 06–12Z and 00Z model init. One-week-earlier November 27 fixed same clock/box/lead before model retrieval; calendar comparison, no assumed flood-free status. Both use direct hourly accumulations, nearest sampling on MRMS grid and conservative endpoint phase/land eligibility (see v3 methods), common forecast+nominal FFG+later observations for numerical comparisons, not forecast-only display. All 82 requested source tasks completed (41 per shift). Archive model modification times precede shift; nominal FFG modified the next day (13:40Z), original receipt unknown. No causal replay or alert skill.

| Six-hour common support | Dec 4 | Nov 27 |
|---|---:|---:|
| Eligible common cells / fixed 23,750 | 1,193 (5.0%) | 23,251 (97.9%) |
| HRRR / RRFS mean (in) | 0.35 / 0.21 | 0 / 0 |
| MRMS Pass 2 mean (in) | 2.41 | 0 |
| HRRR / RRFS MAE (in) | 2.11 / 2.20 | 0 / 0 |
| Observed above nominal FFG | 226 | 0 |
| Either model above / hits | 0 / 0 | 0 / 0 |

Full-footprint Dec 4 Pass 2 maximum is 8.54 in; common support omits most of the domain and every monitored basin has <90% shared six-hour area. Thus no quantitative paired basin forecast for event. RRFS eligibility only 1,738 cells; neither mask can be treated as a zero. Nov 27 had 0 in across full Pass 2 and no in-window LSR in box. At Neely, delayed emergency-manager report of road washout at 10Z was issued 17:48Z; 3 h radar at 10Z 4.34 in vs HRRR 0.24 and RRFS 0.08 (nominal FFG 4.09); 6 h point outside shared support. Wiggins 05:05Z context, not evaluation. LSR reporting incompleteness acknowledged. Windows ending after Neely event are retrospective only.

![Forecast evaluation and fixed calendar comparison](ms-event-control.jpg)

Outcome-independent USGS discharge metadata screen (0.5–200 mi²) yields 9 candidate basins, 8 retained (Crooked Creek polygon metadata mismatch >15% excluded). Both shifts have 8 full observed basin rain averages. All discharge values provisional; qualified estimates and conflicting records excluded, 30/60-minute rises require complete quarter cadence and consistent status. Includes following 6 h, not in-shift. Do not infer unregulated runoff in possible tidal/regulated stations. Three precipitation series retrieved each shift; no computation metadata yet, so no USGS rainfall interval claim.

| Dec 4 basin | Pass 2 (in) | peak radar 15 / 30 / 60 / 180m (in) | 06Z / shift peak / following peak cfs |
|---|---:|---:|---:|
| Cypress Creek nr Janice MS | 2.46 | .364 / .568 / 1.022 / 1.793 | 234 / 1,440 / 1,650 |
| Fish River nr Silver Hill AL | 1.72 | .740 / 1.150 / 1.270 / 1.536 | 60.5 / 108 / 575 |
| Biloxi River at Wortham MS | .78 | .123 / .222 / .348 / .678 | 47 / 150 / 784 |

Cypress largest 60-minute rise 8.50 cfs/mi²; other peak durations not necessarily cotemporal. The dry comparison Cypress was flat to falling (30.2 cfs at start/shift peak); Fish River near Marlow had a 6.42 cfs/mi² maximum 60-minute rise in the dry shift, emphasizing why antecedent/surrounding weather, tide and regulation need independent scrutiny. No hydrologic threshold, skill or “no flooding” inference.

## 3. Next prototype gate

Maintain separate source layers: baseline terrain/imperviousness/moisture, historical postfire category and version, secondary I50 ratio (only matched Eaton), and source-specific recent 15/30m intensity plus observation timestamp/coverage. A point-gauge exceedance should add context even when radar basin averages or forecast surplus are below reference; missing interval remains unknown. Require trusted original numerical files, multiple independent measured source-basin and non-event cases, time-matched observed radar/gauge, explicit uncertainty and true in-slot receipts before a live silent evaluation. Preserve continuous 1/3 h FFG separately from short postfire thresholds. No automatic burn decay or recovery, no operational alerts.

## Evidence and reproduction

- [Private evidence ZIP](https://drive.google.com/file/d/1UnWETLhYY5nS9_lsot0xldwhuwdJR8Xh/view?usp=drivesdk) (56,951,568 bytes; MD5 `42710efa0239c54dcccc5acb0499ca7b`; SHA256 `dd6c6e15c90bf85a3f59cb3de313f7857d7e057cce668101c607c4de63a036e5`; Drive verified both, not shared). Includes all source bytes, metadata, GIS, numerical arrays, scripts, maps and previous LA quarters, not a live feed capture.
- [CDEC pairs](cdec-intervals.csv), [summary](cdec-summary.csv), [basin crosswalk](cdec-basin-join.csv), [Eaton references](eaton-basin-reference.csv), [USGS inventory](official-basin-inventory.json), [lidar outcomes](eaton-20250213-lidar.csv).
- [Frozen cases](frozen.json), [grid comparison](ms-comparison.csv), [basin comparison](ms-basin-comparison.csv), [report points](ms-report-points.csv), [stream response](ms-rises.csv), [clocks](ms-clocks.csv), [raw hash manifest](raw.sha256), [source metadata](source-metadata.json); full geometry in ZIP.
- Unzip into an empty workspace; run `sha256sum -c phase4/publish/raw.sha256` at root. The ZIP includes reused compare/build/weight scripts. For weights helper import `national.py` and `snapshot.json` from this results directory into `pair/helpers/atlas/` (both were used unchanged; hashes in helpers.sha256). Run `/usr/bin/python3 phase4/postfire.py`, `phase4/lidar.py`, `phase4/ms_compare.py`, `phase4/figures.py` with GDAL, NumPy, pyproj, matplotlib and Pillow. No need to rerun network probes. Validate derived CSVs and figures against output manifest. Data capture is retrospective; no receipts are recreated.
