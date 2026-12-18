# Replication and interpretation

Sources and baseline code: research branch at `9f13eccae413aa4ee1170d0c5fca0c2b5ac7064e`. Static desk analysis. All clocks UTC. No historical data here constitute an in-slot receipt. No schedule.

## Reproduction

[H9-National-Evidence-20261218.zip](https://drive.google.com/file/d/1aJjJ3pH7G8kVY-tjZxRir_UE47y1j8wB/view?usp=drivesdk) • private project Drive • 28,233,671 bytes • SHA-256 `ed3861904d543e6c1e08092b0eccaedec1afdaf57aed10fbcd785d51d70ca9fe`. Includes 108 inputs with [individual hashes](evidence.sha256). Keep raw evidence off GitHub. The ZIP contains numeric crops, source metadata, capped archive responses, forecast inputs and previous research extracts. The full national NWM and 15-minute MRMS files are represented by pinned sources, hashes and local windows.

In a clean research checkout, extract the evidence ZIP into this directory. Keep the sibling atlas, charlotte-shifts and silent-shifts folders intact. Use Python 3 with assertions enabled. The GDAL environment needs NumPy, pyproj, matplotlib and GDAL/OGR with GEOS. The workbook step needs openpyxl. Use Open Sans for figure parity.

```sh
sha256sum --check --quiet evidence.sha256
/usr/bin/python3 evaluate.py
/usr/bin/python3 bursts.py
/usr/bin/python3 pairs.py
/usr/bin/python3 stage.py
/usr/bin/python3 south_fork.py
python postfire.py
/usr/bin/python3 forecast.py forecast/ref forecast
/usr/bin/python3 figures.py
sha256sum --check --quiet SHA256SUMS
```

Fresh extraction reproduced all 12 CSVs and both figures exactly here. Library versions and fonts can affect numerical rounding and PNG bytes. [Timing journal](gauge/README.md) is a separate completed experiment.

## Six historical cases

* The fixed points and windows in [cases.json](cases.json) are purposive examples based on known severe impacts. No search over rolling six-hour maxima. These cases cannot supply a denominator for skill. [pull.py](pull.py) obtains NWS local storm reports via Iowa Environmental Mesonet and NOAA MRMS via the public AWS archive. Log event and associated product issue times separately. The query spans start minus six hours to end plus 24 hours. Count FLASH FLOOD rows with event time [start,end), keep [end,end+6 h) separately, and restrict by WGS84 distance. IEM can associate later summaries, so an early report not retained is unknown. Counts are rows, not deduplicated incidents. A missing report is not a non-event.
* [evaluate.py](evaluate.py) validates product, duration, units, endpoint and 0.01° grid. Estimate geodesic 5 and 15 km circle averages using the [atlas fractional-area routine](../atlas/basins.py) with 40×40 subpixels and latitude weighting. The six-hour total covers the full circle, including any water. [quarters.py](quarters.py) takes a temporary cache directory for downloading 24 disjoint RadarOnly_QPE_15M grids per event. [bursts.py](bursts.py) retains only cells valid for every quarter and Pass 2; require ≥90% coverage. Convert moving sums to rates using actual duration, every 15 minutes, confined to the window. Timestamp is the first maximizing end. No interpolation, temporal shift, or adjustment of these rates using the six-hour total. Distinct retrieval times do not indicate historic publication times.
* [fetch_soil.py](fetch_soil.py) takes a temporary directory for the six original NWM analysis_assim land tm00 netCDF files. Pass this path to evaluate.py to create crops if absent. Google Cloud archive generation, MD5 and creation prior to the window checked; verify validity, top-two-layer SOILSAT_TOP scaling and units. Use native 1 km Lambert grid on its 6370 km sphere and fractional overlap. GDAL may emit an inverse flattening warning for the sphere. Values are model saturation, not a direct in situ measurement or SPoRT relative moisture. Versions span multiple years.
* [land.py](land.py): USGS MRLC Annual NLCD 30 m layers, EPSG:5070, nominal prior year, evaluated at cell centers. Exclude unknown and open water class 11, retain true 0%. Require 90% classified coverage and ≥90% valid on identified land. The prior-year product is retrospective context; vintage does not prove historical availability. [slopes.py](slopes.py) needs h5py. Read small windows of the static MERIT slope from the [NASA input](../atlas/terrain.py) using a pinned ETag. Multiply dimensionless gradient by 100. This is coarse grid slope, not local relief, street gradient, or dynamic NLDAS-3 output. Fields below 90% coverage are withheld separately, not imputed.
* [stage.py](stage.py): three named USGS mainstem records selected for independent context, not a systematic inventory or drainage attribution. Approved, unflagged instantaneous stage in ft (00065, 00011), median for [start−3 h,start), largest sampled rise from start through end+6 h inclusive. Require coverage near baseline endpoints. Flag gaps over 30 min, missing final 15 min, and maxima at the last observation. A shorter gap can miss a crest. No time-to-impact claim.

## Comparisons and exclusions

[Earlier study design](../atlas/METHODS.md) · [Ground contrasts](pairs.py). For each city and shift require both Pass 2 means ≥0.20 in, positive radar bursts, ≤1% shared area relative to the smaller basin and drainage-area ratio ≤2. Use max/min ratios separately for Pass 2 and 15-minute burst depths. Greedily choose lowest sum of absolute log rain ratios, breaking ties by station ID, without reuse within a shift. Only then exclude missing, estimated and edge peaks. Report first minus second, and sign the outcome difference in the direction of the greater ground attribute for summaries. A response is peak discharge minus baseline, divided by drainage area. Contrast sizes and matching tolerances are exploratory, not hazard thresholds. Cases and forcings remain correlated; no causal interpretation.

[South Fork](south_fork.py): the source index in raw/fire records archived source URLs and hashes. Verify BAER gridcode 1–4 against source labels, check 5,457 features, repair invalid rings with area tolerance under 0.01 m² per geometry, intersect in UTM 13N, and compare against Albers. Match a second boundary service by the two source intensity values and area. Two distributions of a map are a check on geometry, not independent field validation. Validate primary USGS incremental amounts (00045), 3 or 6 successive five-minute samples ending at 21Z, and intersect native MRMS pixels with the polygons. The area discrepancy remains unresolved. Do not silently rescale or operationalize these references.

[Postfire comparisons](postfire.py) use extracts from H9-Postfire-Research.zip (original SHA-256 `aec47162ee522ce443f03d203f09d63c50996e258b646772b10b8abd75161957`). Use only prior comparison-eligible features and ≥90% classified coverage; then apply the same [0.90,1.10] area ratio in both regions. Grizzly Creek uses published M1 inputs and historical 15-minute reference; its 30-minute reference was reconstructed with the duration-specific coefficients. Compare basin means at the original 15 quarter-hour endpoints 00:30–04Z, not pixel maxima. The South Fork replay would have 17 endpoints but is held. Both replays are descriptive checks.

Recheck the frozen primary subset in raw/fire/pairs.csv against [Cavagnaro et al.](https://doi.org/10.1029/2024JF007781) [supporting data v5](https://doi.org/10.6084/m9.figshare.25569603.v5). Test/Test2 gauge rows from six post-2017 fires outside training and earlier development cases. Compare within fire, exact storm key and peak I15, and only when both responses occur. Use the source PropHM23 and the original M1 intensity reference (14.52 divided by 0.41T + 0.67F + 0.70S). The two pair fractions measure within-group ordering for observed vs no-debris-flow pairs, half credit for ties. Pairs are not independent; do not pool across fires. The date key is as archived, not verified event onset. No tuning, no model refit, no hydrologic recovery inference.

[Forecast join](forecast.py): start from the existing [CONUS screen](../atlas/opportunities.py). Read exact WPC and NDFD amounts from hash-checked grids to avoid classifying a rounded 0.40 as a pass. Reuse phase flags, verify original hit counts, then take the containing SPoRT cells. Require all three fields valid for a point and ≥90% common coverage of qualifying points in each example. Use the median of pointwise changes. WPC cycle 18 Dec 00Z, NDFD reference 01:30Z. Unlike the original nine-point forecast summary, these medians cover the qualifying subset only. The SPoRT snapshot is common across future windows. The Oregon drainage comparison uses the original polygons and its separate forecasts without reselecting a site.
