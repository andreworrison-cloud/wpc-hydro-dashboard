# Charlotte–Mecklenburg: what should a forecaster keep on the map?

**Keep continuous 1- and 3-hour observed rainfall next to the 15-minute burst history and antecedent susceptibility.** The longer windows showed where rain had accumulated after an intense pulse faded. They did not reliably identify which creek would rise most in the following hour. This is a silent research replay; it adds no automated cue or public layer.

[Download the interactive desk replay](shift-review.html) and open the HTML locally, or [view a screenshot](desk/charlotte-desk.png). Try the May 9 00Z shift, select Paw Creek at Wilkinson Blvd, then compare the prior-hour burst history and the 3-hour accumulation at 02:50Z. Choose completed-shift verification to inspect the later hydrograph. [Rain and streamflow figure](examples/rain-and-response.png) · [Two-metro comparison](comparison/metro-comparison.png).

### What changed at the desk

On May 9 the latest 15-minute radar estimate available at 00:35Z averaged 0.55 inches over Paw Creek. By 02:50Z none of the basin retained a qualifying quarter-inch burst from the preceding hour, yet 99.2% still showed at least one inch in three hours. Discharge was then 191 ft³/s; it reached 220 ft³/s at 03:10Z. A different case, Coffey Creek on April 7, illustrates why the colors should show actual depths: at 17:35Z none of the five display benchmarks marked the basin, despite 0.73 inches of basin-average radar rain and 0.89 inches at an interior gauge in three hours. Both cases are [documented against approved streamflow](examples/README.md); neither establishes a flood warning threshold.

| Average share of valid map area over time | Charlotte | St. Louis |
|---|---:|---:|
| Latest 15-minute burst ≥0.25 in | 1.07% | 2.25% |
| Such a burst in preceding 30 min | 1.65% | 3.56% |
| Such a burst in preceding 60 min | 3.23% | 6.83% |
| ≥0.50 in over 1 h | 2.29% | 6.14% |
| ≥1.00 in over 3 h | 2.61% | 5.49% |
| Additional share marked by either total outside 60-minute burst history | 1.82 points | 4.60 points |

The benchmark lines count the area a forecaster might inspect; they do not estimate probability, flooded area, or alarms. The six shifts in each metro were selected differently and use different map boxes. St. Louis rolling totals retained its two already-warned report locations and still did not cover Richmond Heights. [Underlying counts](evaluation/metro-comparison.csv) · [St. Louis report-point checks](comparison/stl-points.csv).

### What the six-shift sample can establish

We [froze six shifts](cohort/README.md) by six-hour MRMS Pass 2 rainfall over [ten nonoverlapping USGS creek drainages](basins/README.md) before looking at flow or impacts. The first qualifying 2025 shifts started April 7 12Z, April 10 18Z, May 2 18Z, May 9 00Z, May 11 06Z and May 13 12Z. A Charlotte Douglas airport screen alone would have missed three. Twenty local gauges supplied 118 of 120 complete approved totals. Radar and gauges did not always agree: on May 2, Long Creek averaged 0.45 inches by radar, while its three gauges measured 0.04, 0.06 and 0.39 inches.

Of 60 basin–shifts, [52 had approved streamflow](flow/README.md). The local held-out-shift analysis reduced mean absolute log error for peak flow increase from 0.78 to 0.61 when 1- and 3-hour peak rain were added to total and peak 15-minute rain; this uses completed-shift rain. At 312 basin–hours using only rainfall archived by the clock, median within-hour rank correlations with the *following* hour's flow rise were weak (0.12–0.16 across the four rainfall measures, 30 comparable clocks). Adding modeled soil saturation and imperviousness to the frozen St. Louis rain model improved average error only slightly in Charlotte, with three shifts better and three worse. The trial supports inspecting [ground conditions](ground/README.md), not weighting them into a hazard score. [Protocol](evaluation/protocol.md) · [held-out results](evaluation/scores.csv) · [hourly results](evaluation/hourly-summary.json).

There were [no archived in-box flash-flood reports or active flash-flood warnings](impact/README.md) in these six shifts; that does not establish no flooding. One areal Flood Advisory overlapped part of the last shift. All 23,165 eligible cell–shifts in the [nominal six-hour HRRR minus RFC guidance reconstruction](forecast/README.md) were negative; 2,185 others were masked. None of the nominal FFG snapshots met the live three-hour age limit or had verifiable original desk receipt. Susceptibility stays visible with negative or unavailable surplus.

### Separate June flood check: why receipt time matters

To check a documented flood without biasing the six shifts, we took the [first later reported event](positive-check/README.md) in the same box. In the June 13 00–06Z window, six gauges were reported above flood stage inside a flash flood warning. A seventh report, of Steele Creek flooding a mobile home park and road, was outside it. Only one of the seven locations had sufficiently fresh archived radar at the reported time; all five rainfall marks were present there. Fifteen minutes earlier none of the seven had usable radar. The six gauge reports first appeared together at 01:55Z. Freshness here means availability from the replay archive, not what an NWS workstation necessarily received. [Archive-clock and valid-time comparison](positive-check/rain/README.md). No detection rate or lead time follows from this selected event.

**Next desk test:** log actual first receipt for the radar and numerical RFC guidance during wet weather, then compare continuous rainfall, burst history and ground context against independent impact times on the same clock. Record unknowns explicitly and keep any alert decision separate from this display review.

**Reproduction:** [rain fields, archive clocks and cross-checks](rain/README.md), [selection and components](cohort/protocol.md), [browser checks](desk/README.md), and [evaluation and cross-metro scripts](evaluation/README.md). All inputs, outputs and review pages here are research artifacts.
