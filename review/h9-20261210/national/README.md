# H9 national case review • 17 December 2026 (Eastern)

**Keep local rain rates, upstream conditions and downstream evidence visible at the same time.** A wide average can obscure intense rain in one drainage. A negative forecast surplus or a missed rainfall reference should not erase the susceptibility information. This is a research review, not a calibrated national score or warning product.

[Historical maps](six-events.png) · [River observations](river-rise.png) · [Postfire checks](#postfire-checks) · [Emerging rain](#emerging-rain) · [Gauge timing](gauge/README.md) · [Methods and evidence](METHODS.md)

## Six significant floods

![Same-scale MRMS maps and report locations for six known floods, with 5 and 15 km average rates.](six-events.png)

The six-hour columns are MRMS MultiSensor Pass 2 averages inside fixed circles. Rates are the largest 15- and 30-minute **radar-only** intensities averaged within 5 km before finding each peak. Do not interpret them as gauge totals or substitute one source for the other. Rates from all 144 quarter hours have complete common coverage at both radii.

| Event and source | Window, UTC (start date) | 5 km | 15 km | Peak 15 / 30 min, mm/h | 5 km soil / impervious / slope |
|---|---|---:|---:|---:|---:|
| [Waverly, TN](https://water.usgs.gov/alerts/2021/item_2021-08-23_12%3A37%3A01.html) | 21 Aug 2021 10–16 | 5.80″ | 6.08″ | 59.1 / 58.3 | 73.7 / 3.7 / 1.02% |
| [Central Park, NY](https://www.weather.gov/media/publications/assessments/Hurricane_Ida_Service_Assessment.pdf#page=20) | 2 Sep 2021 00–06 | 4.79″ | 4.79″ | 99.9 / 91.4 | — / 74.1 / — |
| [Jackson, KY](https://www.weather.gov/jkl/July2022Flooding) | 28 Jul 2022 02–08 | 3.49″ | 3.53″ | 54.2 / 48.3 | 83.9 / 4.4 / 2.42% |
| [Fort Lauderdale, FL](https://www.wpc.ncep.noaa.gov/metwatch/metwatch_mpd_multi.php?md=180&yr=2023) | 12 Apr 2023 20–02 | 10.22″ | 5.17″ | 82.5 / 75.9 | 94.9 / 53.1 / 0.10% |
| [Hunt, TX](https://www.weather.gov/media/ewx/Hydro/MonthlyReports/E-5%20EWX%202025-07.pdf#page=4) | 4 Jul 2025 06–12 | 7.10″ | 5.15″ | 77.9 / 74.8 | 61.1 / 0.9 / 1.37% |
| [Ruidoso, NM](https://water.usgs.gov/alerts/item_2025-07-09_12%3A48%3A03.html) | 8 Jul 2025 18–00 | 0.75″ | 0.58″ | 31.8 / 27.7 | 61.5 / 5.0 / 4.83% |

Ground columns are percentages: analysis of top two NWM soil layers valid two hours before the start, prior-year Annual NLCD impervious fraction over mapped land and mean coarse MERIT slope. The fields have different footprints. A dash indicates inadequate coverage. A six-hour window is a sample of the storm, not its full accumulation.

* Fort Lauderdale's broader mean was about half the local amount. The smaller footprint had a peak 15-minute rate of 82.5 mm/h versus 36.0 at 15 km. Waverly’s broader total was slightly **higher**; a smaller circle is not always wetter.
* Central Park’s totals were nearly identical even though the local 15-minute rate reached 99.9 vs 82.8 mm/h. Do not suppress short bursts when totals look similar.
* Ruidoso illustrates the limits of centering the analysis on impacts. The point at Perk Ridge and an upstream drainage tell a different story from the town average. See the basin checks below.

[Ground and rainfall](neighborhoods.csv) · [15, 30, 60, 180 and 360 min](bursts.csv) · [Storm report ledger](reports.csv) · [Locations and primary event descriptions](cases.json)

## Independent response evidence

Each event had an archived NWS flash-flood report within 5 km with an event time inside the window. For only two (Fort Lauderdale and Hunt) does the retained archive show such a report **issued** by window end. An archive can contain later summaries. This is not a measure of initial awareness, issuance of a warning or workstation receipt. One storm can have many reports.

![Approved unflagged river stage samples against local radar rates. The Hunt line stops early.](river-rise.png)

* [North Fork Kentucky River at Jackson](https://waterdata.usgs.gov/monitoring-location/USGS-03280000/): +27.44 ft at the end, still rising.
* [Guadalupe River at Hunt](https://waterdata.usgs.gov/monitoring-location/USGS-08165500/): +21.81 ft by the last unflagged reading at 09:35Z. A later value carries DAYUNKNOWN. It cannot establish crest time. [USGS field note](https://water.usgs.gov/alerts/item_2025-07-04_12%3A33%3A05.html).
* [Rio Ruidoso at Hollywood](https://waterdata.usgs.gov/monitoring-location/USGS-08387000/): +16.38 ft at 22Z, with a 20-minute gap before that observation. This is the highest sampled rise in this interval. It does not date a debris flow or identify a particular tributary.

These are changes in local stage, not comparable flood classifications. The rain circles do not represent each upstream basin. [Stage evidence](stage.csv)

## Does the ground help distinguish comparable rainfall?

Across the [12 earlier rainfall-selected shifts](../atlas/README.md), 25 within-shift pairs met the 1.25 rain-ratio and basin-area comparison; 16 retained fully usable, non-estimated responses away from the cutoff. Among these, six pairs differed by ≥10 percentage points of impervious cover. Five had a larger signed discharge increase per square mile in the more impervious basin. Three reused **one Charlotte pair** (Reedy and Briar). Tightening the ratio to 1.15 gives 4/4; widening to 1.50 gives 7/9. This is a hypothesis for new independent basins, not a fitted effect.

At the central setting, the wetter basin had a greater response in 4/7 contrasts of at least 5 percentage points. The steeper basin had the greater response in 1/4 contrasts of at least 0.25 slope points, all four in St. Louis. These small, correlated samples cannot settle a national weighting. Low regional slope does not remove urban risk. [Pairs and exclusions](similar-rain.csv) · [All tolerances](ground-contrasts.csv)

## Postfire checks

**South Fork, NM • 8 July 2025, intervals ending 21:00 UTC.** Both gauge locations fall inside their original mapped assessment polygons. We checked the BAER class codes against the source attributes and intersected the mapped polygons directly. A USGS rain gauge is a point and may differ substantially from a radar estimate across the basin. The gauge increments here are provisional.

| Location | Moderate/high among classified | USGS 15 / 30 min (mm/h) | MRMS basin 15 / 30 min (mm/h) |
|---|---:|---:|---:|
| Perk Ridge, 137 | 92.6% | 130.0 / 71.1 | 53.8 / 35.8 |
| Upper Raven Trail, 125 | 94.1% | 79.2 / 41.1 | 38.0 / 20.4 |

**Hold the New Mexico reference comparisons.** Two versions of each highlighted footprint overlap by >99.8% of the measured polygon. Two independent projections agree within 0.2% on area. Yet across 89 generally usable South Fork polygons with ≥90% classified coverage the median mapped/listed ratio is 0.834, and none passes a common ±10% area screen. Clarify how the assessment's contributing areas were calculated before attaching intensity references. The issue does not disprove the source model. [Geometry and rainfall](south-fork.csv)

**Grizzly Creek, CO • 30 July 2021 UTC.** Of 143 mapped features that passed, the mean radar intensity crossed both duration-specific historical references in 75, only the 15-minute reference in 9, only the 30-minute reference in 4 and neither in 55. This supports retaining both durations. Features may overlap and crossings need not coincide. These are not counted debris flows. [Replay audit](fire-replay.csv)

**Independent records of debris flow.** We rechecked 398 gauge-based test rows from six previously studied fires against the [published workbook](https://doi.org/10.6084/m9.figshare.25569603.v5). Of 76 groups sharing a fire, storm key and exact recorded peak intensity, only three had both response types. Median shares of steep, moderately or severely burned upslope area in debris-flow vs no-debris-flow records were 95.8 vs 43.9% (Ferguson), 33.1 vs 6.1% (Slink) and 3.9 vs 4.1% (Woodbury). Slink’s three observed flows all fell below the M1 15-minute reference, while eight non-flow sites crossed it. The common gauge peak does not imply equal local rainfall.

This is a new contrast on existing data, not a new validation sample. Absence of debris flow is not absence of a flash flood. The [USGS reference](https://www.usgs.gov/programs/landslide-hazards/science/scientific-background) already includes terrain and burn effects; do not add them twice. Keep raw satellite change separate from assessed soil burn severity. [Matched events](fire-matches.csv)

## Emerging rain

The frozen CONUS screen found seven examples in Oregon and Washington. All 49 qualifying point-window rows had SPoRT data. These are sampled locations, not county means. At the **Skamania, WA** example for 06–12 UTC Dec 18, seven points had median WPC/NDFD rainfall of **0.94/0.74″**, 89.0% shallow RSM, +16.0 points in 24 h and +3.0 points in the deep seven-day field. Soil valid 00 UTC Dec 17; these medians are for the qualifying points only. Confirm precipitation type in terrain. [Examples](rain-opportunities.csv) · [Full point values](forecast-points.csv)

Keep the original [Tillamook comparison](../atlas/README.md) frozen. Mean MERIT slope was 9.83% on the Wilson and 8.79% on the Trask; prior-year impervious cover was just 0.25% and 0.17%. These are [upstream basin estimates](oregon.csv), not the example grid points. This study has no prospective outcomes. The earliest planned retrospective check is **22Z December 18 (5 p.m. EST)**, after the fixed response and data allowance. No monitoring or alerts started.

**Next scientific test:** select additional shifts by rainfall alone in independent urban, mountain and low-relief basins, including comparable storms with smaller measured rises. Keep whole storms and watersheds out of training when testing transfer. Validate postfire outcomes separately with dated, spatially matched field evidence. No national weights, operational thresholds or false-alarm rates can be justified from these examples.
