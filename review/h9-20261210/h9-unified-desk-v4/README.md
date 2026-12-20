# H9 unified research desk v4 — 19 December 2026 (EDT)

**Research, archived cases only.** 48 case selections, 17 regions and 977 displayed site entries (not independent cases or unique monitored locations). The desk connects four separate evidence streams: (1) landscape — NWM top-soil saturation, NLCD imperviousness, terrain and historical field-validated BAER soil burn severity; (2) historical postfire scenario and secondary duration-specific I50 reference where supported; (3) recent 15/30/60/180-minute MRMS rain, archived CDEC gauge intervals and HRRR/RRFS forecast forcing; (4) later streamflow, reports and independent study sediment evidence. No combined score, calibration, probability, live warning, or operational publisher.

[Standalone HTML desk](https://drive.google.com/file/d/1bRYUhZlIclzYGIAIOb1gEi0yHujayBE4/view?usp=drivesdk) — download and open locally in a recent browser supporting DecompressionStream. [Evidence ZIP](https://drive.google.com/file/d/1iWHKClcCCtD4JPUyi3YTXl32BK2rdnvu/view?usp=drivesdk) contains raw inputs, source metadata, original source hashes, full data and scripts. Both in private project Drive. SHA-256 in delivery.json, full ZIP internal archive.sha256. No sharing changes.

## Forecaster example: Eaton, 1 December 2026 12–18 UTC

Choose Eaton postfire basins, select official basin 1119 (PF-29410), choose HRRR or RRFS, 6 h ending +6, signed surplus. Later review enables nominal archived FFG and gauge evidence. At +150 minutes, choose 15 or 30 minute rain to see the matched point observations. In archived replay, forecast source file modification is gated and later FFG, gauges and impacts are not displayed as contemporaneous data. Landscape remains present regardless of positive/negative surplus.

| Selected evidence | Value |
|---|---:|
| Historical BAER moderate + high | 78.389% of total basin; 99.829% assessed |
| NWM top soil saturation (valid 10Z, object created 10:46Z) | 67.94599% |
| NLCD impervious / slope | 0.11077% / 11.65467% |
| Historical secondary I15 / I30 at modeled 50% probability | 17.629 / 13.960 mm/h |
| HRRR 6 h QPF / nominal FFG / surplus | 2.152 / 3.125 / −0.973 in |
| RRFS 6 h QPF / nominal FFG / surplus | 3.994 / 3.125 / +0.869 in |
| CDEC XWP / same MRMS point cell, end 14:30Z | 0.31 / 0.083 in (15m); 0.53 / 0.189 in (30m) |

Gauge ratios against the secondary references 1.79 and 1.93, point only. CDEC approval/receipt unknown. The matched gauge-radar differences are material, not a claim that radar is always low. Nominal FFG reference 06Z Dec 1, public archive modified Dec 2 19:40Z, so not eligible for replay or lead-time analysis. HRRR 06Z archived file 07:06Z; model archive times do not establish actual WPC receipt. Rain field is independent of later outcomes, neither forecast model is being ranked here. See unified-eaton.jpg for visual evidence.

## Burn severity and antecedent conditions

[Official BAER data](https://burnseverity.cr.usgs.gov/baer/) source ZIP URLs, imagery dates, publication dates and hashes archived. USDA Forest Service soil burn severity classes 1 very low/unburned, 2 low, 3 moderate, 4 high; 0 and 15 unknown/outside. Source raster native resolution Eaton 31 m (published 2025-03-25), Palisades 20 m (2025-07-10), Bridge 30 m (2024-11-18). Historical conditions; not current recovery, infiltration or rainfall-response measurement. Fraction of full drainage computed using supersampled native raster footprint; outside coverage remains unassessed. Withhold moderate/high basin percentage for <90% valid coverage; 47/59 Eaton, 175/198 Palisades, 436/562 Bridge pass (658/819 total). NLCD 2024 imperviousness populated on 819/819 original fire basins; slope 812/819. Display simplification only; full geometry for calculations. For Mississippi, new NWM data available but NLCD request exceeds capped extent, no new slope source; both explicitly missing. Existing views preserve their own original provenance.

NWM SOILSAT_TOP original Google Cloud object generation, MD5 and SHA-256 checked, valid and temporal dimension verified, raw 0–1000 scaled to saturation percent, projected fractional basin support. Five original source objects valid two hours before respective shift; object creation precedes each shift. Crops archived with checksums, source originals recoverable from saved generation. New 1000/1003 case/site rows meet 90% valid coverage (three Palisades coastal gaps). No inference of actual local receipt from archive creation. Prior six-hour rain missing in new cases remains unknown.

## Independent February 2025 outcome and January comparison

[Geyman et al. study dataset](https://doi.org/10.5281/zenodo.17836579) includes actual modified catchment polygons in a large GIS ZIP. Retrieved 850,442 bytes in four HTTP ranges, verified ZIP CRC for selected entries, no ETag available. 59 source features, 42 assigned to 25 measured drainage IDs, 17 unassigned; grouping by DB_ID joins every measurement. Areas differ from tabulated by up to 9.8%, consistent with distinct spatial masks; do not substitute for official basin geometry. Only 23/59 modified segments have IoU >=0.98 with official assessment, min 0.144697. The copied I15/I30 values independently match the secondary Eaton layer in all 59, but this is corroboration of provenance, not authoritative numerical threshold version verification. Official ScienceBase access still 403 from preceding research; do not transfer I50 to modified or aggregated study catchments. Four reported-volume/component sums materially differ; preserve reported and discrepancy columns, do not sum event volume.

[Chen et al. independent Bailey camera study](https://lamb.caltech.edu/documents/34170/Chen_etal_Landslides_2026.pdf) records Feb 13 camera observations at 13:29, 16:25 and 17:12 PST; frozen 21Z–03Z spans them. Jan 26–27 minor storm described without a Bailey debris flow; use same fixed clock, no verified universal absence of impacts. Frozen before numeric rainfall retrieval (frozen.json). 48 MRMS RadarOnly 15m + 2 MRMS 06H multisensor Pass 2 source products all valid; exact windows, native 0.01-degree grid, full common rain support in all 25 grouped catchments. Arithmetic mean of 25 six-hour basin means: Feb 1.309 in, Jan 0.134 in (not area-weighted). Bailey DB-4:

| Evidence | Jan 26 comparison | Feb 13 |
|---|---:|---:|
| NWM top soil saturation | 53.47% | 78.03% |
| Pass 2 six-hour rain | 0.109 in | 1.434 in |
| Radar 15-min maximum basin mean | 0.022 in | 0.111 in |
| Radar 30-min maximum basin mean | 0.043 in | 0.174 in |
| Storm sediment | Unknown for this comparison | 35,117 m³ |

Independent Chen study estimated Bailey 34,815 m³ and contextual rain intensity 32 mm/h (15 min, nearby gauge). These are separate measurement methods and the full-storm sediment outcome cannot be assigned to the selected six-hour screen. CDEC HEN and XWP historical requests returned headers only for both dates; XWP began Oct 2025. No recovered trustworthy matching 15/30-minute gauge series for these 2025 storms. Radar interval estimates are not gauge-corrected; 6h Pass 2 is a separate product with retrospective multisensor correction. No threshold verification on grouped geometries or estimate of sensitivity/specificity from this one study. See study-rainfall.jpg.

## Reproduction and verification
Unpack private evidence archive with directories intact. Check archive.sha256. Run /usr/bin/python3 phase5/build.py, /usr/bin/python3 phase5/view.py, node phase5/check.mjs, /usr/bin/python3 phase5/figures.py. Requires GDAL/OGR, NumPy, Pillow, pyproj and matplotlib. Build imports preserved prior readers. Archive includes inputs and their metadata, codes and frozen case definition; acquisition scripts are optional and may access archived endpoints. Do not recreate receipts. Earlier input hashes preserved; local new input list raw.sha256. Scripts validate source hashes, units, masks, timestamps. Logic harness passed 48 choices, 17 regions, 385 supported forecast windows, case switch/gauge/outcome isolation, soil clocks, negative nominal surplus preserving ground, and no transfer of I50. High resolution review plates visually inspected; real browser rendering not verified (local Chromium executable unavailable). Standalone desk needs browser interaction review before any operational proposal.

Next: add independent fire catchments with trusted, matched 15/30-minute gauge and documented timing; recover authoritative I50/I75 versions; fill land/slope gaps for Gulf Coast; build independent basin/event holdouts across terrain and urban drainage types. Decide a prospective time-gated observation protocol only after scientific and UI review; no live alerts, no operational changes now.
