# Postfire rainfall references | Independent Bond Fire check
**18 December 2026 • Research; debris-flow outcomes only**

We obtained the published test workbook from Prescott & McGuire's [2026 repository](https://doi.org/10.5281/zenodo.20018915), with gauge-derived peak 15-minute intensities, basin parameters and observed debris-flow outcomes. This test is independent of the earlier H9 South Fork, Fish and El Dorado cases, and uses the existing Staley M1 reference without recalibration. The published paper describes gauge siting near the study basins; point measurements still need not equal basin-average intensity. The underlying M1 relationship is conditional on basin terrain, burn and soil predictors and is not a flash-flood warning threshold.

The original archive contains 96 test records. We exclude all ambiguous basin/day groups (different rainfall, outcomes or inputs for the same day; distinct storms cannot be isolated with the available date field), exact repeats, and previously examined fires. Retain 34 new Bond Fire basin/day records over 10 days and four basins. Six ambiguous Bond records remain excluded, all eight documented debris flows remain in the evaluation.

| Bond Fire | Observed debris flow | Observed no debris flow |
|---|---:|---:|
| Gauge 15-min intensity reaches M1 reference | 3 | 2 |
| Below reference | 5 | 24 |

The 15-minute reference misses five of eight observed debris-flow records. Two of 26 recorded non-debris-flow cases cross it. These are event/record counts, not independent samples, formal uncertainty bounds or real-time alert rates. No debris flow does not signify no flood. A daily summary cannot establish minute-level lead or the status of a gauge observation at the decision time.

For duration context alone, 397 held-out, paired 15/30-minute records representing 13 fires in the historical M1 study workbook are separately compared. These are the original study's evaluation data (not a new independent validation). Identical duplicates collapsed and conflicting day/basin groups excluded. Of 102 debris-flow records and 295 recorded non-debris-flow cases:

| Reference rule | Debris-flow records crossing | Non-debris-flow records crossing |
|---|---:|---:|
| 15 min | 83/102 | 115/295 |
| 30 min | 73/102 | 86/295 |
| Either | 85/102 | 116/295 |
| Both | 71/102 | 85/295 |

![Independent 15-minute comparison and historical duration tradeoff](postfire-review.png)

The Bond workbook does not independently validate 30-minute thresholds. Show both durations and their source/age separately. Observe only the published gauge maxima here; do not substitute a radar maximum or label a spectral recovery index as hydrologic recovery. The broader 2026 USGS release was identified via DOI metadata ([source record](datacite.json)); the ScienceBase files returned HTTP 403 in this environment, so no numerical result from that release is claimed. A future regional model test should verify numerical model versions, regional coefficients, original rainfall inputs and independent outcomes before considering an operational cue.

[New fire ledger including exclusions](external-ledger.csv) · [Historical duration ledger](historical-duration.csv) · [Publisher metadata](zenodo.json) · [Checksums](SHA256SUMS). Both workbooks and the original publisher ZIP are in the private evidence archive described in [the companion review](../upstream/README.md). `/usr/bin/python3 evaluate.py` parses the workbooks and generates the two tables; `/usr/bin/python3 plot.py` produces the figure. No live alerting or recalibration.
