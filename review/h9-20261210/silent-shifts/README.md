# A silent six-shift trial of hydrologic susceptibility · St. Louis, spring 2025

**Decision for the MetWatch desk:** keep antecedent soil wetness and impervious cover visible as separate context. Show the age of intense rainfall as a forecaster-selected view. This trial does not justify a national susceptibility score or an automatic alert: remembering a quarter-inch burst for an hour roughly tripled the geographic workload, while both reported locations it captured were already warned. A simple model that added the two ground fields did not improve overall stream-response error over rainfall alone.

[Interactive shift review](shift-review.html) (download and open locally; works offline) · [Compare all six shifts](evaluation/shift-comparison.png) · [April 4 desk snapshot](desk/april-04-desk.png) · [Earlier St. Louis matched-basin case](../st-louis-matched/README.md) · [Atlanta desk replay](../atlanta/README.md)

![Rain cue footprint and USGS stream response for all six shifts](evaluation/shift-comparison.png)

## Which shifts entered the trial?

We enumerated **364** six-hour shifts in April–June 2025. To enter the cohort a shift needed at least 0.40 in from six reliable routine observations at Lambert airport, and primary USGS discharge-series metadata spanning the shift at ≥8 of the same ten St. Louis gauges. Select the first six qualifying shifts at least 48 hours apart; freeze that manifest **before** reading stream outcomes, warnings or impacts. Thirteen met the wetness and metadata criteria before spacing and the six-shift cap. Lambert's hourly reporting periods end at :51, nine minutes ahead of the corresponding top-of-hour endpoints. The airport screen uses observed rainfall, so this is an archived silent replay, not a real-time forecast of which shifts will be wet. [All inclusion/exclusion decisions](cohort/screen.csv) · [Rules and frozen hashes](cohort/README.md).

| 2025 shift (UTC) | Near-6h Lambert rain | Latest cue · map-time | 60 min memory · map-time | Median peak flow increase (ft³/s/mi²) | Usable gauges |
|---|---:|---:|---:|---:|---:|
| Apr 2, 18–00Z | 0.96 in | 3.04% | 10.17% | 47.29 | 10 |
| Apr 4, 18–00Z | 2.11 in | 5.54% | 15.59% | 162.27 | 10 |
| Apr 19, 06–12Z | 0.91 in | 1.68% | 5.93% | 33.53 | 10 |
| Apr 29, 06–12Z | 0.52 in | 0.80% | 1.69% | 1.79 | 10 |
| May 3, 18–00Z | 0.41 in | 0.05% | 0.18% | 42.73 | 10 |
| May 16, 18–00Z | 0.63 in | 2.41% | 7.44% | 0.98 | 9 |

Peak response = peak discharge above the pre-shift three-hour median, divided by contributing area. Peaks were sought through six hours after each shift. Rain continuing after the shift can contribute to the observed peak; five of the ten April 19 streams were still rising near the end of that verification window. Six of 59 peaks have USGS estimation flags. [Sensitivity checks](flow/shift_response.csv) retain the contrast between April 4 and the smaller-response shifts even when restricting peaks to the desk shift or excluding estimated peaks. Sugar Creek on May 16 had provisional observations but no approved series eligible for this retrospective comparison. Point reports and hydrographs answer different questions.

## How much geography gets highlighted?

The three rain modes use the same ≥0.25 in/15 min radar-only threshold. Check the most recent available field or retain qualifying bursts through 30 or 60 minutes from their valid end. At each desk minute, only already archived fields may contribute. The denominator is **2,600 native MRMS grid cells × 2,160 minutes**, all usable. This is area-time in cell-minutes, not the number of notifications or the false alarm rate. Official warning polygons are applied in their effective versions. Rounded report points have limited spatial precision.

| Display | Mean map coverage | Report locations at occurrence | 15 min before occurrence |
|---|---:|---:|---:|
| Latest qualifying radar field | 2.25% | 0/3 | 1/3 |
| Burst within previous 30 min | 3.56% | 0/3 | 1/3 |
| Burst within previous 60 min | 6.83% | 2/3 | 2/3 |
| Active official flash flood warning | 2.16% | 2/3 | 2/3 |

All three report locations occurred April 4. At Bridgeton and Hazelwood, the 60-minute view retained earlier rain within an active warning; at Richmond Heights neither a rain cue nor an active flash flood warning covered the point. Its public bulletin was issued at 00:54Z after the shift; it did not describe the mechanism. At that reported coordinate the largest 15-minute accumulation in the desk-visible record was 0.126 in; the available trailing 1- and 3-hour totals ending 22:15Z were 0.41 and 0.67 in. One of nine nearby cells did cross 0.25 in. This was not merely a burst aging out at the point. All three rounded report points lie outside the ten verified gauge-drainage polygons, so the outlet measurements do not independently verify those streets. [Point-level rain and timing](impact/point-detail.json). More than nine tenths of the total 60-minute cue's highlighted area-time was outside a flash flood warning; this is not evidence that those locations did not flood. NCEI's final Storm Data also documents flooding in the metro that day, but county event records can share sources with preliminary LSRs and are not three additional point verifications. No other selected shift had an in-box flash flood LSR; on May 16 there were 59 other reports, whereas April 19, April 29 and May 3 had no in-box LSRs of any type. [Warning versions, report times and final Storm Data](impact/README.md) · [Minute-by-minute counts](evaluation/minutes.csv) · [Containing-cell and 3×3 check](impact/point-sensitivity.csv).

