# Reproducing the four-metro test

Use this revision together with the sibling [atlas](../atlas/METHODS.md) and [national review](../national/README.md). Their methods and historical cases were already present at commit `220ab1b901a85830f9e2978bd3e89b5ce71621a1`. All times are UTC. This is an archive analysis; timestamps on source objects do not establish what a WPC workstation saw.

## Offline reproduction

In a clean checkout, start in this directory. The project owner's private WPC_Hydrologic_Response_Project folder contains **H9-Transfer-Evidence-20261218.zip** (17,641,406 bytes; SHA-256 `2f44f113eb3be7943f15f14208da7ca6d56f20ed0fd5a806226cddae28418448`). It holds 393 inputs and source records, including native numerical crops. It omits national parent grids. After verifying the ZIP, extract it here to populate `raw/`. Do not overwrite a working raw archive.

Test environment: Python 3.13.5, GDAL 3.10.3 with OGR, NumPy 2.2.4, SciPy 1.15.3, pyproj 3.7.1, Matplotlib 3.10.1 and Open Sans. Keep Python assertions enabled. Use a scratch checkout: the commands regenerate tables. Exact image bytes can vary with fonts or library versions.

```sh
sha256sum -c evidence.sha256
/usr/bin/python3 screen.py
/usr/bin/python3 drainages.py --freeze
/usr/bin/python3 land.py
/usr/bin/python3 metrics.py
/usr/bin/python3 diagnostics.py
/usr/bin/python3 priority.py
/usr/bin/python3 prior.py
/usr/bin/python3 sensitivity.py
/usr/bin/python3 kansas.py
/usr/bin/python3 south_fork.py
/usr/bin/python3 figures.py
sha256sum -c SHA256SUMS
```

[Input manifest](evidence.sha256) · [Code and output hashes](SHA256SUMS). A fresh extraction with outbound socket connections disabled reproduced all 15 CSVs, five JSON files (including the supplied city definitions) and both figures byte for byte. The original requests, hashes and clocks are in the archive. Additional acquisition scripts document the source queries; they are unnecessary for offline reproduction.

## Sampling and exclusions

