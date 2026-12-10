# Charlotte · Six-hour forecast rainfall surplus

This is the HRRR water-equivalent precipitation forecast minus equal-duration nominal RFC flash flood guidance, in inches, subject to the phase, land and valid-value checks below. It is not a flood probability. These research fields are not allowed to mask antecedent context; a negative forecast field, uncertain phase, or uncertified guidance time does not clear an area of susceptibility. Only positively identified source-era fields are plotted. The comparison shows pre-shift model forecasts but **does not claim actual FFG desk receipt**.

### What the six shifts showed

All **23,165 eligible cell-shifts** (of 25,350) had negative forecast rainfall surplus. The other 2,185 were masked and should not be read as negative. Raw total water-equivalent HRRR precipitation also remained below nominal guidance everywhere before phase screening. None of the 23,165 comparable verifying six-hour MRMS cells exceeded the same guidance. These are related spatial samples, not 23,165 independent events. None of the four nominal cycles in the previous 24 hours at any shift start (24 files checked) had a current IEM archive modification time before that shift. All selected snapshots were six hours old, outside the live snapshot-age policy. No original operational FFG value or desk receipt is inferred from the lack of pre-shift archival evidence.

| Shift start (UTC) | Signed field valid / 4,225 | KCLT raw HRRR (in) | KCLT six-hour FFG (in) | Signed surplus (in) | Six-hour MRMS at KCLT (in) |
|---|---:|---:|---:|---:|---:|
| 04-07 12Z | 4,199 | 1.37 | 3.70 | -2.33 | 0.95 |
| 04-10 18Z | 3,985 | 0.20 | 3.39 | -3.18 | 0.39 |
| 05-02 18Z | 4,199 | 0.00 | 4.84 | -4.84 | 0.00 |
| 05-09 00Z | 4,043 | 0.81 | 3.78 | -2.97 | 1.15 |
| 05-11 06Z | 2,618 | 0.17 | 3.39 | -3.21 | 0.20 |
| 05-13 12Z | 4,121 | 0.05 | 3.11 | -3.06 | 0.06 |

The verify-only airport sample was dry on May 2 although rain over one or more gauged drainages qualified the shift. All 24 independently decoded HRRR QPF and FFG point pairs agreed with GDAL to within 0.00001 in. Some basin signed fields have 0% valid coverage: use the separate [basin coverage table](basin_forecast.csv), not an unqualified basin-wide negative.

### Matching and source clocks

Use exactly the six shifts in the [frozen input-only manifest](../cohort/shifts.csv). Choose the HRRR run initialized three hours before each shift, retrieve original NOAA surface GRIB2 messages and byte-index entries, and sum six adjacent one-hour accumulations (leads +4 through +9 inclusive). All required product and index timestamps must precede the shift start. Select the latest archived IEM numerical FFG snapshot whose nominal time is **strictly earlier than shift start** (including previous dates). Select the single numerical guidance band with an embedded six-hour duration. Verify the internal reference and valid time, and evaluate earlier archive-file timestamps separately. These times do not prove publication to any specific forecaster or represent a forecast of changing guidance throughout the shift. The live dashboard and this historical comparison use different temporal admissibility: published live snapshot policy has a three-hour age limit.

### Spatial support and masking

The main numerical grid uses 65 × 65 native MRMS 0.01° cell centers, exactly the workload box −81.15 to −80.50°, 34.90 to 35.55°. Look up the containing HRRR (~3 km) and RFC FFG (~5 km) cell for each center. There is no added forecast detail at radar resolution. Preserve total QPF, nominal FFG, signed surplus and masks independently. For a nonzero precipitation hour, require HRRR categorical rain at one or both of the hourly endpoints, and no missing, frozen or mixed-phase indication at either. Require model land and finite, positive RFC FFG. The screen cannot establish continuously liquid precipitation between snapshots. The 6-hour Pass 2 QPE ending at the shift end is **retrospective verification only**. Positive-cell counts are spatially correlated; they are not independent flood events. The [airport point](https://mesonet.agron.iastate.edu/sites/site.php?network=NC_ASOS&station=CLT) is the KCLT ASOS location (35.22255°N, 80.95431°W), held fixed before forecast retrieval, and does not determine shift selection.

### Rebuild and inspect

`replay.py --cache DIR` (Python GDAL/OGR, NumPy, pyproj, outbound access) checks the manifest hash and fetches the exact byte-indexed source fields before building [per-shift metrics](summary.csv), [source receipts](sources.json) and `fields/*.npz`. `verify_points.py --cache DIR` (ecCodes) confirms native forecast and FFG values independently of GDAL at KCLT and three fixed display points for every shift. `lookback.py` compares archive modification times for the four nominal cycles (6–24h) preceding each frozen shift. `basin_forecast.py` builds numeric [drainage means](basin_forecast.csv) on the same 40×40 fractional areal weights used for rainfall, and `summarize.py` combines the source clocks and data coverage into [trial totals](totals.json). Creek-level signed means are calculated on eligible area only and should always be read alongside coverage; the post-shift comparative area percentages both divide by whole basin area so they cannot be mistaken for eligibility rates.
