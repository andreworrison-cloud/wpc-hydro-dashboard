# Dixie Fire • two storms at the same burn scar

**H9 post-fire component case card · 10 December 2026.** Independent field evidence makes this a useful check on a proposed short-duration rainfall trigger. It does not validate national flash-flood skill.

![October had higher rain totals at both gauges; the June storm had the highest 15-minute rainfall rate at Chips.](dixie_case.png)

In the North Fork Feather River Canyon of California, the October 23–25, 2021 atmospheric river delivered **258.6 mm** at Chips. The peak 15-minute rainfall rate was **16.8 mm/h**, equivalent to **4.2 mm in 15 minutes**. At Murphy Creek the survey found a sandy streamflow deposit. The investigators interpreted it as flow that exceeded culvert capacity and overtopped the highway. Treat this as a contrasting hydrologic response, not a no-flood case.

On June 12, 2022 Chips measured only **33.4 mm** over the storm, yet its peak 15-minute rainfall rate reached **39.2 mm/h** (**9.8 mm in 15 minutes**). Investigators documented runoff-generated debris flows at **Murphy Creek (~4 km²)** and **Opapee Creek (~2 km²)**. Chambers, only 7 km from Chips, reported **12.0 mm/h** peak 15-minute rate. The gauges bracket the study reach; neither reading represents a watershed mean. No precise time of debris-flow onset is assigned here.

| Event | Gauge | Storm total (mm) | Peak 15-minute rate (mm/h) |
|---|---|---:|---:|
| October 23–25, 2021 | Chips | 258.6 | 16.8 |
| October 23–25, 2021 | Chambers | 222.2 | 14.4 |
| June 12, 2022 | Chips | 33.4 | 39.2 |
| June 12, 2022 | Chambers | 12.8 | 12.0 |

**H9 review test.** In a replay, inspect whether severity and terrain identify the small drainages, and whether observed short-duration rates distinguish the June burst from the longer October rain. Retain both streamflow/flood and debris-flow outcome fields. Inspect the spatial footprint and quality of radar coverage, particularly the localized June burst. Soil wetness, fire age/recovery and storm structure can differ between these dates; the comparison does not isolate a causal burn effect. No national threshold, score or forecast probability follows from these two cases.

**Evidence and replication.** The four measurement summaries above are transcribed from sections 3.1–3.2 of [Thomas et al. (2023)](https://doi.org/10.1029/2023GL103645); Figure 4 distinguishes October streamflow deposits from June debris flows. Running `python compare_storms.py` (Matplotlib) on the companion CSV recreates the figure and converts published peak rates to 15-minute depths. Storm-total periods differ from the fixed 1-, 3-, and 6-hour forecast-surplus windows.

The [USGS data release](https://www.usgs.gov/data/field-verified-inventory-postfire-debris-flows-2021-dixie-fire-following-a-23-25-october-2021) (DOI: 10.5066/P9YPX1BM) identifies four gauge CSVs, an inventory and README. The ScienceBase file endpoint returned HTTP 403 from this execution environment. **Raw time series and outlet inventory have not been independently decoded here; no peak UTC timestamp or hydrograph is claimed.** To reproduce from raw gauges: retrieve the four named files and README, confirm the time zone and tip/accumulation conventions, sum rainfall within the documented storms and compare rolling 15-minute accumulations times four with the rates above. Record each peak window including ties. Match outlet observations using the release inventory rather than a nearest-town label.

For extension across additional fires, the [USGS surveyed runoff-generated debris-flow inventory](https://doi.org/10.5066/P1R9VXC4) distinguishes verified occurrences from observed absence of debris flow; a zero there is **not** evidence that a flash flood did not occur. Cases used for tuning must not also be counted as independent validation of post-fire thresholds.
