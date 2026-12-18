# Forecast rainfall surplus | Duration-matched wet-weather stress test
**18 December 2026 • Retrospective, no certified real-time FFG receipt**

The signed forecast difference stays useful as a separate numerical diagnostic. Negative values must never hide H9. The five selected historical shifts are the wettest three by median upstream rain from the earlier 16-window transfer set and the wettest original window from each additional terrain region, without selecting by observed stream response. [Frozen windows](frozen.json) · [Map comparison](surplus-review.png) · [All spatial window counts](window-scores.csv) · [Basin values](basin-scores.csv)

For each shift, one HRRR cycle initialized three hours before shift start supplies six successive hourly precipitation increments. Freeze the latest archived nominal FFG snapshot strictly before the start (in this sample, six hours old). Compute each one-hour, each rolling three-hour and the full six-hour difference on the native 0.01-degree MRMS verification grid. No future guidance is substituted. Numeric HRRR/FFG fields use nearest-cell sampling to avoid manufacturing fine detail; restrict to HRRR land, valid FFG and MRMS, and apply precipitation-phase flags at hourly endpoints (not a full-hour liquid proof). Compare radar-only 15-minute accumulations to guidance for one/three/six hours; six-hour gauge-corrected multi-sensor Pass 2 additionally provides a second retrospective reference.

| Duration | Windows | Common cell-windows | Forecast above guidance | Radar above guidance | Overlap |
|---|---:|---:|---:|---:|---:|
| 1h | 30 | 192,803 | 123 | 484 | 0 |
| 3h | 20 | 109,816 | 8 | 1,205 | 0 |
| 6h | 5 | 23,400 | 0 | 250 | 0 |

Six-hour Pass 2 identifies 415 cells with observed surplus, none shared with a positive forecast. Counts are cell-windows across the selected basin bounding boxes, not independent storms, national coverage, or forecast probability. Check the common-support fields rather than comparing unmasked domains.

![Signed forecast and verifying observed difference for two illustrative windows](surplus-review.png)

The July 17 Kansas City six-hour case accounts for 381 of the Pass 2 positive cells. Little Bull Creek: 1.676″ forecast, 4.406″ guidance, signed surplus −2.729″, 3.375″ Pass 2 (basin mean). Its observed rise was 584 ft³/s per mi² in the earlier [approved USGS analysis](../transfer/README.md#kansas-city--july-17-2025). An observed basin mean below FFG does not exclude local exceedance or flooding. Baltimore's 22–23Z one-hour window had 12 positive forecast cells, 208 observed positives and no overlap, while the subsequent window had 111 forecast positive cells and no radar positives. Inspect displacement and duration alongside the signed magnitude.

All five HRRR archive last-modified times precede shift start; however all five archived FFG objects were modified after their evaluation windows. Nominal FFG cycle does not establish what was actually available at the initial cutoff. This is a stress test of product arithmetic against archived values; do not estimate prospective skill, latency or warning lead from these counts. An operational trial must save first receipts and actual guidance used before making decisions.

## Reproduce

Extract the private evidence archive documented in [the companion review](../upstream/README.md) and the earlier transfer archive. Run system Python with GDAL, NumPy, pyproj, Pillow; `fetch.py` validates the cached HRRR ranges and FFG bytes against archived source metadata. `analyze.py` recomputes all five fields and CSVs, `plot.py` the figure. The per-shift JSON files preserve exact index entries, source URLs, ranges, parent hashes, object clocks and selected FFG time. [Output checksums](SHA256SUMS).

Next: validate actual in-slot availability of FFG before geographic verification, and compare HRRR against another forecast on identical common support. Preserve signed values and the separate H9 ground/context display even when forecasts miss the rain.
