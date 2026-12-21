# H9 v13 — exploratory radar-growth candidate and pairwise support audit

21 December 2026. Parent research branch checkpoint `f92d1232bf752053b3f6d47696963bb8bd67611b` (H9 v12). **Developmental historical replay only.** No independent holdout, operational change, new alert, probability or calibrated threshold. No newly collected live observations or scheduler changes.

## What changed

1. Restored the actual v11/v12 analysis packages from the private Drive evidence folder; SHA-256 matched both published indexes. Also recovered the pinned Tucson event raw archive and verified nine raw radar gzip files. Independently reconstructed the eight decision-qualified 15-min radar history and motion-corrected residual; q16 valid 00Z was archived at 00:04:21Z and excluded. Checked all v12 full eight-quarter history clocks. These are archive clocks, not local first receipts.
2. Added a bounded, signed, advected radar growth/decay candidate. The v12 motion-corrected residual compares two consecutive 30-min averages (each 15-min amount). Advect the latest field and the residual using the frozen global translation. Clip residual magnitude to latest rainfall; multiply by a capped ramp and a 30-min half-life after 30 min from the center of the latest observation window. Clip resultant rain nonnegative; missing support stays missing. The new blend changes only the first-hour radar component, retaining all HRRR guidance and later-hour blend semantics. This rule is exploratory and was chosen in this phase (not prevalidated or tuned). It cannot initiate rain where the advected current echo has no rainfall. Do not treat it as an initiation predictor.
3. Independently reweighted each frozen basin on the preserved grid using a 12x polygon subpixel rasterization with latitude area weighting. This is a new numerical approximation, not exactly the v12 quadrature. Pairwise scores use an identical intersection mask for the involved method(s) and later Pass 2, with at least 99% basin coverage; common all-method scores remain available. No stale radar rescue or imputation. Retain every original basin-horizon opportunity and label missingness.
4. Reconstructed the original radar motion field in all 14 eligible case-horizon map replays (including map-only Phoenix) with identical finite support and max error below 1e-5 inches; five numerical unit tests passed. Both figures reviewed.

## Verification support

| Matching basis | 1 h / 60 | 3 h / 60 |
|---|---:|---:|
| Prior v12 all-method support | 27 | 23 |
| HRRR vs later Pass 2 | 52 | 42 |
| Radar motion vs later Pass 2 | 34 | 31 |
| Radar motion vs growth motion (both vs later Pass 2) | 34 | 30 |
| Fixed vs growth blend (both vs later Pass 2) | 27 | 24 |
| All v13 growth & baseline methods | 27 | 22 |

The increase from 50 to 94 HRRR–Pass 2 pairs reflects a different comparison requirement and slightly different polygon quadrature; it is not a new independent data collection or a fair cross-method comparison across different samples. For instance, the Southwest HRRR pair count expands from 5 prior all-method rows to 48 (28 at 1 h, 20 at 3 h). Albuquerque radar is still unavailable/stale. Pair counts for each case and individual pair masks are retained. Equal weight per case, equal basin weight within case; nested/nearby basins are dependent. Calendar comparison windows are not assumed dry.

## Growth replay: event-only matched pair results (inches MAE)

| Group | Horizon | n | Fixed blend | Growth blend |
|---|---:|---:|---:|---:|
| CT/VT reused development | 1h | 12 | 0.313 | 0.266 |
| CT/VT reused development | 3h | 11 | 0.649 | 0.603 |
| SW reused transfer | 1h | 3 | 0.034 | 0.032 |
| SW reused transfer | 3h | 2 | 0.469 | 0.469 |

The pairwise 1h CT/VT fixed-blend misses among 8 later basin rain amounts >=0.50 in decline from 6 to 4; 3h misses from 5 to 4 among 10. On the motion-only pair, CT/VT MAE worsens from 0.217 to 0.253 (1h, n=14) and 0.581 to 0.692 (3h, n=14). These descriptive thresholds are *not hazard thresholds*. The v12 anchored alternative remains untouched. Do not promote a candidate on these reused events, nor infer independent skill or operational false-alarm performance.

