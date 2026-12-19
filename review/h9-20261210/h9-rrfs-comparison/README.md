# H9 | RRFS versus HRRR rainfall forcing

**19 December 2026 research extension.** Two paired archived 2026 flash-flood cases demonstrate why model agreement, short-duration forcing and OBS must remain separate from landscape susceptibility. This is a signed, retrospective forecast-minus-nominal-FFG comparison, not validation of operational warnings.

![Six-hour common-support forecasts and verification](forecast-comparison.jpg)

## Frozen sample and data coverage

All five original [2026 desk windows](../h9-desk-v2/forecast-forward-frozen.json) retained. No replacement events or cycles selected. Both forecasts initialized exactly 3 hours before each start, f004–f009. RRFS numerical hourly surface data recovered from the NOAA RRFS operational AWS bucket (August/September cases predate production implementation). Index, range response and GRIB field checks preserved. The other three cases are unavailable for this specific method.

| Case (UTC) | Common-cycle RRFS | Disposition |
|---|---|---|
| Cincinnati Jul 17 18–00Z | 15Z | Hourly index 404; both checked buckets/prefixes provide no July listing |
| Pittsburgh Sep 4 00–06Z | Sep 3 21Z | complete |
| Zion Aug 31 18–00Z | 15Z | complete |
| Cincinnati Jul 10 18–00Z | 15Z | Hourly index 404; same gap in listings |
| Tucson Aug 31 16–22Z | 13Z | Hourly index 404; available subhourly f003/f009 indexes have cumulative APCP/phase but no model LAND field. No alternate cycle, land-mask substitution or mixing with hourly series |

[Retrieval status](fetch-status.json), [bounded inventory probes](gap-probes.json), [source metadata](rrfs-source-metadata.json).

## What the comparison shows

Count positive signed surplus cells in 0.01° common-support MRMS crops, with equal native-cell weight for map counts/errors. 1h and 3h durations use retrospective radar-only quarters; six-hour observations are shown against both radar and multisensor Pass 2 separately. Cell-windows overlap and are not independent trials or counts of actual floods.

| Case / duration | Common cells or cell-windows | HRRR positives | RRFS positives | Observed positives | RRFS overlap | HRRR / RRFS QPF MAE (in) |
|---|---:|---:|---:|---:|---:|---:|
| Pittsburgh 1h | 62,802 | 0 | 241 | 103 | 0 | .164 / .133 |
| Pittsburgh 3h | 41,799 | 0 | 69 | 62 | 0 | .235 / .192 |
| Pittsburgh 6h radar | 10,342 | 0 | 0 | 2 | 0 | .380 / .364 |
| Pittsburgh 6h Pass 2 | 10,342 | 0 | 0 | 0 | 0 | .351 / .351 |
| Zion 1h | 87,496 | 0 | 1,351 | 71 | 0 | .059 / .127 |
| Zion 3h | 56,631 | 0 | 3,136 | 123 | 17 | .130 / .354 |
| Zion 6h radar | 13,801 | 0 | 1,220 | 35 | 11 | .220 / .525 |
| Zion 6h Pass 2 | 13,801 | 0 | 1,220 | 65 | 52 | .222 / .509 |

HRRR has zero positive overlaps in all rows; the either-model union equals RRFS and the both-model intersection is empty for these cases. At Zion, RRFS overlaps 52 of 65 six-hour Pass 2 positives, while marking 1,168 other cells positive that Pass 2 does not. Its footprint is 18.8 times the Pass 2 footprint. These are nominal guidance comparisons, not flood hits or false alarms. RRFS has larger Zion errors over all periods; at Pittsburgh, shorter-duration MAE decreases on common map support, yet the eight basin means compared with six-hour Pass 2 do worse (mean absolute basin error .312 vs .178 in HRRR). All eight have ≥90% weighted common support and negative signed surplus for both forecasts. Zion has no eligible 5–200 mi² basin cohort in the frozen selection (map-only comparison).

[Per-window common support](window-comparison.csv) · [Basin means](basin-comparison.csv) · [Summary](summary.csv).

## The timing lesson at Springdale

![Hourly precipitation timing at the Springdale report coordinate](springdale-timing.png)

