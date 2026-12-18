# H9 | Blue Ridge and west-central Florida
**18 December 2026 • Retrospective research**

Extend the earlier four-metro model to two independent terrain regimes without fitting on their responses. Continue to show individual ground and rainfall ingredients; an improvement in estimated response size is not sufficient evidence for a geographic susceptibility rank.

[All scores](scores.csv) · [Extra wet-window results](extra-scores.csv) · [Regional figure](upstream-review.png) · [Forecast surplus](../surplus-windows/README.md) · [Independent postfire study](../postfire-inventory/README.md)

## Transfer to different terrain

Seventy candidate USGS sites led to 34 retained, nonoverlapping drainages (12 Blue Ridge, 22 west-central Florida). The original airport screen selected four six-hour windows per region. Of 136 possible basin-window observations, 135 met approved discharge completeness criteria; 57 had maxima in the boundary portion of the response window. Three additional records had insufficient common soil saturation coverage. The primary comparison used 75 observations (31 / 44 by region); 25 had six-hour basin-average MRMS Pass 2 rain ≥0.20 inches. No conditioning on response size. All had complete common rain coverage.

| Inputs | All 75: magnitude error | Wet 25: magnitude error | Wet median Spearman | Wet largest-response basin first |
|---|---:|---:|---:|---:|
| Six-hour radar depth + 15-min burst | 0.851 | 1.179 | 0.453 | 2/4 |
| + earlier NWM saturation + imperviousness | 0.519 | 0.861 | 0.319 | 1/4 |
| + mean slope | 0.547 | 0.886 | 0.319 | 1/4 |
| Ground model + preceding six-hour rain | 0.400 | 0.694 | 0.219 | 1/4 |
| Ground model + preceding rain + peak hourly depth | 0.399 | 0.685 | 0.319 | 1/4 |

Error is mean absolute error of log(1 + nonnegative peak discharge rise per mi²). The last model reduces the all-sample error 53.1% and wet error 41.9% relative to the rainfall baseline; it does not improve wet-basin order. The set of rankable windows is seven (four wet). Slope alone did not improve magnitude here. These are retrospective associations; the completed rain can extend beyond the stream peak. The model uses the earlier four-region sample with fixed ridge penalty (5) and removes training windows within 72 hours of each test region's windows. No new coefficients tuned to these test results.

The six rainfall-matched pairs (maximum 25% difference in six-hour rain, burst and peak 1h depth; preceding six-hour difference ≤0.25 in; area ratio ≤2) yielded only three pairs usable on both sides. Retain the full [pair ledger](matched.csv). This is too small to support universal ground weights.

## Upstream-rain selection

The airport is a practical search tool but a weak proxy for actual basin rainfall. We screened **all 35 remaining nonoverlapping airport-qualified opportunities**, independent of their discharge, using basin-averaged six-hour Pass 2. Complete rain coverage was obtained in all windows. One highest median-rain window per region was frozen before fetching additional stream response. An airport-based candidate pool still misses storms that never wet the airport.

| Frozen window (UTC) | Airport rank / pool | Airport rain | Median / maximum basin rain | Wet basins | Common interior response sample |
|---|---:|---:|---:|---:|---:|
| Blue Ridge May 17 2025 06–12Z | 25/26 | 0.28″ | 0.632 / 1.099″ | 12/12 | 7 |
| West-central FL July 14 2025 18–00Z | 7/17 | 1.27″ | 0.915 / 3.200″ | 22/22 | 5 |

All 34 additional discharge series met approval and completeness rules; 21 maxima lie at a response-window edge, and one more lacks common soil coverage. The same unchanged model and input variants are evaluated on the remaining 12. Rain-only error 1.090 → 0.700 with ground, prior rain and hourly peak in the Blue Ridge; 2.888 → 2.010 in Florida. No tested model selects the largest-response basin first in either shift. Rain-only vs final model Spearman: −0.071 → −0.036 (Blue Ridge); 0.600 → 0.600 (Florida). These small groups are a stress test, not a population estimate. No sample without a documented impact is labeled flood-negative.

[All remaining opportunity scores](upstream-summary.csv) · [All basin rain estimates](upstream-opportunities.csv) · [Frozen extra shifts](extra-events.json) · [USGS response and exclusions](extra-responses.csv) · [Per-basin estimates](extra-predictions.csv)

## Reproduce

Follow [the earlier transfer methods](../transfer/METHODS.md) for numerical products, drainage and response definitions, and the prior training archive. The earlier NWM soil indicator is 0–40 cm saturation; do not substitute SPoRT RSM as if they were identical. Sources include USGS, MRMS, USGS/MRLC annual NLCD, NWM, and USGS terrain. All times UTC. Approved historical discharge is not a record of when a WPC decision maker received it.

Use the earlier transfer evidence archive under transfer/, and the additional evidence archive described below, extracted at the parent review directory (one directory above this one). Archive contains native cropped arrays and parent hashes/metadata, not entire CONUS MRMS or NWM grids. Recover original parent grids separately if needed. Source acquisition scripts record the source queries; archived timestamps do not create prospective receipts.

Run from this directory with system Python, GDAL, NumPy, SciPy, pyproj, and Pillow:

```sh
/usr/bin/python3 screen.py
/usr/bin/python3 drainages.py --freeze
/usr/bin/python3 land.py
/usr/bin/python3 metrics.py
/usr/bin/python3 prior.py
/usr/bin/python3 candidate_pool.py
/usr/bin/python3 upstream_screen.py
/usr/bin/python3 test_transfer.py
/usr/bin/python3 extra_evaluate.py
/usr/bin/python3 plot.py
sha256sum -c SHA256SUMS
```

See [archived input hashes](evidence.sha256). All conclusions are research only; no national score or alerts.

Private WPC project evidence: **H9-National-Extension-Evidence-20261218.zip** (67,559,408 bytes; SHA-256 `cb6d91625635d27bd06318d90b1bb9b179f760c8af578e067a53b44636c310c7`). Google Drive confirmed the uploaded size and checksum. Contains 1,008 source/crop files with manifest. Extract into a clean copy of the review's root directory and run `sha256sum -c EVIDENCE-SHA256SUMS` before replay.

Verification: a fresh archive extraction (with the earlier transfer inputs available) passed every input checksum. With outbound socket connections disabled, all fifteen replay commands succeeded. The 35 compared CSV, JSON and PNG files were byte-identical, including frozen configuration and source manifests. GDAL issued a flattening warning during projection handling; the numerical outputs matched the original run.