1. In [four fixed boxes](cities.json), take [IEM ASOS](https://mesonet.agron.iastate.edu/request/download.phtml) routine hourly p01i for HOU/BWI/DEN/MKC, April–September 2025. A report at :45–:59 represents its nominal hour ending near the next hour. Require one valid report in each of six consecutive hours starting 00/06/12/18, trace as zero, sum ≥0.25 inches. Sort wettest first, then earliest; greedily keep starts ≥72 hours apart per station. Select zero-based ranks 0, 1, floor(N/2), floor(3N/4). These station amounts approximate the block, not exact basin totals. [Windows](events.json) were selected without stream values.
2. [USGS](https://api.waterdata.usgs.gov/ogcapi/v1/) primary instantaneous 00060, 00011 series, 5–200 mi², spanning the season. Process by distance from airport then station ID. [NLDI polygons](https://api.water.usgs.gov/nldi/): reject area disagreement above 20% in EPSG:5070 and intersection over 1% of the smaller area with a retained basin. Freeze before requesting flows. Of [90 candidates](candidates.json), 23 failed area and 22 overlap. [Selected](basins.json): Houston 12, Baltimore 17, Denver 8, Kansas City 8. Separation does not establish hydrologic independence or exclude regulation.
3. Require the selected series, correct units, unique times, approved nonnegative samples, no qualifier other than REVISED. Check each half-hour, both ends within 15 minutes and internal gaps ≤30 minutes separately in baseline [−3,0) and follow-up [0,12] hours. Compute (maximum discharge minus median baseline) / USGS listed area, in ft³/s per mi². The first six hours are the rain window. In [180 records](responses.csv), 11 had gaps, four nonapproved values, four disallowed qualifiers and four no observations. Set aside 32 with a maximum in the last 30 minutes, ties included. A maximum before the cutoff does not prove a complete hydrograph. Signed changes remain visible.

## Fields, support and clocks

* [MRMS](https://registry.opendata.aws/noaa-mrms-pds/): verify parent SHA, dimensions, geometry, product, mm and valid/reference clocks. For 16 windows, use 384 consecutive RadarOnly_QPE_15M grids and 32 MultiSensor_QPE_06H_Pass2 grids for the event and following six hours. All retained basins had 100% joint support (minimum 90%). The post hoc check adds 16 preceding Pass 2 grids, also 100%. Weight fractional coverage on the native 0.01° grid with 40×40 subcells and latitude correction. Sum the basin mean quarters first, then maximize over adjacent durations within the window in [duration.csv](duration.csv) and [kansas-city.csv](kansas-city.csv). A sequence of quarters is not a rolling minute-scale maximum. Pass 2 is retrospective. Availability of a complete six hours is not a nowcast clock.
* [NWM](https://storage.googleapis.com/storage/v1/b/national-water-model) original analysis_assim land tm00 SOILSAT_TOP, top two layers, valid two hours before each start. Retain generation, creation before start, source MD5 and SHA-256, crop transform, scaled percent, 20×20 fractional support. No SPoRT substitution. [2024 Annual NLCD](https://www.mrlc.gov/) native 30 m nonwater fractional impervious cover with cell-center assignment, versus 2019 NLCD in the earlier training set. This vintage difference is a limitation. Static [MERIT slope and elevation](../atlas/terrain.py) from NASA's 1 km input file only; no dynamic NLDAS-3 outputs. Slope in percent, local relief the weighted 90th minus 10th elevation percentiles in m. Minimum valid coverage: soil 99.18% rounded, slope/relief 99.29%, imperviousness 100% of selected nonwater land. [Static fields](ground.csv)
* Source recovery outside the saved evidence: [sources.py](sources.py), [acquire.py](acquire.py) (basin, flow, pass and quarter), [land.py](land.py), [get_soil.py](get_soil.py) with nwm as the cache directory, [cropsoil.py](cropsoil.py), [slopes.py](slopes.py) and [elevation.py](elevation.py) with h5py, [clip.py](clip.py) and [prior.py](prior.py) with --get. Work in a separate copy. A new service response is not necessarily the archived version.

## Transfer vs exploration

[Primary comparison](diagnostics.py): retain 98 earlier Charlotte/St. Louis examples without edge or estimated flags, then exclude training windows starting within 72 h of any test start in each target metro. No shared sites. This leaves 85/71/98/81 training records for Houston/Baltimore/Denver/Kansas City. This separation is a proxy for storm independence, not storm tracking or a chronological split. Fit only to those earlier case sets using the [existing standardized ridge model](../atlas/transfer.py), penalty 5. Use log1p radar six-hour depth and maximum quarter depth, then add saturation + imperviousness together, then slope. Fit and score on log1p(max(0, rise)); floor predictions at zero. Do not attribute the joint change to either ground field alone.

Average absolute errors across records, median Spearman correlations across windows with ≥3 sites and variation on both sides. [First-place check](priority.py) also requires unique maxima. Repeated sites and storm clusters limit inference. In the subset with <0.20″ in the following six hours, the three median ranks are 0.634, 0.600, 0.556. The apparent ranking gain is sensitive to sample definition. The earlier six major flood examples provide context, not an independent test of alert skill.

[Pairing](matches.csv): each basin ≥0.20″ six-hour Pass 2, area ratio ≤2, both six-hour Pass 2 and peak 15-minute radar larger/smaller ratios ≤1.25. Minimize summed absolute log rain gaps greedily, site IDs break ties. Pair without replacement within a window before response exclusions. Of 15 pairs, seven retained two approved interior responses. Only Baltimore and Kansas City contributed. The more impervious basin had the larger signed rise in 3/5 contrasts ≥10 percentage points (four distinct pairs); wetter in 3/5 ≥5 points; steeper in 0/3 ≥0.25 slope points. No ≥50 m relief contrasts. [Sensitivity at 1.15, 1.25, 1.50](contrasts.csv). Rain matching cannot isolate causality.

[Exploratory analysis](exploratory.csv) after seeing the Kansas City differences: train on three of the new metros, hold out the fourth, retain 72-hour exclusion. This is a different training population. Adding preceding Pass 2 rain to rain + ground changed log error from 0.670 to 0.630 overall but 0.681 to 0.693 on the ≥0.20″ subset. Keep for a fresh test. [Estimates](exploratory-predictions.csv). Do not use late rainfall as backdated input.

## Postfire identity check

[South Fork script](south_fork.py): take the original registry, two basin distributions and rainfall history from H9-Postfire-Research.zip (hash enforced in code). Match the [basin](https://services2.arcgis.com/C8EMgrsFcRFL6LrL/arcgis/rest/services/SouthFork_BasinDebrisFlowProbs/FeatureServer/0) and [segment](https://services2.arcgis.com/C8EMgrsFcRFL6LrL/arcgis/rest/services/SouthFork_SegmentDebrisFlowProbs/FeatureServer/0) layers by area, I15_50, I30_50, T, F and S. All 192 have unique touching/intersecting segment matches among 1,021 features. 190 have a unique match in the [second basin distribution](https://services1.arcgis.com/Pat8LQYI0Udhgy4G/arcgis/rest/services/South_Fork_and_Salt_Fires_Debris_Flow_2024/FeatureServer/2), which is a cross-check on footprint, not independent field truth.

Multiply WGS84 coordinates by 10,800 and round to a one-third arc-second lattice. Maximum shift per axis 0.110 cell; verify closed, axis-aligned edges. Sum x times change in y, removing holes. Count times (π × 6,371,000 / 180 / 10,800)² m² reproduces the area attribute. The longitude dimension of actual cells varies with latitude. Preserve the EPSG:5070 area separately. This consistency check does not establish how the source software was implemented.

Require previous registry status compare, ≥90% classified coverage, ≥99% alternate intersection, segment distance ≤25 m, displacement <0.2 cell, absolute nominal-area residual <0.1 m². Hold the other 103. For the eligible 89, require 17 distinct quarter-hour endpoints from 18:30–22:30 UTC July 8, 2025 at each duration, finite nonnegative basin means and the original unchanged references. Count a crossing if mean ≥ reference, independently for each duration. Preserve original [point gauge comparison](../national/README.md#postfire-checks). No slope or burn bonus, decay correction, hydrologic clearance or debris-flow outcome inferred.
