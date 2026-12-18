# Forecast precipitation surplus above RFC FFG: four numerical replays

**Research only.** Twelve future windows were compared at four simulated decision times, each using one guidance snapshot held fixed across its 1-, 3- and 6-hour forecast windows. These are forecasts from selected cycles, not assessments of whether flooding occurred.

| HRRR cycle (UTC) | WPC snapshot / RFC reference | Decision cutoff | Forecast windows begin | Positive eligible land cells (1/3/6 h) |
|---|---|---|---|---|
| Nov 21 21Z | Nov 21 22Z / 18Z | Nov 21 22:55 | Nov 21 23Z | 0 / 0 / 0 |
| Nov 22 09Z | Nov 22 10Z / 06Z | Nov 22 10:55 | Nov 22 11Z | 0 / 0 / 0 |
| Dec 5 05Z | Dec 5 06Z / 06Z | Dec 5 06:55 | Dec 5 07Z | 0 / 0 / 0 |
| Dec 10 14Z | Dec 10 15Z / 12Z | Dec 10 15:55 | Dec 10 16Z | 0 / 0 / 0 |

On Dec 5 the wettest eligible 6-hour forecast cell (31.56°N, 91.69°W, Louisiana) had **2.46 in forecast versus 4.13 in FFG, a 1.67 in deficit**. On Dec 10 a central Florida cell had **0.91 in versus 3.50 in** for 16–17Z. Forecast displacement and flooding below coarse guidance remain possible.

The Nov 21 23–05Z replay exposed a coastal artifact: six 3-km HRRR cells had apparent positive 6-hour surplus, up to +1.79 in. **All six were water per native HRRR LAND.** The area-mean comparison initially had four positive FFG cells; requiring an eligible land footprint removed those as well.

![Compared fields and Louisiana point](dec05/louisiana-paired-fields.png)

## Inputs and limits
- NOAA HRRR surface incremental hourly precipitation, validated against GRIB initialization, interval, units and grid. APCP is all-phase water equivalent: each wet hour must have categorical rain at one or both endpoints and neither endpoint can indicate snow, ice pellets or freezing rain. Unresolved wet hours are excluded. This screen cannot resolve between-hour phase changes and may exclude genuine short-lived rain. Native LAND=1 is required. Dry eligible land retains a zero QPF; missing and excluded cells remain missing.
- Original hourly WPC FFG GRIBs were recovered from the dashboard data branch. Each matches the SHA-256 and timestamps in the original publication manifest. WPC HTTP modification and actual dashboard retrieval precede each decision cutoff. HRRR archived object and index modification times also precede decision; these are evidence for availability, not original first-seen times. Guidance meets the 3-hour snapshot and 9-hour reference age limits at decision; it is held fixed over later windows.
- Lead comparison: sum complete hourly QPF on the ~3-km HRRR grid minus nearest same-duration native ~5-km RFC guidance, then convert mm to inches. Secondary comparison: area-mean eligible HRRR QPF on the native FFG grid, requiring >=99.999% eligible support of the contributing GDAL footprint. This does not refine the physical resolution of FFG.
- Independent ecCodes nearest-point lookup confirms the original hourly sums, same-duration FFG and signed differences for the highest eligible QPF point of each of the 12 windows to within 0.00015 inch of the rounded GDAL result. See each point-check.json. No observation/impact skill is implied.
- Each case folder has full per-window statistics, classified coverage and pre-/post-land-mask counts, paired point values, sources with byte ranges, SHA-256, and fetch times. The PNG maps include state outlines.

## Reproduction
From this folder, run **python3 audit_surplus.py --case dec05** (substitute dec10, nov21, nov22 as applicable); then **python3 verify_points.py dec10 dec05 nov21 nov22** and **python3 make_wet_case_panel.py**. These create review/ and audit-cache/. The included case folders are copies of this run's review outputs. Requirements: Python 3, GDAL Python bindings, numpy, pyproj, matplotlib and ecCodes (independent verification only). The numerical program ran with system GDAL 3.10.3; the point check used ecCodes 2.50.0. The original WPC GRIB archive may eventually become inaccessible due to data-branch retention; SHA-256 alone cannot reconstruct files.

Next: evaluate inland flash-flood cases selected before looking at model surplus, alongside heavy-rain non-events and misses. Compare with MRMS and independent observations, separate storm displacement from FFG mismatch and eligibility exclusions, and retain the unclassified coverage in map legends.
