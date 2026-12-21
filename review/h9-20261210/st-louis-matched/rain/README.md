# Which drainages received comparable rain?

The primary exposure is the **mean 00–18Z precipitation depth over each upstream USGS drainage on July 26, 2022**. It uses native NOAA MRMS multisensor QPE Pass 2 on a 0.01° grid. The intensity check is the **largest basin-average 15-minute accumulation** during the same interval, from native radar-only QPE. A basin average is taken separately on each quarter-hour grid before computing the maximum; it is not the rain at the gauge or the most intense pixel anywhere upstream.

- [Basin exposure](basin-exposure.csv) includes all 21 initially screened polygons. Use [gauge eligibility](../gauges/response.csv) for the smaller sample with complete-enough discharge and credible contributing areas. In particular, weather sampled over polygons with large drainage-area mismatches must not be attributed to the gauged basin.
- [Quarter-hour basin rainfall](basin-rain-series.csv) gives 72 observations per basin, each with the archive availability time, valid area fraction, areal mean in mm and fraction of valid area receiving at least 0.25 in (6.35 mm). [Native data](native-crops.npz) also include the quarter-hour ending 00Z solely for desk replay context.
- [Source receipts](sources.json) contain S3 keys (append to the recorded archive URL), valid times, S3 LastModified, ETags, byte counts and SHA-256. All 100 expected fields were retrieved and validated against the GRIB metadata; identical geographic transform, dimensions, time, expected variable and unit were checked before decoding. [Validation](validation.json) includes direct global-grid pixel checks.
- Radar-only products are used as **short-duration desk context**. The quarter-hour ending at :00, :15, :30 or :45 is not visible until its archive time (4:13–4:39 after the valid time in this event). S3 availability is a reconstruction, not an AWIPS receipt. The age of a prior burst is time since the end of the qualifying accumulation, and a burst that is no longer current does not mean rain is still falling. The 00Z lookback is left-censored. The native grid is a geographic latitude–longitude raster, not a storm-drain delineation.
- The three trailing six-hour Pass 2 fields ending at 06, 12 and 18Z were **summed without overlap** to retrospectively match 18-hour exposure. A 12h + 6h alternate agrees to reported precision in all 21 polygon means. Pass 2 was not used to trigger a desk cue. Product-specific archive clocks matter: the sampled six-hour fields posted 58–60 minutes after their nominal filename valid time; this is a property of the stored fields, not an assumption about an operational workstation.
- Cells are weighted by fractional upstream area, using 40×40 subcell rasterization within each native pixel and latitude weighting. Fields must cover at least 90% of upstream area; event totals require the same finite cells across all their constituent grids. All 21 polygons in this extract had 100% numerical coverage, and the smallest basin-average sampled hourly RQI was 0.9865 (high apparent beam quality does not guarantee accurate QPE). At 20×20 instead, the greatest difference was <0.001 in for event mean and <0.0002 in for peak quarter-hour mean.
- At the independently specified KSTL Lambert ASOS location, 03–09Z radar-only quarter-hours summed to **4.20 in**, Pass 2 was **4.52 in**, and six neighboring ASOS hourly amounts (02:51–08:51Z) summed to **4.81 in**. The gauge and radar windows differ by 9 minutes, and an airport gauge does not verify the pattern over every drainage. Multisensor QPE may itself use rain gauges.

At the **34 distinct report coordinates** in the native crop, counting each location at the time of its first reported impact, every cell had experienced a quarter-inch burst already archived, but only **5/34** still met it in the latest available field. Applying age caps of 30, 60, and 90 minutes yields 9, 17, and 23 locations, respectively. The 3×3-cell median reproduces the distinction (34 previously, 4 latest; 8, 16, and 24 with the respective age caps). Raising the criterion to 0.50 in/15 min leaves 32 previously and zero currently. These are verification counts at selected report locations, not flood-detection accuracy or false-alarm rates. [Sensitivity counts](report-rain-sensitivity.json) · [point evidence](report-rain-sensitivity.csv). Report times can be estimates and their bulletins may arrive later; reports are not used to generate a cue.

Sources: [NOAA MRMS archive](https://registry.opendata.aws/noaa-mrms-pds/), [NOAA MRMS product guide](https://vlab.noaa.gov/web/wdtd/-/qpe-radar-only), [IEM ASOS archive](https://mesonet.agron.iastate.edu/request/download.phtml). The normalized crop arrays are the original decoded quantitative values; no smoothing or interpolation was used for exposure or burst tests. Crop edges W/E/S/N: −91.3/−89.6/38.0/39.3; vectors give actual 0.01° cell centers. Base keys are MRMS product names; suffixes `_valid` and `_archive` contain UTC strings.

## Rebuild

Run with Python, NumPy and GDAL with GRIB support, from this directory:

```bash
export STL_RAIN_CACHE=/tmp/stl-radar-replay
python fetch_radar.py
python basin_rain.py ../gauges/basins.geojson
python validate_rain.py
python impact_sensitivity.py
```

Fractions in the CSV are 0–1; basin exposure units with `_in` are inches. The hourly RQI series is a quality diagnostic sampled on the hour; it cannot rule out subhourly or local errors. Quarter-hour QPE and multisensor QPE share radar inputs and should not be considered two independent rainfall measurements.
