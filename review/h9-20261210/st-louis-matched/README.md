# St. Louis flash flood · July 26, 2022

**Desk question:** Within an already warned metro, do two small basins that receive similar rain respond alike? The closest match was **Grand Glaize Creek near Manchester and Sugar Creek at Kirkwood**. Each drained about five square miles and received about 3.17 inches of rain. Sugar Creek's measured peak discharge increase per square mile was **5.2 times larger**. Pre-event modeled soil saturation was higher there; impervious cover was higher in Grand Glaize. This supports showing the evidence side by side. It does not establish why the streams differed or a threshold for an alert.

[Open the standalone desk replay](st-louis-desk.html) (download and open locally) · [Rainfall and outlet hydrographs](comparison/matched-outlets.png) · [Forecast, FFG and observed rain](forecast/six-hour-comparison.png) · [Forecast miss at Lambert](../forecast-surplus/st-louis/README.md)

![Basin-average rainfall and observed outlet discharge increase in the closest matched pair](comparison/matched-outlets.png)

## What the gauges establish

| July 26, UTC | Grand Glaize near Manchester | Sugar Creek at Kirkwood |
|---|---:|---:|
| USGS drainage area | 5.09 mi² | 5.08 mi² |
| Basin-mean MRMS Pass 2 rainfall, 00–18Z (verification) | 3.174 in | 3.162 in |
| Largest basin-mean 15-minute radar depth | 0.350 in, ending 06:15Z | 0.336 in, ending 06:30Z |
| NWM modeled upper-layer soil saturation, 00Z | 62.2% | 74.6% |
| Mean 2019 NLCD impervious cover | 39.3% | 30.5% |
| Largest 1-hour discharge increase per square mile | 6.4 ft³/s/mi² | 28.7 ft³/s/mi² |
| Peak discharge increase above baseline per square mile | 10.3 ft³/s/mi² at 13:00Z | 53.1 ft³/s/mi² at 14:10Z |
| Stage rise from pre-storm baseline at each gauge | 1.20 ft | 4.07 ft |

The stages have different local datums; stage and rated discharge are related observations. Neither outlet is a verified no-flood site. At 08:36Z both drainages were covered by a flash flood warning; the emergency covered about 36% of the Sugar Creek basin and none of the Grand Glaize comparison basin. Neither had an archived in-basin flash flood report coordinate in this sample. The time-stamped gauge responses add evidence about streams where point reports alone say little. Basin means cannot describe the rain over an individual inlet, street or tributary. In the 24 hours ending 12Z, [two in-basin CoCoRaHS observers](gauges/featured_rain_observers.csv) measured 1.79 in in Grand Glaize and 3.71 in in Sugar Creek. Those point readings cover a different period from the 00–18Z basin totals and are not necessarily independent of Pass 2. They are a concrete reason not to attribute the response contrast to soil moisture alone.

## How we chose the comparison

The [matching rules](comparison/protocol.md) were fixed before inspecting peak contrasts. The USGS metro search found 45 candidate stream gauges with published drainage areas of 5–200 mi²; 21 had discharge-series metadata spanning the event. Five were excluded because upstream polygon area differed from the published area by more than 20%; six others had observational gaps larger than 30 minutes. Ten eligible basins received at least two inches with complete numerical rain coverage. Of 45 possible pairings, **five pairs** (seven distinct basins) passed the primary area, storm-total, burst-depth and upstream overlap screens. Seven passed the looser sensitivity check. The featured pair had no overlap and the closest match using only the three input measures. All [pairings and exclusions](comparison/pairs.csv) are available; one other retained station's peak was estimated, whereas both featured peaks were approved and unflagged.

**How far the wetness result carries:** the basin with wetter modeled soil had the larger specific flow increase in all five matched pairs. They share a storm and sometimes a gauge. Across *all ten* basins (rain exposure no longer held similar), the rank correlation with specific peak increase was +0.95 for peak 15-minute basin rainfall, +0.92 for total rainfall, and −0.41 for modeled saturation. These are descriptive checks, not forecast skill. Don't rank the entire metro by soil moisture alone or tune weights to this case. [Ordering checks](comparison/ordering.json).

## What holding a rain cue would cost the desk

