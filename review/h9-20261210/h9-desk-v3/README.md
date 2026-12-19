# H9 paired model research desk v3 | 19 December 2026

**Research only.** The ground susceptibility map remains independent of forecast forcing. This expands the v2 desk from 37 to 39 frozen shifts, 10 to 12 regions, and 114 to 125 region/site entries. Four shifts (Pittsburgh, Zion, Los Angeles/Ventura, Atlanta) have paired HRRR/RRFS numerical fields; the remaining cases explicitly show unavailable RRFS. The December cases are post-implementation era (NWS [SCN 26-47](https://www.weather.gov/media/notification/pdf_2026/SCN26-47_Retirement_of_NAM_SREF_HREF_HiresW_NAM_MOS_aad.pdf), November 3). Atlanta is a previously studied H9 storm, but independent of the original two-model cases. Los Angeles/Ventura is a new retrospective event selected on documented warnings before model examination, not an independent prospective trial.

**Desk controls:** select HRRR or RRFS for rainfall and signed nominal QPF minus FFG; select HRRR / RRFS comparison for the difference (RRFS minus HRRR) and four-way guidance agreement. These are deterministic comparisons, not probabilities. Durations are 1, 3 and 6 h with identical contiguous windows. Common-support comparison uses only the two forecast masks (and FFG for the categorical comparison); the later MRMS observation never masks the actual forecast display. Keep nominal FFG, Pass 2, report markers and stream response in Later review; missing or negative surplus never suppresses the left map. Soil or burn data gaps remain unknown. In the LA default view, use the mean slope fill and recent radar. Atlanta has previous independently sampled NLCD imperviousness; other ground fields not newly recovered are missing.

## December numerical checks

Both model runs within each case share the same initialization; hours are direct APCP one-hour accumulations, not differenced totals. Native fields are nearest sampled on the 0.01-degree MRMS lattice. Land and both endpoint phase fields screen out mixed/frozen or precipitation without endpoint rain evidence; this is conservative and not proof of all-liquid precipitation. The displayed/verified counts are spatial lattice cells, not independent events. Independent verification additionally takes the intersection with valid later MRMS (radar-only 15-minute accumulation for 1/3 h, both radar-only sum and multisensor six-hour Pass 2 for 6 h). Require >=90% basin area support, no fill of missing pixels. Report locations are point samples, not verified source catchments. Evaluation excludes warm-up and later reports; no instantaneous alert or lead inference.

| Six-hour common support | LA 01 Dec 12–18Z | Atlanta 04 Dec 17–23Z |
|---|---:|---:|
| Model cycle UTC | 06Z | 15Z |
| HRRR mean / MAE (in) | 1.85 / 1.01 | 0.75 / 0.38 |
| RRFS mean / MAE (in) | 1.92 / 1.12 | 0.35 / 0.42 |
| MRMS Pass 2 mean (in) | 1.43 | 0.64 |
| Common eligible cells / full rectangular grid | 12,936 / 15,500 | 3,935 / 13,775 |
| HRRR / RRFS above nominal FFG | 2,446 / 2,615 | 0 / 0 |
| Either / both above | 4,373 / 688 | 0 / 0 |
| Observed above nominal FFG | 1,095 | 0 |
| Observed above hit by HRRR / RRFS / either / both | 54 / 5 / 59 / 0 | 0 / 0 / 0 / 0 |

![Common-support six-hour maps and later reports](december-comparison.jpg)

LA is an informative displacement failure. Both models had a wet mean bias but missed the westward observed core; overlap of the two above-guidance areas did not identify any observed above-guidance cells. Of 28 in-window flood/debris-flow report entries in the box, 27 were on valid six-hour comparison cells, 3 above FFG in HRRR and 1 in RRFS. The 06Z FFG snapshot was modified **02 Dec 19:40Z**, long after the event: all surplus results are nominal, not a replay of available guidance. The original [14:36Z Sandy warning](https://mesonet.agron.iastate.edu/wx/afos/p.php?e=202612011436&pil=FFWLOX), [15:15Z Eaton warning](https://mesonet.agron.iastate.edu/wx/afos/p.php?e=202612011515&pil=FFWLOX) and [19:43Z later warning](https://mesonet.agron.iastate.edu/wx/afos/p.php?e=202612011943&pil=FFWLOX) are archived privately.

Atlanta has a major phase/support gap: HRRR 13,426 eligible cells, RRFS 3,971, paired 3,935 (28.6% of the fixed rectangle); 4 of 10 in-window report entries on shared support. Paired basin coverage is only 10.21% at Peachtree and 25.41% at Nancy Creek, so no paired six-hour basin amounts are shown. The original 15Z H9 replay used the **16Z** published FFG generation (underlying nominal 12Z reference), locally captured by its publisher at 16:51:10Z on Dec 4. The initial 13Z attempt was the other replay's reference and IEM returned 404. Corrected to the original frozen 15Z replay using hash-matched preserved bytes, before calculations. The correction and original source are recorded separately. All model modification clocks precede shift start, but archive clocks are only proxies, never WPC workstation receipt. No later fields are backdated. The December result expands cases, not predictive skill; no threshold crossing in the Atlanta common region does not imply no flash flood.

## Short-duration and steep-drainage investigation

LA discharge query returned 18 reporting sites, 12 within the 0.5–200 mi² metadata screen, 9 with acceptable full polygon extent and <=15% area disagreement (3 exclusions retained). Nine have complete Pass 2 coverage; all retained discharge observations are provisional. Several stations are at/below dams: no unregulated-response inference. Static NASA-distributed MERIT 1 km slope was read separately from the NLDAS-3 static file; this does not imply availability of dynamic NLDAS-3 moisture.

| Basin | Area mi² | Mean slope % | 15 / 30 / 60 / 180 min radar peak (in) | Six-hour Pass 2 in | Max 60 min rise cfs/mi² |
|---|---:|---:|---|---:|---:|
| Big Rock Creek | 22.9 | 15.39 | .046 / .084 / .159 / .425 | 1.20 | 9.78 |
| Arroyo Seco | 16.0 | 12.98 | .056 / .101 / .196 / .470 | 1.04 | 2.41 |
| Santa Paula Creek | 38.4 | 12.68 | .149 / .257 / .466 / .972 | 2.29 | 27.89 |
| Fullerton Creek below dam | 4.94 | 1.72 | .045 / .083 / .105 / .168 | .29 | 3.91 |

These are different-duration **basin-average radar** maxima and may have different ending times. Santa Paula reached 2,050 cfs in-window at 14:15Z from 419 cfs at start; its strongest 60-minute increase ended 13Z. Big Rock peaked at 451 cfs in-window from 8.94 cfs and reached 573 cfs in the following six hours. Both peak timing and basin attributes matter, but these records do not calibrate thresholds. The only monitored sub-5 mi² candidate retained here is low-slope and regulated; we cannot establish small steep basin-specific skill from these gauges.

Seven LSR entries explicitly coded DEBRIS FLOW occur within the LA frozen box/window (two are close-in-time reports at the same Thousand Oaks location, do not count as independent events). For each, take only the last fully elapsed 15/30/60/180-min radar interval ending at/before report time; do not include partly elapsed quarters. Five of seven entries had the underlying 15/30/60-min archive modification clocks by the reported event time; these are still archive proxies. E.g., the two Thousand Oaks entries have 0.165 / 0.291 / 0.417 in radar-only at the same completed windows (15/30/60m), but the 14:31 entry preceded the quarter's archive modification. These are road-report cells, not source watersheds or gauge measurements. No USGS precipitation records returned; LA County's Eaton Fire gauge page identifies the station but its 15-minute table returned no rows (current view, not historical interval). The [USGS Eaton](https://doi.org/10.5066/P14EWYME) and [Palisades](https://data.usgs.gov/datacatalog/data/USGS%3A6838d17ed4be02592574719a) versions are official historical hazard assessments (Palisades DOI not used for numerical analysis; catalog ID 6838d17ed4be02592574719a). ScienceBase and older static paths returned 403; official GIS service timed out twice. No actual basin-specific threshold, burn severity, gauge intensity or recovery state has been assigned. The prior Bond and historical paired-duration evidence remains separate; keep 15/30-minute rainfall distinct from 1/3/6-hour FFG.

## Validation and next priorities

39 historical cases, 429 baseline duration/case combinations and every 132 paired case/model/window combination executed against the actual embedded JS in a minimal DOM harness; gates, no fallback, negative and missing surplus preserving ground, and provisional response isolation passed. A real Chromium run was attempted but the installed wrapper lacked `/usr/lib/chromium/chromium`; actual rendered map interaction remains a review item. Numerical metadata, raw hashes, original receipts where explicitly present, missing opportunities, report-point and basin ledgers retained. Figure inspected visually. No operational dashboard, publisher, alert, schedule or main branch changes.

Next: recover basin-specific USGS postfire GIS numerics and trusted time-resolved LA County gauges, cross-reference original surveyed debris-flow source catchments; add more independently selected operational-era storms including non-event controls, comparable phase support, and explicit storm/block stratification. Keep paired maps advisory in research; do not introduce thresholds, alert rules or skill claims.

## Review artifacts

- [Standalone interactive desk (private Drive; download and open locally)](https://drive.google.com/file/d/1cVDgolDkVWcbwg6Wyd97ybYu00b3x0h8/view) — SHA-256 `d2c942c30f18420527e44a9316de6ab7e98dcbdfbd125e63cd6659754f04114b`.
- [Full reproducible evidence archive (private Drive)](https://drive.google.com/file/d/1BEa5WtfYP_DPTaWVIUymx4kRb9hGAwdu/view) — SHA-256 `e6a1913a8730f92aa3a13369dca79315a562e4d132387e62dc6ad28663c9c29e` (40,665,524 bytes; Drive verified both hashes).
- [Source clocks](clocks.csv) · [Grid comparisons](comparison.csv) · [Basin comparisons](basin-comparison.csv) · [Report-point ledger](report-points.csv) · [Steep drainage observations](la-rises.csv) · [Debris report radar intervals](debris-report-radar.csv) · [Access gaps](postfire-access.json) · [Reproduction](reproduce.md).
