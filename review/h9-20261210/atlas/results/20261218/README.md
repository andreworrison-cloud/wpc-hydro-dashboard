# Oregon Coast Range · 18 December 2026 | H9 retrospective

**Similar basin rainfall, different river response.** Both forecasts were wetter than NOAA MRMS MultiSensor Pass 2. The Wilson gained 9.44 ft³/s per mi² above baseline through 18Z, about 72% more than the Trask's 5.48. Both were already rising before 06Z. The Wilson's highest reading came at the cutoff, so this comparison does not resolve its crest.

## Basin rainfall (inches)

| Drainage | WPC 06–12Z | NDFD 06–12Z | Pass 2 06–12Z | WPC − Pass 2 | NDFD − Pass 2 | Pass 2 12–18Z |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Wilson near Tillamook | 1.062 | 0.941 | 0.690 | +0.372 | +0.252 | 0.011 |
| Trask above Cedar Creek | 0.995 | 0.917 | 0.657 | +0.338 | +0.260 | 0.031 |

[Frozen basin forecasts](https://github.com/andreworrison-cloud/wpc-hydro-dashboard/blob/220ab1b901a85830f9e2978bd3e89b5ce71621a1/review/h9-20261210/atlas/web/oregon.json): WPC 00Z, NDFD 01:30Z. Differences calculated before display rounding. NDFD was closer in both basins. The following six hours are context only. MRMS estimates can contain radar and gauge errors; these are upstream area means, not point measurements or the original nine-point screen.

## Provisional USGS discharge (ft³/s)

![The Wilson continued to rise to 4,050 at the 18Z cutoff; the Trask eased to 3,400 after 3,460 at 16Z.](response.png)

| Gauge · published area | 03–06Z median | 06Z | 12Z | 18Z | Highest 06–18Z | Gain over median | Largest 60 min gain |
| --- | ---: | ---: | ---: | ---: | --- | ---: | --- |
| [Wilson 14301500](https://waterdata.usgs.gov/monitoring-location/USGS-14301500/) · 161 mi² | 2,530 | 2,610 | 3,430 | 4,050 | 4,050 at 18Z (edge) | +1,520 | +240, 12–13Z (1.491 per mi²) |
| [Trask 14302480](https://waterdata.usgs.gov/monitoring-location/USGS-14302480/) · 156 mi² | 2,605 | 2,670 | 3,180 | 3,400 | 3,460 at 16Z | +855 | +160, 10:30–11:30Z (1.026 per mi²) |

Despite little additional rain, the Wilson gained another 620 ft³/s from 12 to 18Z. The Trask gained 280 by 16Z and eased by 60 over the last two hours. Both had wet antecedent conditions: SPoRT 0–10 cm relative soil moisture was 81.0% on the Wilson and 83.1% on the Trask at 00Z Dec 17, 30 hours before the window. The wetter Trask had the smaller normalized rise. Six-hour totals cannot isolate rainfall timing, earlier runoff, storage or routing. Earlier RFC guidance ended at 06Z and cannot establish in-window exceedance. No flood impact, warning lead, forecast skill or causal attribution is established here.

## Evidence checks

One unmodified [verifier](https://github.com/andreworrison-cloud/wpc-hydro-dashboard/blob/220ab1b901a85830f9e2978bd3e89b5ce71621a1/review/h9-20261210/atlas/verify_oregon.py) run after the 22:00Z gate, using [frozen methods](https://github.com/andreworrison-cloud/wpc-hydro-dashboard/blob/220ab1b901a85830f9e2978bd3e89b5ce71621a1/review/h9-20261210/atlas/METHODS.md). All times UTC, 18 December 2026. No missing periods or substitutions.

- [12Z GRIB](shift.grib2.gz.meta.json) and [18Z GRIB](following.grib2.gz.meta.json): requested → retrieved 22:35:08.994 → 22:35:15.640 and 22:35:16.577 → 22:35:18.314. Verified both six-hour Pass 2 products, GRIB2 discipline 209 / 6 / 39, mm, reference and valid endpoints, 7000 × 3500 geographic grid at 0.01°. Both frozen footprints had 100% valid weighted area in each period (minimum 90%); fractional cell weights with latitude correction.
- [USGS retrieval](flow.json.meta.json): 22:35:19.150 → 22:35:22.394. Matched both fixed site and series IDs, parameter 00060 and statistic 00011. Each had 12 baseline values [03Z,06Z) and 49 response values [06Z,18Z], no missing quarters, 45 exact one-hour pairs. **61 provisional, zero approved per gauge**, no qualifiers, including at both maxima. Values may change. Only the Wilson maximum falls in the final half hour. Archive requests, retrievals and modification times are not in-event receipts.
- [Verifier output](review.json) · [15-minute discharge](discharge.csv) · [Published checksums](SHA256SUMS). [Frozen checksums](frozen.sha256) are relative to the [atlas at 220ab1b](https://github.com/andreworrison-cloud/wpc-hydro-dashboard/tree/220ab1b901a85830f9e2978bd3e89b5ce71621a1/review/h9-20261210/atlas). All eight requested files matched their Git blobs, including the script and helpers. Oregon JSON matched the SHA-256 in assets.sha256. Five unrelated generated web assets (boundaries.json, cases.json, meta.json, native.png, soil.png) were absent at that revision and not used.
- [Original run checksums](run.sha256) apply inside the private project Drive archive **H9-Oregon-20261218-2235Z-evidence.zip** (2,578,239 bytes; SHA-256 `fbbf883355e60c10e24e78844a25c51a89de8bbd8aa0d902c9abc69f58a9a194`). Contains both original GRIBs, USGS response, metadata, review and verifier manifest.
