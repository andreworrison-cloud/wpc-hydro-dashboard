# Rebuilding the H9 atlas

The public research tree stores compact numeric outputs, web templates and inputs that cannot be recovered from a rolling website. Larger original downloads are preserved separately in the project owner's private WPC_Hydrologic_Response_Project folder as **H9-Atlas-20261218-Evidence.zip** (25,382,503 bytes; SHA-256 `2dff6db0fd616c54578091fbdcec6680657b3e9cd387bc5aff14a5959b9c7e22`). Verify the archive and its SHA256SUMS before use. Do not substitute newer files at the same URLs.

### What is frozen

* [SPoRT grids and basemap manifest](snapshot.json): same projection/dimensions and nodata checks, three hash-verified numeric GeoTIFFs pinned to a repository revision. Each output had 1,290,511 valid source cells within the input rectangle before clipping. Current minus prior for shallow change; native deep change from NASA. No substitution of the separately reissued deep wetness field. State and county outlines are simplified from Census geography distributed by Plotly; Natural Earth rivers are orientation aids. Boundaries are approximate. Native 0.03° point lookup and zoomed cells; overview projected nearest-neighbor to spherical Albers. PNG channels are a lossless container for half-point display increments, not analytic inputs. 255 is missing. Bins apply to displayed values, lower bounds inclusive. The joint view uses <60, 60 to <80, ≥80% and changes below −1, −1 to <+1, ≥+1 pp. No impact thresholds.
* [WPC + NDFD forecast inventory](opportunities-sources.json): US six-hour precipitation grids with matching endpoints. Inspect both clocks; WPC is 18 Dec 00Z and the NDFD refresh is 01:30Z. The later refresh was received by 01:31Z, more than three hours before the earliest start. Forecast products can share inputs. [NDFD QPF includes frozen precipitation](https://digital.weather.gov/staticpages/definitions.php); agreement on a water-equivalent total alone cannot establish a liquid case.
* [Scan](opportunities.py): 3×3 stencil at 5 native grid intervals (about 12.7 km in the Lambert grid), not a watershed. WPC has 220 extra rows to the north; aligned sample centers differ by only a few meters. Require all points inside the county coverage and finite QPF in both fields. At least five of nine including the center must meet 0.40 in in both forecasts, signal rain/showers/drizzle at least once, have no wintry or unrecognized codes at any hourly endpoint including start and end, and zero forecast snowfall and ice. Wet screening differs from the earlier two-metro trial; this is an exploratory sample, not the same population or a qualification for an operational trigger.
* Decode the NDFD Section 2 codebook per individual weather message. Enforce the fixed simple-packing header and reject unknown formats. [Five](coverage.csv) windows had hourly phase data throughout. Each contained 49,935 covered overlapping boxes. Across those periods, 515 boxes met the QPF-only screen, 243 remained after phase screening. The six later windows with incomplete hourly weather are unknown. Sort by median of pointwise lesser QPF then row/column, keep at most five per six hours with centers ≥12 stencil spacings apart (about 152 km). [Full nine samples per retained example](web/search.json); reported WPC and NDFD medians each use all nine points.
* [Oregon source times](oregon-sources.json): inspect the two smaller coastal gauges and the Wilson/Trask pair among six returning discharge sites. Exclude the two >600 mi² Nehalem outlets, Tucca Creek (3.09 mi², below 5), and Nestucca near Fairdale (NLDI area about 3.20 vs published 6.2 mi², outside ±20%). Two polygons fit 5–200 mi² and the area screen, with no meaningful overlap. NLDI upstream vs published area: Wilson 162.37 vs 161 mi², Trask 145.77 vs 156 mi². Provisional pre-event flow records confirm availability in the archive query, not freshness at the shift.
* [Oregon calculation](oregon.py): numerical fields sampled with nearest native cell on a 50 m equal-area integration mesh, repeated at 100 m. Both drainages have 100% joint valid area. Basin mean rainfall and earlier FFG differ by less than 0.001 inch between meshes. The mesh does not increase the resolution of the rain forecast or the terrain. SPoRT, forecasts and six-hour FFG are time-labeled separately. Earlier guidance is context only; no contemporaneous surplus is certified.

### Historical checks

The historical numerics are in sibling research directories as of `4d0ba7c1b8624f73f919187f770b5a17ae5419c8`. [Basin join](basins.py) checks 38 adjacent quarters including prehistory, original NWM availability and prior numerical crops. Use 40×40 fractional weights with latitude correction on the 0.01° grid. Antecedent fields are NWM SOILSAT_TOP (top two soil layers, 0–40 cm) valid two hours before the shift and 2019 NLCD impervious cover. They are distinct from the national snapshot. The static MERIT slope data from NASA's NLDAS-3 input file are **not dynamic NLDAS-3 output**. HRRR is initialized three hours before the shift; the older RFC band has a nominal reference six hours before the shift without a certified contemporaneous receipt. No operational guidance recommendation follows.

Use only archived MRMS quarters valid and archived by the selected clock, latest at most 22 minutes old. Gaps prevent accumulation across them. [Time-gate checks](check-clock.cjs) include an out-of-order arrival, expiry and a bad clock. There were 862 usable metro slots of 864 tested at five-minute marks, 8,620 complete rolling histories out of 8,640 possible basin slots. The replays are exploratory; answers are concealed in the initial view but available locally, not a blinded trial. The verification panel exposes later evidence. No archive clock is treated as WPC receipt.

[Cross-metro diagnostic](transfer.py): fit a ridge regression with fixed penalty 5, training-only standardization and unpenalized intercept. Fields 2 = log1p of full-shift radar total and largest 15-min depth; fields 4 = those plus saturation and impervious cover; fields 5 adds mean slope. Target = log1p of the nonnegative part of the signed approved peak discharge change normalized by drainage area; the original signed values, including three negative values, remain in cases.csv. Baseline is the preceding three-hour median; response extends through six hours after shift end. Clip fitted log values at zero. Report observation-weighted MAE and median of the six within-shift rank correlations. Sensitivity removes estimated peaks or those at the response-window edge. It does not remove every record containing any estimated sample. This does not replace leave-one-storm-out work or represent 111 independent storms.

### Rebuild

Run from this directory in a research checkout with Python 3.11+, GDAL/OGR, NumPy, Pillow, pyproj, Matplotlib, SciPy and Node. Do not disable Python assertions. Use a new scratch location for output. Replace the two example absolute paths. The atlas can be rebuilt from the compact files without the larger archive if the pinned SPoRT and map sources remain retrievable.

```sh
evidence=/absolute/path/to/extracted-evidence
webout=/absolute/path/to/empty-output
mkdir -p "$webout"
cp web/* "$webout/"
/usr/bin/python3 national.py "$evidence/ref" "$webout"
/usr/bin/python3 basins.py "$webout"
python3 transfer.py
node check-clock.cjs "$webout/cases.json"
/usr/bin/python3 check_outcomes.py
```

Optional raw verification with the original archive (overwrites derived working CSV/figure outputs in the research checkout):

```sh
/usr/bin/python3 opportunities.py "$evidence" "$webout"
/usr/bin/python3 oregon.py "$evidence" "$evidence/ref" "$webout"
/usr/bin/python3 figure.py "$evidence"
```

[Web file hashes](assets.sha256) identify the delivered snapshot. PNG encoders and GDAL geometry versions may change exact output bytes. Serve the resulting static directory over HTTP for the interactive views. The figure is a separate static plot. `terrain.py` is the optional h5py range reader for reproducing the two committed small slope windows using a pinned ETag.

### Fixed later check

No scheduled collection. After 18 December 2026 **22:00Z**, run `/usr/bin/python3 verify_oregon.py --out NEW_DIRECTORY`. The four-hour allowance after 18Z does not guarantee availability. The script checks 06–12 and 12–18 UTC MRMS MultiSensor six-hour Pass 2 files for the correct product, period and geometry, requires 90% covered basin area and keeps actual retrieval clocks. The second six hours contextualize later rises. Do not treat rain estimates as independent of gauge or radar errors.

For both frozen USGS series, check 03–06Z baseline and 06–18Z response, requiring observations within 15 minutes of both edges, coverage in every complete half-hour, no gap over 30 minutes and an exact 60-minute pair. Preserve provisional vs approved status, any qualifier on the peak and whether it occurs in the last half-hour. This archive check is separate from the approved-only historical sample. Retain missing outcomes, even if very little rain falls. Check local NWS bulletins and reports separately before describing any actual impact. Do not calculate warning lead or event skill from this case.