## What the stream gauges add

- **May 16: a small median hid a strong local rise.** Across nine approved gauges the median was 0.98 ft³/s/mi²; Maline Creek reached 78.85. Its basin received about 0.61 in in its strongest 15 minutes versus a six-hour total of 0.93 in from multisensor Pass 2. No additional Pass 2 rainfall was measured in that basin in the following six hours. The observed contrast is an outlet response, not confirmation of flooding at a road.
- **May 3: widespread response without a strong short-duration signal.** Only 0.18% of metro area-time was flagged even with one-hour memory. Yet the median measured increase was 42.73 ft³/s/mi²; roughly 0.78 in of six-hour precipitation fell in the median study basin, while basin-mean peak 15-minute radar depths ranged from 0.05 to 0.13 in. A rain-burst view cannot substitute for accumulated rain or stream traces. Additional rain fell in the following six hours.
- **The July 2022 matched-pair finding did not generalize automatically.** Only one gauge-basin/shift reached the unchanged two-inch input floor, leaving **no** pairs matched on size, storm depth, and peak burst. We did not lower the floor after seeing the results. Across all eligible locations within each shift, the rank association of modeled soil saturation with peak response was negative in each of the six shifts. That is *not* evidence that wet soils protect against flooding. Basin attributes, rain placement, hydrograph timing, and the selection of the same outlets differ from a comparison holding the rain equal. Relative modeled saturation orders the same basins similarly from shift to shift. [Soil fields](ground/README.md) · [Rain and following-six-hour exposures](rain/README.md) · [Per-shift ranks](evaluation/within-shift-ranks.csv).

**A direct rainfall-only comparison:** for each held-out shift train a fixed small regression on the other five shifts, using the six-hour radar sum and its largest 15-minute depth. Then repeat with pre-shift NWM saturation and static impervious cover added, using identical gauges. On 59 held-out predictions, mean absolute error on `log(1 + peak increase)` rose from **0.817 to 0.850** (0.814 to 0.847 if weighting shifts equally). Error rose on five of six shifts, though within-shift rank ordering improved slightly in five. Also withholding each target gauge from the training data increased error from **0.861 to 1.011** when adding ground information. Neither test measures lead time: the rain covariates cover the completed shift. There are only six weather windows in one metro and repeated, sometimes nested basins. This is an audit of one simple model, not a test of all possible hydrologic predictors. [Diagnostic rules](evaluation/rules.md) · [Held-out predictions](evaluation/held-shift-predictions.csv) · [Scores](evaluation/model-comparison.csv).

## Forecast-surplus and receipt-time checks

The six-hour HRRR-versus-FFG comparison is negative on **all 13,975 eligible cell-shifts**; 1,625 were masked, not negative. Verifying MRMS exceeded the nominal six-hour guidance in 65 cells, all on April 4. Only the April 4 preceding-cycle FFG archive object had a timestamp before shift start, and none of these six-hour-old snapshots satisfies the live dashboard's ≤3 h snapshot requirement. Forecast surplus here is a labeled historical reference, never a live-qualified desk signal. H9 remains visible in either condition. [Per-shift QPF/FFG and eligibility](forecast/README.md).

Separately, two live polls on December 10, 2026 captured the recorder's **actual** receipt of WPC numerical FFG and USGS samples across all ten stations. At the second check, even with five-minute sampling, the stations' latest available values were about 10–55 minutes old. Repeating the poll added no duplicate versions. This distinguishes observation/forecast valid time, source archive time, revisions, and first seen by this collector. It does not backfill 2025 desk receipt or constitute an unattended service. [Recorder, evidence and rerun instructions](receipt/README.md).

## Decision and next evaluation

Keep H9 and model surplus separate. Offer current and recent rainfall with a visible age; do not expire the antecedent view when the forecast is below FFG. Keep the 60-minute history available for interrogation, not as a latched alert. No desk interruption, public layer or recurring job was activated.

For the next evaluation, address the largest sampling limitation before fitting weights: on the 214 shifts with complete observations at Lambert, Spirit of St. Louis and St. Louis Downtown, 15 crossed the 0.40-in threshold at one or more airports; six of those did not cross it at Lambert. Use an area-based, outcomes-blind rainfall screen over the gauged basins and repeat it in a second metro. Compare six-hour depth and recent bursts, retain smaller observed responses, and collect actual receipt times during a prospective shadow period. Keep the cases needed to investigate a miss even when no report arrived in time. [Airport selection sensitivity](cohort/airport-coverage.json).

All entries under this directory are research artifacts. Run `python evaluation/workload.py`, `python evaluation/response.py`, and `python evaluation/figure.py` with NumPy, SciPy, GDAL/OGR and Matplotlib to regenerate the scoring outputs. [Browser reproduction and controls](desk/README.md). Each input directory contains frozen data, source receipts, and rebuild instructions.
