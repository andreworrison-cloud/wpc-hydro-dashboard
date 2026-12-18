# H9 | Which basin would we look at first?
**18 December 2026 • Retrospective research • Houston, Baltimore, Denver and Kansas City**

Keep short bursts visible alongside soil saturation and impervious cover. Together the two ground fields reduced error in the **size** of stream response in all four test metros. They sometimes put the wrong basin first. These results support showing the ingredients separately before assigning national weights.

[Regional figure](transfer.png) · [Kansas City rain and hydrographs](kansas-city.png) · [South Fork timing](south-fork-timing.csv) · [Reproduction and exclusions](METHODS.md) · [Checksums](SHA256SUMS)

## What transferred beyond Charlotte and St. Louis?

We selected 16 six-hour windows by rainfall alone, then evaluated 45 additional drainages. Of 180 possible basin observations, 157 passed stream quality checks. The primary comparison retained **125 observations across 43 sites** after setting aside maxima at the end of the record. Fourteen windows contained enough observations and variation to compare basin order.

| Inputs, added in sequence | Mean absolute error¹ ↓ | Median rank correlation ↑ | Largest rise placed first² |
|---|---:|---:|---:|
| Six-hour radar rain and largest 15-minute depth | 0.819 | 0.617 | 5/14 |
| Add earlier soil saturation and impervious cover | 0.717 | 0.664 | 7/14 |
| Also add mean slope | 0.686 | 0.599 | 8/14 |

¹ Error in log(1 + nonnegative peak discharge rise per square mile). Adding the two ground fields reduced this error **12.4%**, not a 12.4% change in flood probability or raw discharge.  
² Exploratory count among retained basins. The largest rise is a hydrologic response, not necessarily the location of the worst impact. The three comparisons use the same samples. The **completed** rainfall can include rain after the stream peak.

![Study regions, response errors and ranks for the same basin samples](transfer.png)

* **Where ranking broke down:** on June 27, 00–06 UTC, the ground fields shifted the top Baltimore choice from Bynum Run to Gwynns Falls. Bynum Run had **0.165″ in 15 minutes** vs **0.021″** at Gwynns Falls. Bynum's measured rise was 26.6 vs 0.8 ft³/s per mi². The more impervious, wetter drainage ranked seventh in the observations. The local burst deserved attention.
* **Where the selection was weak:** only 2 of 22 Denver basin observations had ≥0.20 in of six-hour Pass 2 rainfall. A wet airport did not guarantee wet upstream terrain. Across all four metros, restricting the sample to that rainfall level leaves 63 observations and only eight rankable windows. The first-place counts become **3, 5 and 5**. Slope adds no first-place gain there.
* **Why keep small responses:** 13 of the 125 signed changes were zero or negative. Dropping those would screen on the outcome. Neither a small response nor absence of a report is a verified all-clear.

[Window-by-window rankings](basin-ranks.csv) · [All sensitivity subsets](scores.csv) · [Individual estimates](heldout.csv) · [Observations, including exclusions](responses.csv)

## Kansas City | July 17, 2025

The [original pairing rules](matches.csv) accepted these two basins. The six-hour totals were close and the burst ratio just fit the 1.25 limit. Looking back another six hours changed the interpretation.

| Basin | Impervious | Earlier saturation | 00–06 UTC | 06–12 UTC | Strongest 1 h | Peak rise per mi² |
|---|---:|---:|---:|---:|---:|---:|
| [Adair Creek, MO](https://waterdata.usgs.gov/monitoring-location/USGS-06893830/) | 44.6% | 92.4% | 0.46″ | 3.08″ | 1.51″ | 226 ft³/s at 10:27Z |
| [Little Bull Creek, KS](https://waterdata.usgs.gov/monitoring-location/USGS-06914990/) | 12.7% | 55.6% | 2.12″ | 3.37″ | 2.15″ | 584 ft³/s at 11:15Z |

![Two pairs of basin-mean rain maps and the approved USGS hydrographs, shaded for the six hours being compared](kansas-city.png)

Little Bull Creek rose **2.58 times** as much per unit area. It had 1.66 inches more preceding rainfall and a 43% larger peak hourly depth. The earlier soil analysis was valid at 04 UTC, before the preceding rain period had finished. These are confounding differences, not evidence that impervious cover or wetness lowers response.

A public street-flooding report inside Adair was valid at 10:13 UTC but appears in a 14:26 UTC [EAX report archive product](https://mesonet.agron.iastate.edu/geojson/lsr.php?sts=202507170300&ets=202507181200&wfos=EAX). No corresponding in-basin flash-flood report was found at Little Bull in this search. Neither basin had a reporting USGS rain site inside the outline in the selected feed. Six-hour rain is MRMS MultiSensor Pass 2; shorter depths are radar-only. The approved observations are **discharge**, not rainfall.

[Basin summary](kansas-city.csv) · [Time series](kc-series.csv) · [Rain differences in all seven usable pairs](match-audit.csv)

## South Fork, New Mexico | July 8, 2025

The [previous area hold](../national/README.md#postfire-checks) led to a useful distinction. An angular grid-cell count with a constant nominal cell size reproduces all **192** listed areas within 0.024 m². The median area measured on the ground is about 83.5% of the listed value. This is a numerical explanation, not confirmation of the producer’s internal method. Keep both areas, and **do not rescale the original rainfall references**.

Only 89 drainages passed the additional identity, geometry and classified burn coverage checks for a research replay. Of those, 71 reached both duration references at some point, four reached only the 30-minute reference and 14 reached neither. These are rainfall comparisons across overlapping drainages, **not a count of debris flows**.

| Site | Basin mean / published 15-minute reference at 21Z | Basin mean / published 30-minute reference at 21Z | First sampled crossing, 15 / 30 min |
|---|---:|---:|---:|
| Perk Ridge (137) | 53.8 / 23.1 | 35.8 / 18.2 | 21:00 / 21:00 UTC |
| Upper Raven Trail (125) | 38.0 / 28.7 | 20.4 / 22.4 | 21:00 / 21:15 UTC |

Intensities are mm/h. At Upper Raven Trail the provisional point gauge already indicated 41.1 mm/h over 30 minutes at 21Z while the radar basin mean was still below the reference. Keep point observations and basin estimates distinct. The quarter-hour sampling cannot date the exact crossing, first receipt or impact. These [2024 assessment references](https://www.usgs.gov/data/2024-post-wildfire-debris-flow-hazard-assessments) have not been calibrated here for a 2025 storm or for present-day conditions.

[All 192 basins](south-fork-audit.csv) · [Two-site timing](south-fork-timing.csv) · [Earlier gauge and burn context](../national/README.md#postfire-checks)

## Next test

Use upstream rainfall to select additional mountain and low-relief cases, retain weak responses, and match on preceding six-hour rain and peak hourly depth as well as the burst. Freeze those rules before looking at new stream records. Verify postfire impacts independently by tributary and time. Keep the [Oregon forecast comparison](../atlas/README.md) fixed for its separate check after 22 UTC December 18. No operational weights, alerts or deployment.
