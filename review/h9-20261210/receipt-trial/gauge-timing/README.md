# H9 • Can we see a fresh creek reading in time?

**Keep the original ten-minute limit.** At all 120 hourly station checks in the [December 14 evaluation](../results/20261214/README.md), no discharge baseline passed. Later data can still verify a rainfall-only decision. They cannot support a claim that rising water was visible at the desk.

## What happened at the hour

[Run 49198885975](https://github.com/andreworrison-cloud/wpc-hydro-dashboard/actions/runs/49198885975) • 06:00–11:55 UTC • 72 saved decisions in each metro. Original journal and review hashes verified, both jobs matched, 03–06Z warm-up excluded. All 120 original hourly station times, first receipts, ages and eligibility flags reproduced.

- **Charlotte:** each latest hourly reading was sampled at :50. The collector finished reading it 600.307–601.145 seconds after sampling. Waiting for the other inputs added another 3.04–4.09 seconds, so it was 604.186–604.442 seconds old at the decision. Even a zero processing delay after receipt would not have worked. The :50 value was not in the journal at exactly :00.
- **St. Louis:** latest available baseline ages ranged from 15 min 04 s to 55 min 04 s. Some sites have many sample times with the same modification stamp. Five-minute observation spacing is not evidence of five-minute delivery. Station median modification delays were about 30–34 minutes for captured samples; they do not prove when USGS first served them.
- Radar and FFG ran every five minutes. The independent evidence requests ran mostly every half hour, plus the segment boundaries (14 polls per metro during evaluation). Thus there were only 14 opportunities to refresh 72 desk clocks. [Site diagnostics](stations.csv) describe distinct valid times from 06–12Z, including 700/720 Charlotte and 649/720 St. Louis observed during capture. Counts refer to valid times, not exact versions in the later archive. Do not treat the unobserved tail as zero or infer upstream publication times.

| Maximum age | Charlotte hourly | St. Louis hourly | Charlotte across all station checks | St. Louis across all station checks |
|---|---:|---:|---:|---:|
| 600 s, original | 0/60 | 0/60 | 0/720 | 0/720 |
| 605 s, sensitivity only | 60/60 | 0/60 | 140/720 | 13/720 |
| 660 or 900 s, sensitivity only | 60/60 | 0/60 | 140/720 | 13/720 |

A five-second allowance would conceal a coverage problem. The hourly rows are the only original response opportunities. All-clock counts describe station availability, not extra verification cases. The [sensitivity table](coverage.csv) also checks later coverage using the original gap limits. No alternative age changes the frozen result.

## A bounded, live USGS-only test

On December 18 UTC (evening December 17 EST), we queried the same twenty [USGS discharge series](../evidence/domains.json) in two parallel metro calls at each of six real request times. This separate research host is neither the Actions runner nor a WPC workstation. We targeted 45 seconds before each five-minute mark and again at the mark. The two calls had to finish and the selected readings pass validation before the shared readiness timestamp. Age is measured at that timestamp, including wait time.

| UTC boundary | Charlotte early / at mark request | St. Louis early / at mark request |
|---|---:|---:|
| 00:35 | 10 / 0 | 3 / 1 |
| 00:40 | 10 / 0 | 1 / 0 |
| 00:45 | 10 / 0 | 0 / 0 |
| **Fresh station checks out of 30 per method** | **30 / 0** | **4 / 1** |

All 12 source calls succeeded. All latest readings were provisional. A station can appear multiple times: Charlotte had 30 distinct site/sample times; St. Louis only 10. The same latest readings appeared on both requests within every pair. Requesting early did not find newer samples. **It made them available sooner, while still fresh.** Charlotte ages were 560.06–562.22 s at early validation and 603.42–606.67 s following the on-boundary request. Charlotte had exactly 600 s of age at the boundary if using the preloaded sample: even a fraction of a second later it was stale.

[Pair checks](pilot/polls.csv) · [Site checks](pilot/samples.csv) · [Compact probe record](pilot/probe.jsonl) • request metadata, response hashes and latest readings only. The earliest retained version in this six-poll check is local to this test, not a network publication timestamp or a backdated receipt. A re-read is not a new measurement.

**Proposed next test:** On the actual research runner, request USGS 45 s early. Record a separate gauge snapshot at its real completion, including sample time, receipt, coverage and age. Check readiness by T−30 s. Keep radar and FFG decisions at their existing cadence. At any later combined decision, check age again and omit expired gauge inputs. Carry prior snapshots only with their original as-of label for context. The early snapshot must not see rainfall arriving later. Evaluate over at least a full telemetry hour before relying on a station, then repeat during rainfall. The early limit and cadence need independent validation. Use late stations for outcome verification only; gaps are unknown.

## What we can learn without a real-time stream input

![Charlotte: rainfall at each decision and subsequent observed rises](charlotte.png)

The [outcome-only analysis](outcomes.csv) is exploratory, specified after the event. Only 06, 07, 08, 09, 10 and 11Z saved clocks are used. Basin radar totals were already ready and ended at :45 in the preceding hour. The later USGS series supplies **both** the exact hour reference and the subsequent 12 five-minute observations through the next hour. A missing sample disqualifies that outcome. Peak rise is the positive part of the largest discharge minus the reference, also divided by drainage area. All 120 station-hours were complete, all provisional, none approved. None became a live input.

The Charlotte median 1-hour depth changed little from 10 to 11Z (0.148 to 0.149 in). Over the same two clocks the 3-hour median increased from 0.326 to 0.420 in. Median next-hour peak rise went from 0.99 to 3.55 ft³/s/mi². At Coffey Creek, the 11Z discharge was 71.6 ft³/s and reached 177 by 12Z. St. Louis had a median positive rise of zero in each hour, not zero at every site.

These are repeated observations from one shift. Rain continued during the response period, basins differ, and rising discharge alone is not proof of flash flooding. Neither metro reached the original wet-clock criterion. No qualifying flash-flood warning or flash-flood report was found. This does not estimate predictive skill, warning lead time or the superiority of one rainfall duration.

## Next case

The NWS point and forecast grid endpoints returned HTTP 403 from this host. As an independent opportunity check, we sampled six-hour WPC and NDFD QPF at the same nine locations per metro, starting 06Z December 18, allowing three hours for warm-up. The 00Z WPC forecast through 00Z December 23 (19 periods per metro) and 00:30Z NDFD through 00Z December 21 (11 periods) both gave **0.00 inches at all sampled points**. These are point samples, not a claim of no precipitation anywhere in either metro. No shift selected or launched. This check cannot replace the original weather-type and coverage tests. [Forecast snapshot, point values, source links and hashes](qpf-screen.csv).

## Reproduce

Run from `receipt-trial/`, Python 3.11+. The first four commands need only the standard library. They read the original results and this separate pilot. Use a new scratch directory for probe outputs.

```sh
python3 gauge-timing/test_timing.py
python3 gauge-timing/audit.py
python3 gauge-timing/outcomes.py
python3 gauge-timing/score_probe.py gauge-timing/pilot/probe.jsonl new-check
python3 gauge-timing/figure.py
```

The plot uses NumPy and Matplotlib. [Hashes](SHA256SUMS) cover the checked-in copies. The optional live probe uses the existing USGS adapter (system Python with GDAL): `/usr/bin/python3 gauge-timing/probe.py --cycles 13 --out NEW.jsonl` takes about 61–66 minutes, with a fixed endpoint and no automatic retries. Use the same scorer on that file. A 3-pair probe takes about 11–16 minutes. Missing calls remain unobserved.

The [independent forecast extraction](qpf_check.py) uses GDAL, NumPy and the original nine-point sampling grid. Its inputs are the GRIBs in the CSV (NDFD as qpf.bin, WPC original basenames), each with a .json sidecar holding url, received, modified, bytes and sha256 matching the CSV. Run from scratch with identical files only; the NDFD link rolls and WPC retention is limited. The saved point values and timestamps are the durable record, not a guarantee of later grid availability.