## Initiation: a physically distinct problem

Among 16 three-hour matched motion-growth pair rows with basin prior-two-hour rainfall <=0.10 inches, four had later MRMS Pass 2 >=0.50 inch (two event clusters; exploratory strata, not a trained rule). The three Tucson basins are from one event. Values from area-weighted pairwise recomputation:

| Tucson basin | Prior 2h | Radar 3h | Growth radar 3h | Later Pass 2 3h | Cold/cooling ABI footprint | GLM earlier/latest |
|---|---:|---:|---:|---:|---:|---:|
| Tanque Verde Creek | .008 | .167 | .206 | .793 | 50.0% | 2/10 |
| Sabino Creek | .011 | .009 | .009 | .905 | 37.7% | 1/9 |
| Rincon Creek | .050 | .087 | .094 | .875 | 68.7% | 5/14 |

ABI diagnostic is v12 motion-corrected cold/cooling fraction; GLM flash counts are two ten-minute approximate-neighborhood windows, not LightningCast. The low-prior stratum retains all 35 rows across both horizons, including dry and non-exceedance observations. Cues and rainfall outcomes are not asserted causal; no initiation probability or skill established. Sabino Creek lacks a complete approved discharge chain. The 15-min output generation is internal to the candidate; future 15-min reference data were not present in the restored Tucson archive. Only 1/3h rainfall verification performed.

## Next gate (proposed; not yet executed)

- Freeze a new holdout roster and fixed decisions *before inspecting rainfall or outcomes*, with separate initiation/growth, training/backbuilding, tropical and orographic modes and non-event controls; include urban/arid, postfire and wet basins. Avoid nested basins dominating weights. Retain all acquisition failures.
- Collect complete qualified prior radar chains, forecast-time HRI/ERP and ERP–HRI difference, original LightningCast (not reconstructed probabilities), observed GLM and ABI tendencies, original duration-matched RFC FFG, event-time NWM antecedent wetness and independently verified burn severity. If source clocks are not available, retain null and do not claim historical operational availability. For prospective cases record actual first receipt rather than conflating archive modification and receipt. Do not reactivate continuous MetWatch collection without approval.
- Test 15/30/45/60-min and 1/3h forecasts on identical supports against separate later radar-only QPE and MRMS Pass 2 references; gauge checks only with appropriate quality, exact windows and independent applicability. Report missingness, case-level MAE, bias, misses and false positives with case cluster uncertainty; a sparse pilot is not calibration.
- Keep H9 landscape context independent; HRI/ERP/Rapid Nowcaster cues augment threat information rather than gate susceptibility. In particular, an absent GLM increase or negative/unknown FFG surplus never hides susceptibility.

## Reproduce

Download v11 analysis, v12 analysis and v12 Tucson event raw ZIPs by the pinned v11/v12 evidence indexes and name them `v11.zip`, `v12.zip`, `tus-event.zip` in a common root. Verify SHA-256 in code, then extract the archives into the same root without modifying v11/v12 source. On a GDAL/OGR, NumPy, SciPy, matplotlib Python environment:

    python -m unittest -v test_growth_replay.py
    python growth_replay.py --root /path/to/archives --out /path/to/v13-out
    python audit_history.py --root /path/to/archives --out /path/to/v13-out
    python figures.py --root /path/to/archives --out /path/to/v13-out

The evidence bundle contains numerical pair comparisons and missingness, case-balanced metrics, history audit, raw checkpoint verification, 14 candidate grids, and review plots. No source forecasts or operational dashboard files rewritten.

Private evidence bundle SHA-256: `08bb0f401af0e9ec025f13f6f503130e6a9f995d15f69d1df537a4b722ee04a1`.
