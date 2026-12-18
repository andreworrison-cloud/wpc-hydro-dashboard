# Hydro Dashboard: H9 and forecast rainfall surplus | December 10, 2026

**What is operational.** Dashboard Utilities → Map Reference Overlays → **River Forecast Center (RFC) Boundaries** is the reference-layer change ([PR 41](https://github.com/andreworrison-cloud/wpc-hydro-dashboard/pull/41)). [Compare basemaps](rfc-overlay-review.jpg) or inspect the [live browser check](rfc-live-verification.json). The research below does not create dashboard layers, scores, alarms, or scheduled jobs.

**Dec 18 two-part research desk:** [Interactive landscape and rainfall viewer](h9-desk-v2/H9-Landscape-Rainfall-Desk.html) (download HTML) · [Case map comparison](h9-desk-v2/desk-preview.jpg) · [Methods and new forecast/gauge verification](h9-desk-v2/README.md). 114 monitored drainages, 37 frozen shifts, synchronized ground and rainfall maps; 110 HRRR windows, late FFG review only.

**Dec 18 forward-year geographic transfer:** [2026 new-region verification](h9-forward/README.md) · [Case maps](h9-forward/independent-rain.jpg) · [Zion gauge hydrograph](h9-forward/zion-hydrograph.jpg). Four flood periods, one calendar comparison, 19 new basins; approved-only ranking unavailable. Provisional sensitivity supports keeping rainfall durations separate; direct gauge rainfall comparisons retained.

**Dec 18 independent event research:** [2024 flood-case and scale validation](h9-independent/README.md) · [Six rainfall maps](h9-independent/independent-rain.png) · [White Marsh case hydrographs](h9-independent/white-marsh-preview.png). Four documented flood periods plus two calendar comparisons; approved 30/60-minute stream responses, public impact and warning linkage, no new operational weights.

**Dec 18 multiscale research:** [Small catchments, HUC12 framework and interaction validation](h9-interactions/README.md) · [Geographic preview](h9-interactions/multiscale-preview.png) · [Rank comparison](h9-interactions/interaction-preview.png). 95 monitored drainages, 540 HUC12s; 320 paired context units. The exploratory combined model does not transfer consistently; keep separate ingredients.

**Dec 18 geographic prototype:** [Open the H9 watershed explorer](geographic-prototype/H9-Watershed-Explorer.html) (download and open locally) · [Map preview](geographic-prototype/watershed-preview.png) · [Next-hour response check](geographic-prototype/rank-preview.png) · [Research methods and coverage](geographic-prototype/README.md). Six regions, 79 watersheds, 26 retrospective shifts; separate ground and rainfall components. No operational score.

**Dec 18 extension:** [Independent Blue Ridge and west-central Florida test](upstream/README.md) · [Duration-matched forecast surplus](surplus-windows/README.md) · [Independent Bond Fire rainfall-reference check](postfire-inventory/README.md). Preserve separate ingredients and signed surplus; geographic ranking and postfire references require more verification.

**Dec 18 research:** [Testing four new metros, the Kansas City rainfall sequence and South Fork basin references](transfer/README.md). [Regional comparison](transfer/transfer.png) · [Rain and hydrographs](transfer/kansas-city.png). Retrospective stream responses only.

**National research update • Dec 17 ET:** [Six major flash floods, seven rain opportunities and the independent postfire checks](national/README.md). [Rain maps](national/six-events.png) · [Sampled river rises](national/river-rise.png) · [Completed gauge timing test](national/gauge/README.md). The original South Fork area discrepancy is examined in the [Dec 18 audit](transfer/METHODS.md#postfire-identity-check).

**Atlanta replay completed:** [Read the case and open the desk replay](atlanta/README.md). Antecedent data, two pre-impact forecast cycles, time-stamped MRMS rainfall and FLASH, two USGS gauges and NWS warnings are paired with ten verified report locations. The display keeps H9 visible for negative forecast surplus.

**St. Louis matched-basin replay completed:** [Compare the hydrographs, H9 fields and cue workload](st-louis-matched/README.md). Two upstream drainages matched on size and rain had a fivefold difference in peak response. Across the metro, the one-hour rainfall memory roughly doubled the geographic workload relative to the latest radar field; every sampled impact location was already warned.

**Six-shift silent trial completed:** [Explore the six wet shifts, stream responses, and cue workload](silent-shifts/README.md). On 59 usable gauge–shift observations, adding soil moisture and imperviousness to a simple rainfall model did not reduce held-out flow-magnitude error. The hour-long rain history roughly tripled mean map coverage and retained two of three documented flash-flood locations; both were already warned. The first real collector timestamps are logged separately.

**Charlotte–Mecklenburg six-shift trial completed:** [Open the desk replay and case verification](charlotte-shifts/README.md). Continuous one- and three-hour rainfall showed accumulation after a recent burst disappeared, but did not reliably rank the next hour’s creek rises. A separate June flood underscores the need for actual receipt clocks before evaluating lead.

**December 14 wet-weather shift completed:** [Charlotte and St. Louis results](receipt-trial/results/20261214/README.md) · [Timing experiment and retrospective discharge outcomes](receipt-trial/gauge-timing/README.md). Both metros had 72 valid decisions and full FFG availability. No hourly USGS baselines met the prospective age limit. The later verification sample is kept separate from the desk history. No positive wet-clock footprint or verified report target to score.

## Four basins at 00Z: where is the ground sensitive?

[View the basin maps](wetness/h9-basin-components.png) · [Data, coverage, and reproducible methods](wetness/README.md) · [Independent NWM cross-check](wetness/matched_nwm.json)

The component maps are native numerical extracts of SPoRT shallow/deep RSM and change, and MERIT slope. We compared NWM 0–40 cm saturation at the same valid time on the same four USGS HUC8 footprints, preserving its separate depth and definition. These are examples large enough to inspect source coverage. An HUC8 average can hide a small responding tributary or an urban drainage; it should not be the unit of a flash-flood alert.

| HUC8 | SPoRT shallow RSM | Shallow 24 h Δ | Deep 7 d Δ | Valid SPoRT area | NWM saturation |
|---|---:|---:|---:|---:|---:|
| Los Angeles | withheld | withheld | withheld | 29.1% | 68.7% |
| Truckee | 63.3% | +0.4 pp | +0.2 pp | 91.0% | 46.9% |
| Middle Pearl–Strong | 52.8% | +0.01 pp | +7.8 pp | 92.6% | 73.1% |
| Alafia | 33.1% | −1.8 pp | −2.2 pp | 99.3% | 59.1% |

RSM means describe valid mapped area only; pp = percentage points. NWM covers 98.3–100% in these basins and is displayed independently. Never fill a missing SPoRT patch with NWM or average the two percentages. For Truckee in December, a soil-only map cannot separate rain-driven response from snow or frozen ground.

## Burned watersheds: what rainfall feature can change the outcome?

[Dixie Fire case figure](postfire/dixie_case.png) · [Gauge comparison and field evidence](postfire/README.md). A same-burn-area comparison distinguishes long-duration rain and a short intense burst. The lower-total June storm produced debris flows at two small drainage outlets. The October storm did produce a hydrologic response, so it is not a flash-flood-negative control. This is published case evidence; it does not establish a new rainfall threshold. Couple reviewed severity, recovery and upstream burned fraction with measured subhourly intensity and a drainage outlet; WFIGS perimeter alone is insufficient. Keep debris-flow classifications and ordinary flood observations distinct.

## Forecast rainfall surplus: how much rain is forecast above current guidance?

[Forecast examples, maps, source times and grid comparison](forecast-surplus/README.md). Use HRRR as the first deterministic arithmetic test while retaining existing HRRR/RRFS diagnostic suites. Future comparison with RRFS should use identical verification support. The signed field, in inches, is forecast precipitation over an explicit 1-, 3- or 6-hour window minus RFC guidance for that same duration. This version freezes the FFG available before the forecast window and keeps the model cycle, reference time, snapshot and decision cutoff separate. Endpoint precipitation-type screening is a winter limitation; it cannot prove the whole hour was liquid. These maps do not predict that FFG stays constant physically or that flooding will occur.

Read the [independent MRMS and gauge evidence](forecast-surplus/observations/README.md). Across four 2026 runs, none of the twelve windows had positive surplus on eligible land. The November 21 raw maximum fell on water: HRRR 5.6604 in, FFG 3.8730 in and verifying MRMS Pass 2 only 0.339 in. Some coastal FFG cells have finite values over water; apply an explicit land mask. The [December 5 Louisiana map](forecast-surplus/dec05/louisiana-paired-fields.png) shows why examining the QPF and FFG together is useful even when their difference is negative.

**A forecast miss during known inland flooding.** The [St. Louis–Lambert replay](forecast-surplus/st-louis/README.md) samples a location chosen in advance in the July 26, 2022 flood. HRRR forecast 1.15 in for 03–09Z; nominal six-hour guidance was 4.13 in (surplus −2.98 in), while verifying MRMS estimated 4.52 in. Do not use a negative forecast surplus to mask H9. The IEM archive establishes only the nominal FFG reference time, not receipt before 03Z: this is a retrospective diagnosis, not a certified real-time decision replay.

## Next desk experiment and promotion criteria

1. The [December 4 Atlanta replay](atlanta/README.md) and [July 26 St. Louis matched-basin replay](st-louis-matched/README.md) are complete. The wettest matched basin is not invariably the one with the most impervious cover. Compare source-specific components, never turn a smaller stream response into a no-flood label, and keep H9 visible for negative or unavailable forecast surplus.
2. The [St. Louis](silent-shifts/README.md) and [Charlotte–Mecklenburg](charlotte-shifts/README.md) six-shift silent evaluations are complete. Let forecasters review continuous 1- and 3-hour observed rain alongside 15-minute burst history and antecedent fields. Next, qualify the separate gauge check on the intended runner, then target a stronger convective shift and match impacts to recorded decision clocks. Keep coverage gaps unknown. The earlier collector test was a spot check, not continuous surveillance.
3. Test whether the components add value beyond rainfall-only and RFC guidance, across wet rural, urban and steep/post-fire settings. Track time to first cue, misses, false cues per shift, spatial displacement and missing coverage. Keep separate inputs for antecedent sensitivity and rainfall triggering so a model QPF miss cannot erase meaningful ground sensitivity.
4. In a silent desk trial, log cues with source ages, trigger, footprint, lead time and expiry. Decide publish/hide thresholds, persistence, and alert burden from replay and desk feedback. Promote only after review, with atomic updates, explicit expiry and one scheduler. NASA's [NLDAS-3 status](https://ldas.gsfc.nasa.gov/nldas/v3) identifies forcing as available and land states as expected; H9 can be evaluated now without treating forcing as soil moisture.
