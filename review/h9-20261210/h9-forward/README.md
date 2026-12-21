# H9 | Forward-year geographic transfer, December 18, 2026

**Research result:** the frozen 2025 fitted susceptibility candidates do not warrant a single national ranking. Four independently documented 2026 flood periods and one calendar comparison add 19 eligible distinct drainages (3 small and 16 larger). Approved-only comparison reaches at most two simultaneous basins, so there is **no approved-only rank-performance estimate**. A distinct approved-plus-provisional sensitivity suggests keeping 15/30-minute rainfall visible alongside 1/3-hour accumulation; static and antecedent terms remain separate context. No alerts, dashboard, or production workflows are changed.

[Five case rainfall maps](independent-rain.jpg) · [Zion hydrograph](zion-hydrograph.jpg) · [Frozen cases](cases.json) · [Protocol](protocol.json) · [Basin inventory](inventory.json) · [Provisional rank summary](provisional-summary.csv) · [Gauge comparison](gauge-comparison.csv).

## Design and evidence

The original 2025 model is fit without any 2026 rows: original 2025 large-basin training decision table, fixed ridge penalty 0.15, fixed transforms and candidate sets, no refitting or coefficient selection on 2026. See [frozen coefficients and training hash](frozen-model.json). Retrospective, forward-year geographic transfer is not a live receipt or prospective forecast. Case selection was based on publicly documented flooding before querying results; the July 10 comparison is one week before the Cincinnati event (no assumption of a negative label). Zion remains in the event list although no active gauge met our 0.5–200 mi² rule; Tucson was added after that metadata constraint, with the initial frozen inputs and extension rationale retained.

| Frozen six-hour UTC window | Eligible basin inventory | Evaluation LSRs (flood or flash flood) | Original FF warnings overlapping window/domain |
|---|---:|---:|---:|
| Cincinnati Jul 17 18–00Z | 3 small + 6 larger | 27 | 3 |
| Pittsburgh Sep 4 00–06Z | 8 larger | 7 | 5 |
| Zion Aug 31 18–00Z | 0 | 4 | 4 |
| Cincinnati Jul 10 18–00Z | same 9 | 0 | 0 |
| Tucson Aug 31 16–22Z | 2 larger | 2 | 1 |

The NLDI geometry screen includes an area-agreement and full-domain guard, plus within-cohort overlap rejection; cross-cohort nests are recorded. Static coverage was available at every selected basin: 2024 NLCD 30 m fractional imperviousness (nonwater land), 1 km MERIT slope from NLDAS-3 static inputs (not dynamic NLDAS3 output), and NWM top soil saturation at start minus two hours from the archived generation. Tucson's two steep, minimally impervious monitored basins are descriptive only, not ranked. Cincinnati reports were concentrated away from the selected basins; Pittsburgh had six report points directly within selected polygons (evaluation and context combined). A polygon intersection does not prove a gauge's response or that all reports represent separate floods.

All 180 quarter-hour MRMS radar-only crops and ten six-hour multisensor Pass 2 crops were recovered, including one recorded Tucson retry; the original MRMS parent hashes, native transform, valid time and archive Last-Modified are retained. Prior six-hour Pass 2 and trailing 15/30/60/180-minute radar features obey archive modification/valid-time guards, with 90% weighted basin support. The evaluation has 72 five-minute endpoints per six-hour shift; three-hour warm-up is input only. Endpoints are (start, end], report windows [start, end). Stream response is max nonnegative increase in 30 or 60 minutes divided by drainage area, with observation gaps guarded. Archive clocks are proxies; these are not original dashboard or workstation receipt times. The later six-hour Pass 2 maps are verification only. NWM generation time, not actual access at that historical moment, is the input gate. Input archives may have been revised. 2024 land cover was retrieved in its current archive version.

## Ranking results

Approved-only: 0 common rankable slots in both horizons at either scale (at most two contemporaneous fully supported basins in every cohort). For provisional sensitivity we allow explicitly Approved or Provisional discharge with otherwise valid values, and retain the approved-only results independently. For each metric, compute within-slot Spearman rank; common support includes all candidates, ≥3 basins, nonconstant scores and nonconstant positive response. Median of each shift's median is shown; repeated five-minute slots are dependent and are not independent storms. Top-match counts require unique maxima for every candidate and outcome.

