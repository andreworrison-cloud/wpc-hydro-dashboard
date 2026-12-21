# H9 • From a national moisture scan to a gauged watershed

[Private atlas](https://h9-basin-atlas.aorrison.chatgpt.site) · [Oregon figure](oregon.png) · [Seven candidate windows/locations](opportunities.csv) · [Historical basis](cases.csv) · [Replication](METHODS.md)

**The December case is a forecast, not an observed flood.** The 06–12 UTC 18 December 2026 example in the Oregon Coast Range was chosen before its outcomes. This record is a fixed desk study. It cannot establish workstation receipt, real-time lead, likelihood of flooding or performance of an alert.

![Same upstream outlines on the December 17 moisture field and the December 18 WPC and NDFD forecasts.](oregon.png)

## Where to focus

The strongest retained nine-point example centered in Tillamook County. Median six-hour QPF was **1.10 in WPC / 0.99 in NDFD**. Rain signals and both forecasts met the 0.40 in search criterion at all nine points. These point medians do not describe either entire upstream basin.

| Upstream drainage | Shallow RSM | 24 h Δ | Deep 7 d Δ | WPC | NDFD | Earlier RFC 6 h FFG | WPC minus earlier FFG |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [Wilson near Tillamook](https://waterdata.usgs.gov/monitoring-location/USGS-14301500/) | 81.0% | +8.4 pp | +4.0 pp | 1.06″ | 0.94″ | 6.97″ | −5.91″ |
| [Trask above Cedar Creek](https://waterdata.usgs.gov/monitoring-location/USGS-14302480/) | 83.1% | +10.2 pp | +5.5 pp | 0.99″ | 0.92″ | 6.81″ | −5.81″ |

The SPoRT-LIS shallow layer is 0–10 cm; the deep change is the native 0–200 cm product. Both are valid **17 Dec 00Z**, 30 hours before the forecast starts. Changes are percentage points. Forecasts are WPC 18 Dec 00Z and NDFD 01:30Z. The RFC field obtained at 01:35:06Z has a 00Z reference and 06Z GRIB end; its duration matches but its interval precedes the 06–12Z forecast. Do not interpret the subtractions as an in-window exceedance test. Values are calculated before rounding. A small or negative difference does not remove ground information.

The two adjacent, non-overlapping catchments offer a check on response to roughly an inch of forecast rainfall over wet ground. The Wilson has slightly more forecast rain; the Trask shows greater antecedent wetting. These are larger coastal drainages, not substitutes for a short, intense urban burst or a postfire debris-flow study. Storm duration, additional rain, snow storage, routing and differences in the drainage geometry can affect the outcome.

**Fixed check after the event:** compare 06–12Z MRMS MultiSensor Pass 2 and 12–18Z follow-on rainfall to the two forecasts; retain USGS discharge through 18Z relative to the 03–06Z baseline. Record area-normalized peak change, its time and the largest observed one-hour rise. Flag gaps, estimates and provisional values. No reported impact is inferred from a stream rise. [Outcome code and time gate](verify_oregon.py) · [Area and source checks](oregon-audit.json). There is no new live shift, scheduler or operational publisher here.

## What to try in the atlas

1. **U.S. overview.** Compare relative moisture with 24-hour wetting and seven-day deep change. Zoom or click to inspect the original grid. Gray denotes unavailable data, not dry soil. The dated map is not a national probability model.
2. **Forecast cases.** Compare the nine dots with the two watershed outlines near Tillamook, then inspect Skamania or Linn County. These are separated examples of overlapping search boxes, not seven independent storms.
3. **Basin replay.** In Charlotte on 9 May 2025, compare Paw Creek at 00:35Z and 02:50Z. The 00:30Z quarter (0.55 in) entered the archive at 00:34:15Z. Compare the short burst memory with the continuing three-hour total. In St. Louis on 4 April, look at Coldwater Creek, then reveal later evidence. The Richmond Heights report occurred at 22:23Z but the archived bulletin is 00:54Z the following day. A report location need not lie inside any sampled drainage.

## Can the ground fields transfer between metros?

Use the [Charlotte](../charlotte-shifts/README.md) and [St. Louis](../silent-shifts/README.md) archived cohorts. These are 12 rain-selected six-hour shifts, 20 gauges and 120 basin–shifts. They are not new independent trials. **111** have usable approved stream responses. **101** have at least 90% shared forecast and guidance area; all 101 signed basin differences are negative. Keep all other 19 as unknown. Forecast coverage is not required for the separate response analysis. The dashboard cannot use forecast surplus to gate susceptibility.

Train in one metro, evaluate only in the other, then reverse. Each cell below is mean absolute log-response error (lower is better) / median within-shift Spearman rank correlation (higher is better). These fits use **completed storm** radar rainfall. They are a diagnostic of geographic transfer, not a test of forecast lead or evidence of predictive skill. [Per-shift results and sensitivity analysis](transfer.csv).

| Held-out metro | Usable | Rain and burst | + soil saturation and built cover | + mean slope |
| --- | ---: | ---: | ---: | ---: |
| Charlotte | 52 | 0.697 / 0.421 | 0.675 / 0.508 | 0.823 / 0.560 |
| St. Louis | 59 | 1.009 / 0.552 | 0.865 / 0.352 | 0.860 / 0.455 |

Soil and built cover reduced mean magnitude error in both directions but degraded the median St. Louis ranking. Excluding estimated or end-window peaks leaves 98 observations; St. Louis ranking then improves from 0.645 to 0.704 with these fields. Slope materially worsens Charlotte magnitude error in both versions. Keep the predictors visible and separate. The small number of storms, repeated drainages and changes under exclusions do not support fixed national weights.

[Earlier Atlanta case](../atlanta/README.md) · [Postfire intensity evidence](../postfire/README.md) · [Original Dec 14 shift](../receipt-trial/results/20261214/README.md) · [Independent gauge timing run](https://github.com/andreworrison-cloud/wpc-hydro-dashboard/actions/runs/50197891085)
