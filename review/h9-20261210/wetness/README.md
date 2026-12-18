# H9 input review | 10 December 2026, 00 UTC

How differently can shallow wetness, its recent change, deep wetness, and terrain characterize the same watershed? This review samples four named USGS Watershed Boundary Dataset HUC8 polygons. It establishes numerical access and highlights coverage issues; it does not establish forecast skill, flood probability, or readiness to issue alerts.

Open **h9-basin-components.png**. Across the top are Los Angeles (18070105), Truckee (16050102), Middle Pearl–Strong (03180002), and Alafia (03100204). The selection is geographical and diagnostic; these are not four verified flood cases. Every map uses the native numerical grid. Panel footers identify covered area; the right-hand color scale is common within each row. Changes are percentage points (pp).

* Middle Pearl–Strong: 0–10 cm RSM averaged 52.85% with just +0.01 pp of change since the previous 00 UTC. The 0–200 cm field increased by 7.78 pp in seven days. Shallow one-day change alone would omit that deeper signal. Approximately 92.6% of the polygon had valid RSM.
* Alafia: shallow RSM averaged 33.05%, with a 1.77 pp shallow decline since the previous day and a 2.23 pp deep decline over seven days. Approximately 99.3% had valid RSM.
* Los Angeles: only 29.1% of the polygon had numerical SPoRT coverage, despite near-complete native slope coverage. Map the valid cells and show unknown elsewhere; a regional mean of the available subset would be misleading. The map suppresses means below 50% area coverage as a conservative *display* rule for this review only. Per-valid-area diagnostics remain in the statistics JSON. Do not interpret missing cells as dry, or infer the cause of missingness without the land-model mask.
* Truckee: keep December warm-season applicability and snow/frozen conditions distinct. These panels alone cannot determine rain-only flash-flood sensitivity. Native terrain slope is percent rise/run, not degrees. It does not measure flow concentration or drainage capacity.

## Provenance and methods

See `inputs.json` for source URLs, numerical TIFF SHA-256, valid time, and download timestamps from the pinned dashboard data receipt. Daily SPoRT numerical GeoTIFFs are 0.03° WGS84. Source coverage masks 9999 as missing, even when the GeoTIFF declares no nodata. RSM clips only the publisher's floating-point roundoff up to 100.00001%; true out-of-range observations raise an error. The 24-h shallow change is the difference of co-registered current and prior native RSM, only where both are valid. The deep seven-day change is the publisher's native 0–2 m change. We did not derive any field from display PNGs.

Static NLDAS-3/MERIT SLOPE was read directly from its version-checked NASA NetCDF file by HTTP ranges and multiplied by 100; this is **static terrain**, independent of release of NLDAS-3 dynamic states. The input is 0.01°, and raw source row coordinates increase northward. North-up crops retain the physical native values and affine transforms. Datasets in this review must not be treated as additional independent evidence merely because they appear as separate panels.

Basin polygons are from the USGS WBD MapServer layer 4: geometry point queries at (-118.224,34.166), (-119.81,39.54), (-90.18,32.35) and (-82.32,27.87), returned in WGS84, simplified to 0.0005°. Use the frozen GeoJSONs for reproducibility. Fractional coverage is approximated by 8×8 rasterization within each native pixel. Area-weighted means and distribution percentiles use polygon fraction × cosine of grid latitude, independently on each native grid. The denominator for coverage is the full polygon's rasterized area; the denominator for statistics is its valid portion. Values estimated over the same nominal polygon but different valid supports must not be directly differenced. The numerical sources were retrieved after 00Z: the valid timestamp is not a real-time as-of replay cutoff.

A post-fire component should use examined fire severity and drainage-scale attributes; published USGS design-storm debris-flow assessment data are a separate hazard, not generic flood scores. The [Eaton v1.0 release](https://doi.org/10.5066/P14EWYME) is a concrete historical assessment candidate. Its modeled rainfall scenarios describe that released assessment, not current recovery or a forecast for 10 December 2026. No post-fire class or H9 alert is activated here.

## Reproduce

With Python, NumPy, matplotlib, and GDAL Python bindings, run `python review.py` to regenerate the figures/statistics offline from the compact immutable source windows and frozen polygons in this directory. `basin-statistics.json` contains weighted mean/p10/p50/p90, contributing native-cell count, and valid-area percentage.

To re-extract the SPoRT windows, run `python fetch_windows.py --cache /path/to/raw/cache` (also requires requests). Three of the four full TIFFs are pinned to a Git commit. The deep absolute RSM comes from NASA's original URL and is hash-checked; availability at that external location can change. The bundled original-value extracts allow offline reruns. For native terrain use `python sample_terrain.py` with h5py, NumPy and requests; the remote resource must match the recorded ETag. Neither workflow schedules or publishes an operational product.

## Matched 00Z NWM cross-check

The same USGS WBD basin geometries were used on the native 1 km NWM grid. Values below are area-weighted NWM saturation of the top two layers (0–40 cm); they have a different definition and depth from both SPoRT RSM panels. A higher NWM coverage fraction does not fill missing SPoRT cells. The NWM NetCDF was initialized at 21Z December 9 and independently reports a valid time of 00Z December 10. Its object was last modified at 00:44:10Z; the comparison is at matching **valid time**, not a claim that all products were available to the 00Z forecast desk.

| HUC8 basin | NWM mean saturation | NWM valid area | SPoRT shallow valid area |
|---|---:|---:|---:|
| Los Angeles | 68.65% | 100.00% | 29.1% |
| Truckee | 46.92% | 99.39% | 91.0% |
| Middle Pearl–Strong | 73.06% | 98.31% | 92.6% |
| Alafia | 59.11% | 98.44% | 99.3% |

For source URL, original-file SHA-256, grid coverage, statistics and per-basin geometry hashes see [matched_nwm.json](matched_nwm.json). To rerun with Python 3.11+ and GDAL/NumPy: `python nwm_basin_audit.py --basins geometries --nc nwm.nc --out matched_nwm.json`. The worker downloads the 131 MB NetCDF if missing. The full source file is not duplicated here.
