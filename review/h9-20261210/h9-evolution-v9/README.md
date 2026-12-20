# H9 v9 — Convective evolution, forecast disagreement and MetWatch research desk

20 December 2026 · research only. Parent v8: 351b0ea7f74eb81d7c9c0aa7c6b12a889faead6b. This phase advances forecast forcing independently of landscape susceptibility. No operational dashboard, alert, schedule, or receipt change.

## Decisions

Retain v8 fixed 50/50 first-hour blend as leading aggregate rainfall comparison, keep HRRR and moving radar visible individually, retain v9 growth/decay and adaptive as experiments. Growth is local residual after correcting for bulk advection: it may help some redevelopment cases, but is not a convective initiation forecast and can overamplify a rainband. Do not gate susceptibility on forecast magnitude, negative surplus, or disagreement. Advance the geographically focused prototype for human review. Next science gate: locally resolved motion/growth, especially boundary-hit handling, initiation and training diagnostics using independent environmental/GOES/lightning information with real clocks, larger independent event and non-event sample, then prospectively captured receipt test. No probability, calibrated threshold, warning lead, skill or alert claims for operation.

## Frozen sample and inputs

Prior 8 case windows retained exactly; new replay geographies Houston May 2 2024 14Z; west-central Florida Debby Aug 5 2024 02Z. Independent of v8 targeted rainfall experiment, not blind/random event selection or new gauge geometry. Source event context: [NWS Houston May hydrologic summary](https://www.weather.gov/media/hgx/HGX/hydro/HGX_E5_2024_May_new.pdf); [NWS Tampa Bay Hurricane Debby event review](https://www.weather.gov/tbw/HurricaneDebby2024). The matched Tampa window is the preceding local evening; broader event is documented, including coastal and river impacts not attributed to this forecast.

Control screen fixed before retrieval (screen-spec.json): first listed local day with two daily ASOS precipitation totals <0.01 in. Houston May 9 (IAH/HOU), Tampa Aug 19 (TPA/SRQ), all four zero. Tampa control 16Z so sampled prior and future time fit local day; not hour-matched to wet event. Screen selection did not consider basin flow or forecast errors. In final independent checks all 37 basin-shifts met the frozen <=0.05 in criterion: prior 2h radar and both future 1h and 3h radar and multisensor Pass 2, each on >=99% area. These are verified low-rain comparisons, not proven absence of flooding elsewhere. Of those, 26 and 16 reached all-candidate support, due to edge/phase/model missingness. 35/37 had complete approved 3h flow records, max area-normalized increase 0.36 Houston and 0.10 Tampa cfs/mi². None of the six methods forecast >=0.5 in on matched low-rain rows.

Freeze 21:22:25Z before retrieving new cases; method-detail.json was fixed before numerical scoring; screen-spec and controls preserve screening and selection clocks. All earlier archive hashes preserved. 252 full 15-minute radar quarters (168 earlier and 84 newly recovered), 36 hourly multisensor Pass 2 files, all twelve HRRR cycles exact t−2h with phase/land masks, source valid and modification cutoffs. Initial acquisition: 54/56 wet tasks; two HTTP 503 on Q19/Q20 Houston recovered via one bounded retry; 56/56 control tasks and 36/36 Pass 2 tasks complete. Four NWM source crops complete; two rows at same Tampa site missing adequate soil support. ASOS 3 initial 429 recovered sequentially, initial metadata retained. Source receipts remain empty; source archive modification before nominal decision is not actual local receipt. Per-hour Pass 2 fields valid after decision and modified later; used only as verification. MRMS source background: [NWS training documentation](https://training.weather.gov/wdtd/courses/rac/documentation/rac24-mrms.pdf#page=197). Pass 2 blends gauge-adjusted radar with other estimates where appropriate; not wholly independent of radar; actual trusted gauges still preferred.

Growth: advect older 30-minute mean to newest mean center; Gaussian-normalized local residual, projected and damped into future with fixed limiter. Adaptive uses local residual, pair consistency, correlation and boundary check; 0.25–0.75 growth weight in hour one, HRRR thereafter. Simple fixed translation search hit boundary in either current or previous pair in six wet shifts (KC, STL 2022, KY, STL 2024 July16, Houston, Tampa), so growth weight capped at .25; no inference that displacement equals storm propagation velocity. 1/3h accumulation starts at nominal decision, last radar quarter ends at t−15m. No filling temporal gap. Dry Houston had true zero translation. Tampa control had wet echoes outside sampled basin support. Full definitions in method-detail.json.

## Results — matched 326 basin-horizon opportunities per reference (163 at each horizon)

All six candidates and verifying reference intersect >=99% basin support; 150 of 163 one-hour and 115 of 163 three-hour matched, 61 withheld per reference. Radar and Pass 2 totals scored separately, same counts, not necessarily identical spatial pixel masks; basin profile and outcome are not used in rain selection. Baselines verified exactly equal to v8 arrays. Case-balanced MAE in inches.

| Method | Pass 2 1h | Pass 2 3h | Radar-only 1h | Radar-only 3h |
|---|---:|---:|---:|---:|
| Stationary | .326 | 1.050 | .348 | 1.075 |
| Moving radar | .221 | .573 | .220 | .557 |
| HRRR | .227 | .417 | .250 | .415 |
| Fixed blend | .189 | .387 | .201 | .393 |
| Growth | .262 | .903 | .253 | .866 |
| Adaptive blend | .207 | .393 | .216 | .398 |

Pass 2 new-event-only (35/26 matched basin-shifts): moving .148/.999, HRRR .210/.645, fixed blend .153/.683, growth .193/.994, adaptive .175/.635. The full-cohort measures are influenced by two quiet shifts; no significance inference. Growth missed none of the five new-event matched 1h basin amounts >=0.5 in (fixed blend missed two, HRRR four, moving radar one), but overestimated some rain. Descriptive small-sample point, not detection/false-alarm skill. For all Pass 2 one-hour rows, low spread <.25 in: 98 opportunities, blend unweighted MAE .196; high spread >=.25: 52 opportunities, .300 (~53% higher); both methods' raw min-max range failed to contain later QPE on 81/150 opportunities, including 62/98 low spread. Difference is useful inspection diagnostic, not calibrated uncertainty or probabilistic envelope.

## Cases (all-candidate common-support 1h rain, inches)

| Basin | Moving | Growth | HRRR | Fixed blend | Later Pass 2 | Approved peak normalized rise (cfs/mi²) |
|---|---:|---:|---:|---:|---:|---:|
| Long Quarter Branch, MD | .65 | 1.12 | .40 | .53 | 1.33 | 538.37 |
| Maline Creek, MO | .07 | .06 | 1.10 | .58 | 1.13 | 76.56 |
| Garners Bayou, TX | 1.24 | 1.75 | 1.43 | 1.34 | .90 | 1.80 |
| Delaney Creek, FL | .75 | .91 | .18 | .46 | .83 | 5.53 |

Growth substantially improved the Long Quarter rain estimate but cannot fix the v8 large discharge magnitude miss. HRRR clearly captured Maline rain better than motion. Houston growth overshot, while Tampa growth was close and moving radar also performed well. For Delaney Creek USGS approved collocated point rainfall 1.27 in, radar-only point .996 and Pass 2 point 1.177 (point != basin). Another nearby point 1.20, radar 1.075, Pass2 1.236. 198 point-period rows from Florida, 196 complete approved, 2 not; no Houston precipitation records returned from this USGS API spatial request (not evidence gauges did not exist). 12/12 and 25/25 one-hour approved flow outcomes for new wet cases; all reference rows with approved full chains: 150/163 1h, 148/163 3h; matched and approved 137/150 and 103/115. Archived local reports: Houston two subsequent and one earlier flash-flood entries; Tampa one subsequent flood and one subsequent flash flood, one earlier flood entry. Refer to product IDs and time crosswalk; reports do not prove individual basin impacts or forecast lead. No new hydrologic regression fitted and no threshold calibration.

## Research desk

Self-contained H9-MetWatch-Nowcast-Desk.html (open downloaded file in browser). All twelve cases, two durations, ten map layers, selectable drainage basins, 2024 Census generalized state boundaries, rain palette, signed HRRR minus motion and recent growth residual, landscape overlay controls independent of forecast, approved retrospective stream history and distinctly labeled later verification. Maps preserve native raster cell structure; HRRR sampled onto radar grid. Individual basin field means require >=99% independent field support; bench metrics require all-candidate intersections, so some values differ. Missing FFG not presented as zero or backdated guidance; burn severity unavailable for sampled basins (separate H4 research). No live requests or operational workflow. Local Chromium wrapper lacked its executable; full interactive visual browser test not performed. Node VM tests exercised all 240 case/duration/layer combinations, selection, toggles, zoom viewBox, verified quiet label, and absence of a clock-qualified FFG field; high-resolution figures visually inspected. Full actual browser test script included for later review. No publication to main, dashboard or external alerts.

## Reproduction

Restore v8 private evidence and four pinned v4–v7 archives as described by evidence-index.json. Extract both current private v9 archives at workspace root (contains evolution/). The standalone HTML is also available [in Drive](https://drive.google.com/file/d/1lntoGC-ZGMJYMograKIXulP7EZbwv68W/view); the compact GitHub copy is gzip compressed. With /usr/bin/python3 GDAL/NumPy/SciPy/Matplotlib/Pillow, run evolution/replay.py then desk.py and figures.py; run node evolution/check-dom.cjs, then validate.py. The initial 429s/503s and actual retrieval clocks remain in logs and metadata. Do not rerun acquisition to reconstruct original receipt. Stored full-resolution grids, maps, all 652 per-reference rows, raw hashes and source metadata are in private evidence. Validation checked 288 raw field hashes, prior baseline equality, freeze hashes, forecast arithmetic, support, outcomes, unique keys; no operational receipts. 