| Larger basins, documented periods, provisional included | 30m response (75 common slots, 2 shifts) | 60m response (79 common slots, 2 shifts) |
|---|---:|---:|
| Raw 15m QPE | 0.507 | 0.489 |
| Raw 30m QPE | 0.545 | 0.520 |
| Raw 60m QPE | 0.404 | 0.366 |
| Raw 180m QPE | 0.409 | 0.406 |
| Frozen fitted rainfall only | 0.337 | 0.341 |
| Rain + prior | 0.243 | 0.225 |
| Rain + prior + ground | 0.021 | 0.061 |
| Rain + prior + ground + interactions | 0.030 | 0.072 |

For 30m response, 180m rain had 43/75 unique top matches versus 35/75 for 30m rain; for 60m response, 48/79 versus 39/79. Different metrics favor different durations. Three small basins in Cincinnati yield just 16 and 17 common slots respectively (one shift); 15-minute rain ranks 0.933 and 0.866; 180-minute rain identifies the top response in 16/16 and 17/17. No general small-basin conclusion. The calendar comparison gives no common rankable slots because inputs/outcomes are constant or coverage insufficient. No false-alarm rate from this. Tucson cannot satisfy the 3-basin minimum, independent of record approval.

## Direct gauge evidence

Matched exact 15m interval totals from USGS decumulated precipitation series at regular 5 or 15-minute cadence (all provisional; no invalid qualifiers and exact interval support), compared with native radar-only pixel at station coordinates. Aggregated only matching intervals, not basin means.

| Gauge | Matched intervals | Gauge accumulation | Radar accumulation | Gauge / radar max 15m |
|---|---:|---:|---:|---:|
| Pittsburgh 03085734 | 24 | 0.67 in | 0.98 in | 0.35 / 0.52 in |
| Tucson 09484000 | 24 | 0.49 in | 0.47 in | 0.13 / 0.13 in |
| Zion 09405500 | 24 | 1.12 in | 0.65 in | 0.63 / 0.33 in |

Routine hourly ASOS at Tucson and St. George, Utah, matched within 10 min of quarter end, is supplementary point context: each had five usable pairs after missing/trace/matching guards. Tucson 0.44 in vs 0.51, SGU 0 vs 0.008. Cincinnati/Pittsburgh ASOS retrieval was rate-limited and not substituted; July USGS precip query returned zero rows. The API metadata does not imply earlier rainfall data cannot exist elsewhere. Do not convert point discrepancy to basin scaling or treat provisional gauges as final.

Zion's North Fork gauge 09405500, 344 mi² (outside predefined ranking), had later-approved discharge 5,920 ft³/s and stage 15.09 ft, both at 20:00Z on Aug 31; NWS statement 20:01Z documents flood. Local provisional rain peaked at 0.63 inches in 15 minutes ending 19:30Z; ~2.52 in/hr equivalent intensity, not an hour-long amount. From 17:00Z discharge 34.3 ft³/s and stage 7.10 ft; sharp rise coincided with the intense local burst. This does not establish causation from that one pixel, recurrence, operational warning lead or a threshold. Direct observations are preserved through 06Z next day in separate files.

## Recommendation

Keep geographically focused H9 research as independent ingredients: short-duration rainfall, continuous accumulation, antecedent moisture and FFG context, terrain and imperviousness, and independently verified postfire context. Prioritize small and steep catchments with additional trusted gauge networks, direct stage evidence and non-event comparisons. Reevaluate frozen models after approved discharge updates; treat any updated models as a new research candidate with new blind validation. Continue independent forecast-surplus evaluation as a separate forecast forcing product. Do not fit thresholds, issue alerts, claim real-time detection/lead skill, or trigger deployment from these results.

## Reproduction and preservation

Use the scripts alongside existing research modules in this repository (Python GDAL/NumPy/SciPy/Matplotlib, h5py for terrain). Run inventory, acquire radar/soil/obs, ffw, ground (region requests failed; use ground_basins), slopes, static, forward_eval, gauge_compare, figures. Source metadata and cropped numerical evidence are in the [compact Drive evidence archive](archive.json). Full slot-level data and actual public/source values are preserved there, with SHA256 manifests; branch tables are intentionally limited in size. Empty approved summary and ranks mean no eligible common comparisons, not zero skill. No dashboard or cron changes.
