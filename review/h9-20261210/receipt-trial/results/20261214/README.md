# Charlotte rain and creek response · 14 December 2026, 06–12 UTC

**The six-hour wet case verified, but neither metro met the short-duration rainfall benchmark.** Charlotte had accumulating rain and rising discharge at all ten monitored creeks. The fixed benchmark measures short-duration rainfall over an area. It does not rule out a response when rain persists below its thresholds.

[Run 49198885975](https://github.com/andreworrison-cloud/wpc-hydro-dashboard/actions/runs/49198885975) · [Evaluation clocks](evaluation.csv) · [Basin observations](basins.csv) · [Common-support figure](footprint.png) · [Checksums](SHA256SUMS)

![Archived rainfall maxima and retrospective streamflow](shift.png)

## What the collector could show

The [frozen selection](../../window/selected.json) stands. Both [first](https://github.com/andreworrison-cloud/wpc-hydro-dashboard/actions/runs/49198885975/job/151351424443) and [second](https://github.com/andreworrison-cloud/wpc-hydro-dashboard/actions/runs/49198885975/job/151467689291) jobs succeeded. The 07:25 → 07:30 UTC handoff missed no slot. The 36 warm-up decisions from 03:00–05:55 are excluded. For 06:00 through 11:55 every five minutes, all 72 heartbeats mapped one-to-one to an actual in-slot decision. No orphan, late, missing, conflicting or insufficient-coverage clocks. Recomputing from only the numerical records ready by each recorded decision reproduced all 72 saved decisions exactly.

| At the 72 evaluation decisions | Charlotte–Mecklenburg | St. Louis |
|---|---:|---:|
| Common valid cells at every clock | 4,225 / 4,225 | 2,600 / 2,600 |
| Largest available 15 min / remembered 30 min / remembered 60 min, inches | 0.193 / 0.193 / 0.193 | 0.051 / 0.051 / 0.051 |
| Clocks where 30 / 60 min memory retained a larger peak than the latest burst | 20 / 42 | 4 / 16 |
| Highest continuous 1 h / 3 h, inches | 0.417 / 0.709 | 0.051 / 0.051 |
| Wet / below / unknown or unscored | 0 / 72 / 0 | 0 / 72 / 0 |
| Usable numerical FFG, 1 h / 3 h / 6 h | 72 / 72 / 72 | 72 / 72 / 72 |

[Desk rule](../../decision/README.md): ≥1% of each fixed grid at ≥0.50 in/1 h or ≥1.00 in/3 h, subject to common coverage. No individual cell reached either mark, or 0.25 in/15 min in any burst view. Memory keeps the largest 15-minute amount ending in the preceding 30 or 60 minutes; it is not an accumulation over that length. No positive footprint existed to test the advantage of one method. The [official plot](footprint.png) includes a labeled warm-up for context; its flat zero lines mean no qualifying cells, not no rain.

The Charlotte hourly maximum first appeared at the 11:20 decision (11:15 rainfall end), and the three-hour maximum at 11:50 (11:45 end). Peaks can be in different cells. Rolling intervals can include pre-06Z rain; e.g., the largest quarter ended at 06Z and was ready at 06:05:01.720. The first evaluation decision used the 05:45 quarter; the last used 11:45. The live series did not yet contain the quarter ending 12Z. The separate rolling six-hour radar-only basin check first reached 0.40 inches in at least one Charlotte basin at 09:35Z (09:30 end), meeting that auxiliary test at 29/72 decisions vs 0/72 at St. Louis. These overlapping measurements are not independent events.

## What became known later

[MRMS six-hour MultiSensor Pass 2](https://noaa-mrms-pds.s3.amazonaws.com/CONUS/MultiSensor_QPE_06H_Pass2_00.00/20261214/MRMS_MultiSensor_QPE_06H_Pass2_00.00_20261214-120000.grib2.gz) ending 12Z, retrieved 16 December at 12:57Z, covered 100% of all 20 weighted basin areas. [Validated fields and product hash](pass2-shift.json).

| Metro | Frozen NWS point QPF, range (median) | Pass 2 basin means, range (median) | ≥0.40 in |
|---|---:|---:|---:|
| Charlotte | 0.57–0.63 (0.59) | 0.530–0.751 (0.701) | 10/10 |
| St. Louis | 0.20–0.24 (0.21) | 0.017–0.032 (0.029) | 0/10 |

The [nine forecast points per metro](../../window/samples.csv) were frozen 10 December at 19:21:52Z. Charlotte’s median basin estimate was about 0.11 inch above the screening median. Different sampling areas preclude a paired forecast-error interpretation. St. Louis had snow or mixed precipitation in its forecast and did not qualify as a second liquid case. Pass 2 is verification-only QPE, not a new receipt or an independent gauge measurement.

**Streams.** [USGS discharge](https://api.waterdata.usgs.gov/) returned 97 five-minute samples per site, 05–13Z inclusive. All 1,940 were provisional, none approved. All ten Charlotte sites rose between 06 and 12Z and increased further by 13Z. Median site change 06–12Z: +75.28 ft³/s vs 0 at St. Louis. Examples in ft³/s (13Z is follow-up, not a desk decision):

| USGS station | 06Z | 12Z | 13Z |
|---|---:|---:|---:|
| [Briar Creek above Colony Rd](https://waterdata.usgs.gov/monitoring-location/USGS-0214645022/) | 5.97 | 236 | 411 |
| [Stewart Creek at West Morehead St](https://waterdata.usgs.gov/monitoring-location/USGS-02146285/) | 19.7 | 271 | 360 |
| [Coffey Creek](https://waterdata.usgs.gov/monitoring-location/USGS-02146348/) | 5.24 | 177 | 263 |

These are sample-time changes, not crests, stage thresholds or proof of flooding. [Basin table](basins.csv) also reports the largest positive rise from a top-of-hour sample to the following hour's maximum across 06, 07, …, 11Z using the later series only. For flat series it reports zero and the first tied start. Site IDs are strings with leading zeros.

**The live stream-response comparison had zero eligible pairs.** Six hourly decisions × ten sites per metro. All 60 Charlotte baselines were 604.19–604.44 seconds old, just outside the fixed ≤600 s gate. All 60 St. Louis baselines were 904–3,304 s old. Neither the original nor reconciled analysis could score a following-hour pair, approved or provisional. See [baseline ages](baseline-ages.csv). Of 720 later samples per metro valid in [06,12) UTC, 700 Charlotte and 516 St. Louis values matched exact previously captured versions somewhere in the journal, not necessarily at their valid time. Only an actual first receipt at or before a decision counts. The other records have no exact prospective match. No baseline was backfilled or rounded down. For another trial, test gauge delivery relative to the decision cutoff before fixing the sampling schedule.

**Warning and impact evidence.** No overlapping FF.W polygon version or FLASH FLOOD local storm report with occurrence in the evaluation period was found in either metro in the captured record or subsequent review. The final evidence snapshot at 11:55:02Z did not cover the final minutes in real time. The [IEM archive](https://mesonet.agron.iastate.edu/) check included effective warning polygons and cancellations from the preceding 24 h, geocoded report occurrences, and original LSR bulletin listings for CAE, GSP, RAH and LSX from 14 December through the 16 December retrieval (12:58Z). No warning candidate required a point-in-polygon comparison and no report target existed at occurrence or T−15.

The automated closeout returned partial for LSX only. Of 35 original LSR texts, 33 passed the strict timestamp test. Two were independently fetched again, matched the recorded byte hashes and were snow outside the box and after 12Z: [Warrenton](https://mesonet.agron.iastate.edu/api/1/nwstext/202612141247-KLSX-NWUS53-LSRLSX) at 12:46Z and [Hillsboro](https://mesonet.agron.iastate.edu/api/1/nwstext/202612142057-KLSX-NWUS53-LSRLSX) at 20:30Z. Indexed times 12:47/20:57Z agree with the local bulletin stamps; WMO headers are 12:48/20:58Z. Both original texts and the strict failure flags are preserved. No report found does not establish absence of flooding. This shift cannot estimate detection, false alarms, warning lead time, or predictive skill.

## Timing and recovery

- **Radar:** [24 first-receipt bounds](radar-bounds.csv) from successful absent and then present queries during evaluation. Median interval end to validated field 301.49 s (301.39–301.73); median listing bracket 299.98 s. The latest field at decisions was 5.03–15.07 minutes old. For example, 06Z was absent at 06:00:00.490, listed at 06:05:00.418, received at 06:05:01.001, ready at 06:05:01.720. Earlier bootstrap quarters were available only from validation onward and excluded from latency. These clocks are specific to this GitHub collector, not upstream publication or WPC workstation receipt.
- **[Numerical FFG](https://ftp-wpc.ncep.noaa.gov/workoff/ffg/):** 72/72 successful evaluation polls (18 full bodies, 54 conditional Last-Modified checks); local coverage and freshness passed for all three durations in both boxes. Eight decisions still used the 00Z reference. The 06Z snapshot was not the selected name at the 06:35:01.233 listing, first selected at 06:40:01.231, received 06:40:03.899 and validated 06:40:04.194. The remaining 64 used the 06Z reference, with hourly snapshot changes. Rechecks do not reset first receipt.
- [Run identity](run.json) · [unmodified journal](h9-receipts.tar.gz) · [verification bundle](verification.zip) · [SHA-256](SHA256SUMS). The downloaded Actions ZIP matched GitHub digest 228dca63f4254f5bddb5767a8b16fa5b20c1d1c2ca9386b16c053a6e96d8c840. The single original tarball hashes to 92c60f0f62ca345cbf8d51d04f20129ec5f143b4e2c2471d5d8877157ae68acc. No rehearsal, local pilot or retrospective field was used as a live receipt.
- To reproduce offline, work in a disposable checkout at [the launch revision](https://github.com/andreworrison-cloud/wpc-hydro-dashboard/tree/347866135e36933f0c003e9bc35c34a2d58edfee/review/h9-20261210/receipt-trial). In receipt-trial put the original tarball and extract it and verification.zip there. Run **/usr/bin/python3 audit.py** with GDAL, NumPy and Pillow. The bundle includes closed/sha256.json for all 40 original closeout outputs, including the raw step diagnostics, matched clocks, Pass 2, source URLs, reconciled versions, bulletins, and both verification passes. Two supplemental snow texts are at the ZIP root. figure.py uses pandas and matplotlib. The exact online command was **/usr/bin/python3 report/close_shift.py --state h9-state --out closed**; repeating it with a new output directory creates a different evidence cutoff. The originals remain authoritative.
