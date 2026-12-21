# H9 v8 — experimental 1–3 hour rainfall and basin response replay

Research only · 20 December 2026 · WPC MetWatch development. No alert, operational deployment or new scheduler. The goal is to anticipate rainfall moving into susceptible basins, even when RFC FFG surplus is negative. Keep susceptibility, forecast forcing, observed response and data availability distinct.

## Decision for the next prototype

Advance a **parallel rainfall forecast comparison**: recent 15/30/60-minute radar accumulations and growth, motion-extrapolated rainfall, HRRR 1/3-hour forecast, and a fixed blend as an experimental comparison. Display the landscape/soil profile, active stream response, and individual forecast/surplus fields without gating susceptibility on any of them. Do not promote the fixed blend as a universal forecast, or the experimental response regression as a hazard score. Work next on convective redevelopment and adaptive motion reliability, independent events and truly low-rain controls. Require prospectively recorded numerical feeds before evaluating warning lead or false alarms; no automatic alerts.

![Rainfall comparison](rainfall-replay.jpg)

![Benchmark comparison](nowcast-benchmarks.jpg)

## Frozen experiment and clocks

The exact case list, anchors and algorithm were frozen at 2026-12-20 19:53:44Z before new source retrieval, SHA-256 9d7c878622a97b36dc96479e88de61be688c2558b87076908bd5c2924b039695. Broad replay: 14 existing six-hour windows, at +2/+3 h, 1/3 h future positive peak discharge rise divided by basin area (cfs/mi²); region-held-out, fixed ridge alpha 1 on log1p response, region/case balanced. 572 scheduled basin-anchor-horizon opportunities, 94 one-hour and 73 three-hour eligible (84 and 64 distinct sites, 12 shifts/10 regions). Overlapping gaps: previous hour history 200, nominal forecast support/clock 138, approved response chain 121, radar clock 60, landscape 4. See opportunity ledger for all reasons. Recent rain ending before the decision and future rain windows do not overlap; no filling the time gap.

Forecast QPF uses the preserved older HRRR cycle and nominal FFG common support (>=90%). Rain history uses >=99.99% support; spatial masks across products need not be identical. All 167 matched FFG archival modification times are AFTER their decisions; the ratio is explicitly a nominal retrospective benchmark, never a clock-qualified predictor or live surplus. QPF-only and other causal-proxy variants do not use FFG values, but selection is conditional on that historic support. Gauge observations are approved retrospective values with no original receipt clocks. Terrain, imperviousness and antecedent NWM soil are independent landscape variables with soil valid/creation cutoff at shift start. No calibrated flood thresholds, probabilities or operational real-time receipt claims.

Focused replay: eight shifts, one fixed +4 h decision per shift; Baltimore July 14 2025, Kansas City July 17 2025, Helene September 27 2024, St Louis July 26 2022, eastern Kentucky July 28 2022, Kerr July 4 2025; plus a new independently dated St Louis July 16 2024 event and July 9 calendar comparator. Dates selected before retrieval, not a random or blind event sample; same St Louis geography. HRRR cycle decision minus two hours, hourly APCP leads 3,4,5 with land and liquid phase checks. Numerical MRMS radar-only 15-min QPE (0.01° grid) supplies a prior 30-minute mean and translation determined by correlation of successive 30-minute means; fixed upstream box buffer and displacement search, no growth extrapolation. Forecast 15-min intervals from the earlier mean center. Fixed blend averages motion and HRRR first hour; HRRR alone hours 2–3. All eight clocks pass nominal archive-modification cutoff (HRRR about 59 min before decision, latest radar valid 15 min before decision); no actual workstation/runner receipt. All eight translations usable (corr .484–.853); both 2024 STL examples hit the search boundary, reducing confidence. No inference that a moving radar-only QPE product forecasts new cells.

160 primary radar quarters + 8 extra earlier quarters for retrospective transfer diagnostic, with raw SHA and valid/modified times. 195/196 initial source tasks succeeded; one KC HRRR lead-2 503 recovered. Separate corroboration 3/4 initial tasks succeeded; Baltimore LSR 503 recovered. Fetch logs preserve original failures, metadata preserves actual later retrieval UTC; no simulated receipts. New St Louis discharge and point rain obtained from USGS Water Data, reports from Iowa Environmental Mesonet LSR archive, NWM soil from NOAA archive. All retained target precipitation gauge intervals have exact complete approved native cadence. Point comparisons are not basin means or necessarily colocated with stream gauges. Later radar-only QPE is an imperfect verifying reference, not gauge-corrected ground truth.

## Results A: future rainfall on matched support

All five rainfall fields finite on >=99% of each included basin (the future verifying mask is used solely for evaluation). Eight selected shifts; 89 one-hour and 81 three-hour basin-shift comparisons. Equal case weights; MAE in inches:

| Method | 1 h | 3 h |
|---|---:|---:|
| Stationary radar | 0.473 | 1.253 |
| Moving radar | 0.290 | 0.586 |
| HRRR t−2 h | 0.316 | 0.554 |
| Fixed blend | 0.260 | 0.489 |

Relative to HRRR, the blend reduced matched case-balanced MAE ~18% / 12%. Relative to stationary radar ~45% / 61%. Blend mean biases −0.115 / −0.232 in, i.e. rain still underestimated. No claim of independent prospective skill. July 16 STL HRRR alone outperformed blend (0.574 vs 0.753 in one-hour and 0.766 vs 0.951 in three-hour case MAE). Maintain independent rain components rather than always blending. Full maps preserve separate candidate fields; verification overlay denotes observed later radar QPE.

