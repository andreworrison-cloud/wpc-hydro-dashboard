# H9 v10 — Meteorological threat diagnostics and local motion

21 December 2026 · experimental only · parent a03f5595b551ed42fabd982977ce5f5283d6b20d.

## Decision for MetWatch

Keep the existing first-hour fixed 50/50 radar motion/HRRR blend, then HRRR for the remaining hours. Display rainfall forcing, forecast disagreement, susceptibility and diagnostic context separately. Local motion is retained as an experiment; it did not improve the aggregate comparison. The environmental and IR cooling screens are exploratory clues for underforecasting, not calibrated probabilities, warnings, or independent forecast skill. No HRI/ERP or Rapid Nowcaster product has been ingested or changed; bridge.json proposes a common time/space/provenance interface.

## Replay integrity

The 12 v9 case windows and 163 basin-shifts per horizon are retained exactly, including the two quiet comparisons. All cases are now developmental. Freeze f29bda7d477aa24bac970c4a4c93f59b92bf71126d4af082380037fd85ce9ed6 at 14:22:47Z preceded the new source retrieval. Actual archive fetches are on 21 December 2026, not the historic decision clocks. The source archive is screened on model reference/valid time or scan end/created time and archive object modification time <= historical decision. None are real-time receipts. Later MRMS MultiSensor 01H Pass2 sums are verification only (shared radar lineage); no new gauge observations, FFG receipts or burn severity have been reconstructed. Prior approved flow outcomes retained unchanged.

HRRR archived 3 km pressure GRIB2, exact decision-minus-2h cycle, F02 valid decision: precipitable water (mm), native 180–0 mb CAPE (J/kg, not conventional 100-mb MLCAPE), 850-hPa u/v/specific humidity, 700-hPa omega, surface pressure. GRIB identity, levels, units, clock, range/index and SHA checked. Grid-relative wind flag verified; rotate to east/north via native Lambert forward/inverse transformations and calculate spherical horizontal moisture-flux convergence on common MRMS geographic comparison grid, 10 km Gaussian smoothing, ≥90% finite filter support. Mask subsurface 850/700 levels. Convergence stored in 10^-6 s^-1 for q in kg/kg, ascent = -omega Pa/s, transport = q*speed in (g/kg)(m/s). Basin means require ≥90% supported area. With nearest-neighbor model sampling before gradients, convergence is an approximate smoothed diagnostic, not a fine-scale resolved forcing. Environment screen: PW≥35 mm, CAPE180≥250 J/kg, and positive ascent or convergence; all four means present. Incomplete coverage explicitly unknown, particularly over complex terrain.

GOES East ABI L2 CMIPC band 13 (~2 km nominal resolution), G16/19 source as available, nearest-neighbor reprojection, DQF=0 and physical range 150–350 K. Scan age <=20 min, pair separation 30±6 min, end/create/archive modified <=decision; validate internal date/name/scale and source hashes. Shift older IR field by twice the preserved radar displacement per 15 min; subtract latest from advected older. Within a 20 km basin neighborhood (limited to the padded research grid), require 90% paired valid pixels; screen if ≥10% of paired pixels have latest temperature <235 K and cooling ≥5 K. Cloud-top cooling, anvil advection, changing viewing geometry and parallax can confound this diagnostic; no lightning or cloud-initiation probability inferred. Baltimore has no admissible recent pair: 21:58:56Z scan created ~21:59Z but modified 23:07:09Z for 22Z decision; latest admissible scan ended 20:38:56Z. No late replacement. Actual LightningCast/GLM time-series and versioned HRI/ERP/Rapid Nowcaster numerical products are separate next experiments.

Local motion: 64-pixel windows every 24 pixels including final edge, frozen v8 normalized correlation, 25 wet pixels each and r≥0.30; reject tile component reaching ±8 cells/15min, allow both completely dry tiles. Gaussian sigma18 pixels, radius36, then fallback to existing global motion (including three boundary-hit cases, explicitly flagged); fixed interpolated velocity backward trajectories using half-quarter or smaller fractional steps and strict no-data advection edges. No growth/decay amplitude extrapolation. Local coverage is the portion of starting grid with accepted local vector influence, not a guarantee for entire trajectory. Local blend substitutes local for global motion first hour only. Compare all eight rain fields and Pass2 on exact common finite pixel mask with ≥99% basin coverage. No new calibration.

