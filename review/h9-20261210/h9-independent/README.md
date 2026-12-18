# H9 independent 2024 flood-case and scale verification | Dec 18, 2026

A retrospective held-out-season test of the [multiscale H9 prototype](../h9-interactions/README.md). Four documented flood periods and two fixed calendar comparisons, selected from independent public event evidence before numerical analysis. All 2024 cases are outside the 26-shift 2025 training sample; the trained models use later seasonal data, so this is not a forward-in-time hindcast or prospective skill estimate. No new operational score, alert or layer.

[Rainfall maps](independent-rain.png) · [White Marsh hydrographs](white-marsh-preview.png) · [Summary](summary.csv) · [All basin results](basins.csv) · [Coverage ledger](coverage.csv) · [Report linkage](reports.csv) · [Warning issuance linkage](warnings.csv)

## Case inventory

| Frozen UTC evaluation window | Evidence | Median / maximum basin 6h Pass 2 rain (in) | Common next-hour rank slots large / small |
|---|---|---:|---:|
| Baltimore July 17 19Z–July 18 01Z | [Storm Data](https://www.weather.gov/media/lwx/stormdata/2024/Jul%202024.pdf#page=14): Rosedale vehicle stranded 22:25Z | 0.204 / 1.327 | 57 / 52 |
| Baltimore August 6 17–23Z | [Storm Data](https://www.weather.gov/media/lwx/stormdata/2024/Aug%202024.pdf#page=15): White Marsh stage crossing 20:06Z | 0.028 / 2.011 | 61 / 40 |
| West-central Florida August 5 00–06Z | [Debby](https://www.weather.gov/tbw/HurricaneDebby2024), documented regional flash/river flooding | 1.128 / 3.911 | 61 / 31 |
| Blue Ridge September 27 06–12Z | [Helene](https://www.weather.gov/gsp/20240926-20240927_flood_eventSum), catastrophic regional flooding | 3.077 / 5.268 | 61 / — |
| Baltimore July 10 19Z–July 11 01Z | Seven-day earlier comparison | 0.017 / 0.081 | 34 / 11 |
| West-central Florida July 29 00–06Z | Seven-day earlier comparison | 0.018 / 0.095 | 25 / 0 |

Calendar comparisons were chosen independent of precipitation and impacts, not certified negative flood events. No WFO archive flood reports or original warning polygons in the sampled domain/windows for either; no claim of exhaustive event coverage. Six-hour median/max include both scales and may overlap; physical rainfall support and ranks use separate cohorts. The four impact windows have documented regional flood events, not universal basin-specific flood labels.

## Numerical verification

All 228 MRMS fields (36 quarter-hours per shift including 3h pre-window warm-up, plus preceding and completed 6h Pass 2), six generation-pinned NWM soil analyses, six discharge queries and six LSR queries retrieved and checked. All six warning archives returned valid shapefiles, including empty sets. Native cropped arrays retain parent SHA-256, MRMS product, valid UTC, archive modification and retrieval UTC; NWM validates original generation MD5, native geometry, units, timeCreated before each shift. 2024 NLCD fields and frozen catchment geometries from the existing research archive. No new gauge geometry selected from results. Soil from NWM, not SPoRT RSM.

72 five-minute slots per event and cohort per target horizon; 30 and 60 minute nonnegative next-window discharge rise per square mile from approved, non-estimated USGS values with preceding baseline and coverage requirements. Flow approval is later evidence. Only complete rainfall accumulations whose component archive modification time is at/before decision time; last radar valid age <=30m. Prior Pass 2 held until recorded archive modification. Completed Pass 2 is for later rain verification only. Common support across every candidate with >=3 comparable catchments and varying response and predictions; numerical near-constant tolerance 1e-12. No backdated receipts. All inputs/targets recorded in separate archive. No FFG or forecast skill measured here.

17,454 complete basin-slot-horizon rows (8,732 for 30m and 8,722 for 60m); 1,584 slot-cohort-horizon opportunities. Common slots: 298 / 299 large and 123 / 134 small at 30 / 60 min respectively. Florida July 29 small cohort has no common rankable slot. Repeat observations are correlated; no independent confidence interval or probability is estimated.

Freeze the existing ridge (0.15) and same transforms from v0.1. Refit only on 2025 large-basin rows with three prescribed training scopes: all, other regions only, same region only. The latter shares gauge geography and tests seasonal rather than geographic transfer. All use unchanged within-slot normalization, shift/slot/site weighting and training-only scaling. No 2024 optimization or selection of best regional weights. Distinct results in summary.csv: documented event periods, calendar comparisons, all six and event-level; two response horizons.

| Documented flood periods only | Large 30m | Large 60m | Small 30m | Small 60m |
|---|---:|---:|---:|---:|
| 15 min radar | .324 | .353 | .000 | .264 |
| 30 min radar | .340 | .380 | .245 | .306 |
| 60 min radar | .387 | .414 | .313 | .441 |
| 180 min radar | .416 | .432 | .384 | .388 |
| Other regions: rain-only model | .421 | .435 | .375 | .393 |
| Other regions: full ground interactions | .183 | .200 | .336 | .358 |
| Same region: full ground interactions | .212 | .227 | .229 | .109 |

Median Spearman within each shift, then across shifts. Four larger-basin shifts, 240 slots at each horizon; three small-basin shifts, 112/123 slots. These samples favor sustained rain for overall ranks, with 60m rain particularly informative for the small cohort at the hour horizon. This is different from the earlier 2025 sample and cautions against universal duration or ground weights. Full ground interaction fits do not improve the aggregate rank for the documented event subset. However, on unique top-basin common support, held-region model plus ground interactions improves small-basin top matches from 35/111 to 51/111 (while rank declines .393 to .358). The three-basin Florida result is especially sensitive to ties; no new calibration justified. Larger-basin held-region rain-only vs full 82/207 → 79/207 top matches; 180m rain alone 99/207. Same-region calibration, with few shifts and shared locations, is not consistently superior.

## Independent impact and White Marsh Run

11 in-domain archived reports over evaluation plus context (9 within evaluation); three distinct report points geometrically intersect at least one monitored basin, with one nested-basin intersection. 29 original FFW issuance records intersect monitored basin geometry across the query windows (21 overlap evaluation by original issuance/initial expiry); warning intersections are operational context, never actual flood truth. Use original issuance/initial expiry, not final shortened expiry as if available at issue time. A report coordinate may be rounded/representative; no forced nearest-basin labels.

White Marsh Run (USGS 01585100; 7.61 mi²), August 6: NWS report stage threshold 11 ft, crossing about 20:06Z, crest 11.36 ft. 97 approved 5-min USGS stage observations confirm 11.36 ft at 20:20Z; six samples at/above 11 ft (20:10–20:35Z); the reported 20:06Z crossing is between the 20:05 and 20:10 observations. The original FFW covering the gauge drainage was issued 18:29Z. Road closure report at 19:39Z intersects both downstream and nested upstream drainage USGS 01585090 (2.73 mi²), with later product issuance at 20:39Z. NWS report time is event time, not report availability. Later USGS discharge corroborates sharp rise; downstream peak 15/30/60-minute basin rainfall 0.353/0.626/1.136 in, 6h Pass 2 1.320 in; upstream 0.246/0.330/0.501 in and 0.637 in. Earlier NWM saturation 77.9% downstream, 78.9% upstream; 2024 impervious fraction 40.4%/40.7%. Prior six-hour Pass 2 0 in both. The directly matched stage is distinct evidence from the outcome-derived flow rank and neither is an alert lead-time validation. USGS precipitation metadata query near White Marsh returned no suitable series; HADS identifies the stream stations as stage gauges. No independent collocated trusted rain gauge confirmed; radar estimates are not gauge truth.

Sources: [USGS monitoring location](https://waterdata.usgs.gov/monitoring-location/USGS-01585100/), [IEM warning archive](https://mesonet.agron.iastate.edu/request/gis/watchwarn.phtml), [NOAA HADS](https://hads.ncep.noaa.gov/states/MD_dcps.shtml).

## Next science gate

Continue the national geographic framework by adding **new** small and steep headwater drainages beyond the currently monitored three regions, including independently verified flood-stage or impact locations. Extend archived observations with trusted rainfall gauge and gauge-corrected comparisons; pursue genuinely forward-in-time validation of fixed models on later events. Retain separate 15/30/60/180-minute forcing and ground fields, with small-catchment rankings and case-level top identification kept distinct. No operational combined ranking or alerts. Forecast surplus remains separate and signed; verified postfire thresholds remain distinct.

Reproduction: restore private previous evidence noted in multiscale, transfer and upstream READMEs; restore this new evidence archive in this directory. Run `/usr/bin/python3 check_cases.py` then `/usr/bin/python3 figures.py`. Network retrieval scripts are included for provenance but unnecessary for offline replay. The original case freeze and protocol remain as recorded; use the completed source archive rather than retrying old missing receipts. The initial eight-worker radar download was terminated under concurrent memory use, then all 228 fields completed with two workers; no final source gap. Inputs and outputs hashed.

**Verified private archive:** [H9-Independent-2024-Evidence-20261218.zip](https://drive.google.com/file/d/1jfCo-lr8ZRueqzMybld3F0JY0hNqHaM2/view?usp=drivesdk) — 3,391,819 bytes, SHA-256 `cea27522c430728d73e360910753931fbec83192d74eae468ef99b8841c02e86` confirmed by Drive. Includes native crops, raw observations, warnings, source metadata, detailed slot rows/ranks and per-file hashes (report snapshot before this link and small wording clarifications). Training decision-rows.csv SHA-256 `78f5910a8e78af924fcd7f9d208604e76b3382acba7fc02686a50fcef2ff3303` from the multiscale evidence.