## Results B: future peak discharge rise

Region-held-out metrics on broad matched rows, log1p absolute error followed by physical MAE in cfs/mi² (lower is better):

| Candidate | 1 h log | 1 h physical | 3 h log | 3 h physical |
|---|---:|---:|---:|---:|
| QPF only | 1.008 | 14.28 | 1.772 | 40.46 |
| Nominal ratio (late FFG) | 1.025 | 14.36 | 1.801 | 40.70 |
| Stream only | 0.946 | 13.93 | 1.626 | 38.80 |
| Radar history | 0.646 | 21.76 | 1.317 | 57.48 |
| Radar + stream | 0.633 | 18.78 | 1.334 | 50.99 |
| Radar + stream + QPF | 0.558 | 13.38 | 1.289 | 44.87 |
| Radar + stream + QPF + landscape | 0.567 | 13.80 | 1.245 | 76.12 |

Adding forecast forcing to radar + stream improved one-hour log error by ~12% and physical MAE ~29%; at three hours the gauge-only benchmark still had lower physical MAE. Landscape features sometimes reduce transformed error at the cost of large physical magnitude errors. Do not interpret this regression as a calibrated susceptibility map. Landscape remains vital as a separate spatial context.

A post-result transfer diagnostic (not predeclared independent validation) fits broad models excluding the entire target region, substituting the fixed latest HRRR, motion and blend input for the older frozen QPF. Predictor-only support >=99.99% across candidate rain and 2h history; approved complete discharge chain and antecedent soil clocks required. 78/69 eligible one-/three-hour comparisons; 11/20 withheld. The eight target cases were fully captured in the archive, but only eligible rows enter regression. No verifying future precipitation used as predictor. Case-balanced log MAE: radar history + stream 1.071/1.768; + latest HRRR 0.900/1.587; + landscape 0.915/1.561; replacing HRRR with motion 1.101/1.562; blend 0.976/1.577. Physical MAE latest HRRR + history + stream 29.17/62.77; +landscape 29.49/64.89; motion + landscape 32.05/69.59; blend + landscape 30.05/66.55. Thus the better aggregate rainfall blend does not translate into better hydrologic magnitude. Keep processing paths distinct.

## Case interpretation

**Long Quarter Branch near Baltimore, 14 July 2025, 22 UTC.** 1.98 mi², ~42% impervious. First-hour basin rain: stationary 0.007 in, moving 0.652, HRRR 0.399, blend 0.525, later radar 1.304. Approved USGS discharge rose from 4.03 to 1,070 cfs by 22:45Z (538.37 cfs/mi² rise). Regression history + stream 0.31, latest HRRR + landscape 1.82, motion + landscape 3.04, blend + landscape 2.40 cfs/mi²: large miss persists. Separate nearby precipitation gauges show independent heavy rainfall (e.g. 0.95 in 1 h vs radar 0.835, and 0.59 vs 0.315); four subsequent archived local flood reports in domain (three flash flood, one flood), not necessarily within this basin. Do not treat later report time as a live warning clock.

**Maline Creek, St Louis, 16 July 2024, 16 UTC.** 24.4 mi², ~38.5% impervious, NWM upper soil proxy 67.95%. First-hour later radar 1.328 in; motion 0.065, HRRR 1.102, blend 0.584. Approved response 76.56 cfs/mi²; history + stream estimate 2.98, latest HRRR + landscape 20.31, blend + landscape 9.82. The common rain point had approved 1.76 in (radar 1.61) in 1 h, 2.61 in (radar 2.63) in 3 h; 32 subsequent flash-flood LSR entries and one subsequent flood entry, one earlier flash-flood report. Reports are archive entries and may duplicate impacts; no assignment to individual basin or original receipt. On July 9 the calendar comparator was NOT a quiet negative: approved point rain 0.27/0.79 in, radar 0.30/0.82; max eligible approved rise 13.97/86.53 cfs/mi² across sampled basins. No LSR in scope does not prove no event. Maline antecedent soil proxy actually higher on July 9 (73.53%), illustrating why forcing and susceptibility remain separate.

**Next work:** fixed predeclared benchmarks for cell initiation/training/backbuilding, local motion consistency and model/radar disagreement; add independent geographic cases, approved local gauge/gauge-corrected rainfall where available, and genuine low-rain comparisons with missing outcomes retained. Keep terrain, imperviousness and independently verified burn severity as visible scientific context. A prospective silent numerical receipt and availability test is a distinct future gate. No alert lead, probability of flooding, or operational performance estimate is supported here.

## Reproduction and evidence

See frozen.json, validation.json, source ledgers and derived CSVs. Raw payloads and numerical maps in private WPC project Drive evidence; the four predecessor archives are pinned in evidence-index.json. From a restored workspace (directory structure as in the evidence index), /usr/bin/python3 with GDAL, NumPy, SciPy, Pillow: run broad.py, targeted.py, ground_verify.py, transfer.py, figures.py, validate.py in that order by explicit nowcast/ path; ground_verify uses the persisted new soil grid. Acquisition scripts are provided for provenance, not necessary to regenerate outputs and should not be rerun on historical receipts. Recovered source metadata retains real retrieval timestamps. The transfer followup added q08 solely for complete prior twin-hour histories. All checks are structural/numerical, not external validation. No changes outside this research directory.
