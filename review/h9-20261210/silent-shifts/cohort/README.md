# Selection before comparing stream response

Six airport-wet shifts were frozen without reading 2025 streamflow values, warnings or impact records. The original three-column [manifest](shifts.csv) has SHA-256 `ea06be67ddb3aa9be1000d6e49ff7d73bc83de92bfe373144d97d56c43140a03`. A shift is defined on exact UTC hours; the screening precipitation at Lambert comes from six hourly METAR totals over the window displaced nine minutes earlier.

| Six-hour shift start UTC | Lambert lower-bound rainfall (in) |
|---|---:|
| 2 April 2025 18Z | 0.96 |
| 4 April 2025 18Z | 2.11 |
| 19 April 2025 06Z | 0.91 |
| 29 April 2025 06Z | 0.52 |
| 3 May 2025 18Z | 0.41 |
| 16 May 2025 18Z | 0.63 |

The [protocol](protocol.md) uses the April–June calendar, 0.40-in floor, metadata spanning ≥8 previous study gauges (10/10 for every retained shift), ≥48 h between starts, and a cap of six. Of all 364 shifts, 9 had incomplete Lambert records and 342 fell below the rainfall floor. Of the remaining 13, six were selected, six fell inside the spacing rule and one occurred after enrollment had closed. No slots were backfilled. See the [full screening ledger](screen.csv), [frozen evidence hashes](freeze.json), and [source URLs](source-receipts.json). Differences in precip placement and shifts within a single long-lived storm limit generalization.

**What one airport omits.** After freezing the cohort, we checked KSUS (Spirit of St. Louis) and KCPS (St. Louis Downtown) using the same 0.40-inch floor, six complete quality-checked routine METARs, and each station's own regular minute stamp (:54 and :53). Among the **214** shifts with complete values at all three sites, **15** crossed the floor at one or more airports. Lambert crossed it in nine; the other six had wet accumulations at one or both neighboring sites but were below the threshold at Lambert. This is a point-gauge sampling limitation, not evidence of a missed flood. The denominator is smaller than 364 because missing or suspect comparator observations are never coded dry. Of 348 common KSTL/KSUS shifts, 8 were wet at both and 6 wet only at KSUS; of 218 common KSTL/KCPS shifts, 7 were wet at both and 3 wet only at KCPS. See [all shifts](airport-comparison.csv) and [counts](airport-coverage.json). A future tranche could fix a multi-airport or basin-areal screen before reading outcomes; this diagnostic did not change any trial member.

Re-run offline: `python select_shifts.py` and `python airport_coverage.py`. The compact frozen METAR values retain the hourly raw P group and quality flags. [USGS series metadata](gauge-series-metadata.csv) contains no observed flow values. For source extraction supply `--cache <raw-cache-dir>` (add `--refetch` on the selector or `--fetch` on the airport diagnostic); the live USGS series end dates change routinely, so byte-identical replication uses the frozen metadata. [IEM's ASOS field and report-type documentation](https://mesonet.agron.iastate.edu/request/download.phtml) describes routine vs special reports and the distinction between trace and missing.