At the rounded later report coordinate 37.19° N, 113.00° W, the six-hour model amounts were 0.079 in HRRR, 2.911 in RRFS; Pass 2 was 0.878 in, nominal FFG 1.375 in. RRFS identifies this part of the region, but modeled zero precipitation 19–20Z (radar 0.638 in; HRRR 0.003 in), then 1.626 in 21–22Z and 1.198 in 22–23Z. The reported flooding occurred at about 19:30Z. RRFS largest hourly forecast was two hours later than the largest radar hour; it was not a timely forecast of the burst. The earlier [USGS gauge and flood-state evidence](../h9-forward/README.md#direct-gauge-evidence) confirms the North Fork reached 5,920 cfs/15.09 ft at 20Z, with provisional point-gauge 15-minute peak 0.63 in ending 19:30Z. Gauge observations and rounded report coordinates are distinct locations. The six-hour mean/aggregate should never be interpreted as proof of lead or timing. [Hourly series](springdale-hourly.csv) · [Event-matched report point review](report-point-review.csv), including duplicate report documents at the same location and intervals ending after reports.

## Reproducibility and clocks

Restore the two [private input archives](input-archives.json) as sibling directories desk and forward. Both archive SHA-256s and their internal forecast-source-sha256.txt / evidence.sha256 manifests passed before analysis. Restore new RRFS evidence with relative paths preserved; validate new-input-sha256.txt. Helpers are copies of pinned atlas files; numerical sampling matches previous desk logic. Run system Python with NumPy, GDAL, pyproj, Matplotlib: compare.py, make_summary.py, figure.py, timing.py. fetch_rrfs.py and probe_gaps.py document the original network acquisition; do not overwrite frozen failures to rerun a result. The two raw NPZs carry masked six-hour native MRMS-grid fields in inches for independent inspection. All original HRRR support and radar-positive/forecast-positive counts were reproduced for the 22 windows before intersecting RRFS coverage.

For each model verify the exact init/end, GRIB one-hour accumulation start and duration, mm water-equivalent units, phase flags and land fields. Sample each native grid at MRMS centers, not display colors or interpolated fine-scale model detail. Wet increments require liquid flag at one/both hourly endpoints and zero frozen/mixed categories at both; this cannot prove liquid precipitation throughout each hour. Dry increments follow the preexisting desk mask. Both model-land/phase masks intersect finite same-duration FFG and the appropriate observation support; later QPE only enters verification. Common basin values use 80× subcell fractional footprints with latitude correction and ≥90% covered area. Forecast errors are arithmetic against estimates, not gauge ground truth.

[Clocks](clocks.csv): both models' latest required archive object times precede their shift starts (Pittsburgh HRRR 22:19:48Z / RRFS 22:32:26Z; Zion 16:10:36Z / 16:34:06Z). Original IEM nominal FFG reference was six hours before each shift, but both FFG archive files were modified after the shifts. Current retrieval and archive-modification times establish neither original workstation receipt nor historical forecast-skill or warning lead. No threshold calibration on these two cases.

## Next review

Keep the signed HRRR and RRFS fields as separate deterministic alternatives; any-model/both-model indicator is a diagnostic, not a probability. Compare 1h/3h windows and short-duration observed rainfall beside the 6h surplus. Preserve the ground map when all model differences are negative. Next use independently frozen new operational-era cases and actual numerical FFG receipt times, then evaluate timing/displacement and workload before any display promotion. No operational changes, alerts, schedulers, or live collection.

**New private evidence archive:** [H9-RRFS-HRRR-Evidence-20261219.zip](https://drive.google.com/file/d/1zWaW-6YFa9gMu_Ciw92pac6WO8CmSZ__/view?usp=drivesdk) — 4,703,063 bytes, Drive-verified SHA-256 `4a3e4708d1930da89d7e5250adeb449861fa6507891884849977196a0e3f6a5c`. Includes exact downloaded range bytes, indexes, timestamps, source hashes, original numerical crops/derived results for these new comparisons, scripts and report snapshot before this link. Earlier HRRR, FFG and observed crops remain in the two separately hashed input archives.