Over the fixed metro search box, 06:00–15:59Z, we checked each minute against only MRMS quarter-hour frames already archived. A burst means ≥0.25 inches in 15 minutes; age is measured from its valid ending time. Each of the 2,600 study cells was usable for all 600 minutes. Here, workload is the fraction of **cell-minutes** highlighted, not a count of alerts or false alarms. Report coverage uses the first retrospective report time per distinct rounded location in this box and interval. Warnings use the version in force at each minute.

| What is highlighted | Fraction of study cell-minutes | Report locations highlighted at stated time | 15 min before stated time |
|---|---:|---:|---:|
| Qualifying rain in latest available field | 15.6% | 4/22 | 6/22 |
| Qualifying rain in previous 30 min | 21.0% | 6/22 | 9/22 |
| Qualifying rain in previous 60 min | 31.9% | 12/22 | 12/22 |
| Active official flash flood warning | 64.9% | 22/22 | 22/22 |

A one-hour memory roughly doubled the displayed footprint and still missed ten of the 22 locations at their stated impact time. All 22 were already warned 15 minutes before their stated times. The case supports showing **age since intense rain** with a continuous ground-context layer; it does not demonstrate added warning lead time or justify a new automatic notification. In the broader radar crop, 34 distinct locations illustrate a similar age effect (5/34 still active, 17/34 within 60 min). Do not mix those denominators with the smaller workload box. [Minute counts](comparison/minute-workload.csv) · [Point checks](comparison/report-cue-check.csv) · [Neighborhood and higher-threshold sensitivity](rain/report-rain-sensitivity.json).

## Which timestamps can support a desk decision?

- [Antecedent conditions](ground/README.md): the 00Z NWM analysis object was archived at 00:48:13Z. Five complete previous days of MRMS rainfall have defensible pre-event archive times. Use 2019 legacy NLCD for static cover. The H9 view is always available, including negative or missing forecast surplus.
- [Observed rain](rain/README.md): radar-only 15-minute fields posted about four and a half minutes after valid time. The event-total multisensor Pass 2 is hindsight verification. [Impacts and warning polygons](impact/README.md) use the issue time of the actual bulletin and updates, including the 08:36Z emergency and later downgrades. A reported impact time is separate from its first publication.
- [Forecast and guidance](forecast/README.md): for 03–09Z, **all** raw HRRR total-precipitation cells in the forecast study rectangle were below nominal six-hour FFG, and none of the phase/land-screened cells had positive surplus. At Lambert: 1.15 in forecast, 4.13 in guidance, 4.52 in verifying MRMS. The HRRR source was archived before the forecast window, but the 00Z FFG file's archive timestamp is the following day. The replay labels this comparison historical; it **cannot certify** which FFG an on-duty forecaster actually had. Categorical precipitation flags also remove much of Sugar Creek from the rainfall-only signed field; a masked pixel is not a negative surplus.
- [USGS discharge](gauges/README.md): all gauge samples describe measured response at valid time; the retrieved approved record does not establish the time it first reached a forecaster. View hydrographs as retrospective verification, not alert triggers or street-level observations.

## Use and next test

In the desk replay compare the two ground fields and follow rainfall from 08:35 to 08:36Z as the emergency is issued. Switch from current accumulation to burst age; then inspect the outlet hydrographs. Reports and the outcome comparison have different clocks from issued warnings. The [NWS St. Louis event review](https://www.weather.gov/lsx/July262022Flooding) describes the larger storm and the impacts along the I-70/I-64 corridors.

**Recommendation:** carry the continuous ground layer, current rainfall, age of the last burst, and independently observed stream response forward. Before testing a notification, freeze these same rules for a set of independent wet shifts selected by rain coverage and gauge availability, before inspecting responses or reports. Include shifts with measured modest responses, record actual first receipt of FFG and gauges, and compare area-time burden and misses against existing warnings and a rainfall-only display. Do not infer false alarms from the unreported part of a map. Research only; no live alert or scheduler.

The component directories contain original source URLs, archive/revision information and reproducible scripts. With Python, NumPy/SciPy, Matplotlib, GDAL/OGR and the included inputs: `python comparison/match.py`, `python comparison/workload.py` and `python comparison/compare_evidence.py` reproduce the selection, footprint and plotted comparison. The viewer has its own [build and verification files](desk/).