## Forecast comparison

Case-balanced mean absolute error (in); 150 one-hour and 115 three-hour matched basin-shifts, identical v9 cohort and values. All 12 shifts represented, nested basins are not independent.

| Method | 1h | 3h |
|---|---:|---:|
| Stationary | .326 | 1.050 |
| Global motion | .221 | .573 |
| Local motion | .277 | .621 |
| HRRR | .227 | .417 |
| Fixed blend | .189 | .387 |
| Local blend | .216 | .409 |
| Growth | .262 | .903 |
| Adaptive blend | .207 | .393 |

37 one-hour matched observed basin amounts ≥0.5 in; existing blend missed 22, local blend 24. Local coverage 81–99% of model comparison grids; three global solutions at search limit. Local blend improved some individual cases, but could displace maxima or suppress development. For 1h Baltimore Long Quarter Branch: fixed .525, local .290, Pass2 1.329 in, approved rise 538.37 cfs/mi². St Louis Maline Creek July 16 2024: .584, .670, 1.125 in; approved rise 76.56 cfs/mi². The rain comparisons are distinct from discharge forecasting.

## Additional threat information

Presence/absence of screens stratified by fixed blend rainfall. Outcome is later Pass2 minus fixed blend ≥0.25 in, not flood occurrence. Counts below are raw basin-shifts, with case-balanced fractions in parentheses; use diagnostic-strata.csv for denominators and missing strata.

| 1h fixed-blend amount | Environment present | Environment absent | IR cooling present | IR cooling absent |
|---|---:|---:|---:|---:|
| <0.25 in | 18/62 (24%) | 0/31 (0%) | 5/15 (20%) | 2/62 (4%) |
| ≥0.25 in | 9/36 (15%) | 0/13 (0%) | 4/10 (20%) | 1/34 (4%) |

Environment evaluated 142/150 and 107/115 matched rows; IR 121/150 and 87/115 respectively. At 3h with blend ≥0.25 in, environmental present 23/53 (47%) vs absent 5/23 (26%); IR present 7/11 (53%) vs absent 14/52 (25%). For 3h low-blend group IR present 0/3 vs absent 3/21; small and inconsistent. All nine 1h IR-screen-positive underforecasts were from one July 16 2024 St Louis shift. 24 of 27 environment-screen-positive 1h underforecasts were Baltimore and that St Louis shift. Thus geographic/storm dependence, no claim of independent diagnostic uplift; HRRR environment also shares HRRR forecast inputs. No automatic increase in rainfall forecasts or threshold. Quiet shifts can still meet the environment screen without heavy rain, and weak-CAPE tropical/orographic cases can be dangerous. In Tampa Debby, Delaney Creek blend .465 vs .835 in Pass2 despite IR screen absent; PW 67 mm. Preserve high susceptibility and forecaster judgment in those cases.

## Next research gates

1. Freeze new event and matched quiet shifts across convective modes (training, backbuilding, tropical/orographic, urban), including events outside prior geography. Compare with one diagnostic added at a time; leave entire storms/geographies out; explicitly test overlap/redundancy with rainfall and environmental inputs.
2. Acquire actual versioned HRI/ERP, Rapid Nowcaster, LightningCast and GLM output with numeric support, valid and creation times, source hashes; verify they really existed by historical decisions or prospectively capture first local receipts. Do not equate ABI cooling with LightningCast or lightning intensity. A live record is required before assessing timing/lead.
3. Keep terrain, imperviousness, antecedent moisture and independently verified burn severity in the susceptibility view. Evaluate forcing against duration-matched FFG only where original cycle/source provenance and coverage are valid. No operational thresholds or deployment before independent hydrologic tests including accepted gauges, true non-events and prospective receipt verification.

## Reproduce

Restore the seven SHA-pinned archives from v9/v8 (see evidence-index.json), then extract v10 evidence at workspace root. With /usr/bin/python3 GDAL, pyproj, NumPy, SciPy, Matplotlib, run synergy/replay.py, synergy/validate.py and synergy/figures.py. The two research figures include state/basin outlines, native grid structure and missingness. validate.py independently checked all 142 new raw hashes, old baseline values, clocks, 326 unique basin-horizon rows, 24 numerical maps and all 256 aggregated metric rows. Source metadata, raw hashes, frozen specification, basin-level data, logs and full resolution maps are retained in privately stored evidence; no operational clock claim.
