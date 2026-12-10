# Hydro Dashboard: H9 and forecast rainfall surplus | December 10, 2026

**What is operational.** Dashboard Utilities → Map Reference Overlays → **River Forecast Center (RFC) Boundaries** is the reference-layer change ([PR 41](https://github.com/andreworrison-cloud/wpc-hydro-dashboard/pull/41)). [Compare basemaps](rfc-overlay-review.jpg) or inspect the [live browser check](rfc-live-verification.json). The research below does not create dashboard layers, scores, alarms, or scheduled jobs.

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

1. Replay the [Atlanta December 4 flood reports](forecast-surplus/observations/atlanta_seed.csv) against disjoint pre-event forecast cycles, with a nearby comparable heavy-rain area whose hydrologic response can be checked. The selected event has independent time and location evidence. Include windows in which little or no rapid response is documented only with defensible observation coverage. Record event type and timing from reports and gauge rise; absence of reports alone cannot establish a non-event. Keep honest misses, including model-QPF misses. Freeze the data as they were available to the desk.
2. Build a regional three-panel timeline: pre-rain susceptibility components, observed 15–60 min rain rates, and forecast surplus/arrival windows. For a short-fuse example, prioritize contributing small basins over an HUC8-wide highlight. Add burn severity and derived runoff/drainage attributes only where numerical source and coverage are known.
3. Test whether the components add value beyond rainfall-only and RFC guidance, across wet rural, urban and steep/post-fire settings. Track time to first cue, misses, false cues per shift, spatial displacement and missing coverage. Keep separate inputs for antecedent sensitivity and rainfall triggering so a model QPF miss cannot erase meaningful ground sensitivity.
4. In a silent desk trial, log cues with source ages, trigger, footprint, lead time and expiry. Decide publish/hide thresholds, persistence, and alert burden from replay and desk feedback. Promote only after review, with atomic updates, explicit expiry and one scheduler. NASA's [NLDAS-3 status](https://ldas.gsfc.nasa.gov/nldas/v3) identifies forcing as available and land states as expected; H9 can be evaluated now without treating forcing as soil moisture.
