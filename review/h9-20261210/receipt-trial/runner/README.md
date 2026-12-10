# One research shift, two isolated jobs

The [bounded workflow](../../../../.github/workflows/h9-silent-receipt-test.yml) is triggered by a push changing this branch's launch.json only. The repository access token is read-only; no dashboard layers or scheduled publishers are altered. Its first use is a three-slot hosted rehearsal. An independent one-time launch task is set for **Sunday, December 13, 2026 9:30 p.m. EST (Monday 02:30Z)**: it commits the window marker once. The observer waits for the original UTC slots rather than using the queued or scheduled timestamp as a receipt.

| Segment | Intended UTC slots (Dec 14) | Interpretation |
|---|---|---|
| First | 03:00 through 07:25 every 5 min | Warm-up 03:00–05:55; first 18 evaluation slots from 06Z |
| Second | 07:30 through 11:55 every 5 min | Remaining 54 evaluation slots in same ledger |

Expected: **108 total slots, 72 evaluated**. A five-minute slot records the decision at its actual time after parallel source polling. If the handoff spans a slot or a tick finishes too late for that slot, it is unscored. Wall-clock UTC is recorded on each host; two virtual machines are not evidence of identical network paths or clocks. A previously validated input can still be used during its allowed age, even if a refresh fails. Source failures are separate from slot execution, and a successful job does not by itself demonstrate successful data capture.

For an immediate single spot observation on a separate state directory use `/usr/bin/python3 runner/run.py --state /path/to/spot --spot`. On a dedicated Linux host with python3-numpy and python3-gdal, the same script runs the selected window with `--leg 1` and `--leg 2` and identical `--launch /path/to/window-marker.json`. Do not run observers concurrently on the same ledger. A late slot cannot be recovered from later archive files.

The scheduled verification is **Wednesday, December 16 at 8 a.m. EST (13Z)**, leaving time for late public reports. Restore this particular run’s artifact, preserve both source data and its digests, generate the slot summary and independently reconcile USGS and original NWS bulletins. If some data never arrived or no impacts were reported, keep those facts explicit. The latest gauge samples may remain provisional. No other storm is substituted.

Use this closeout command with the **actual December 14 research journal**, not the rehearsal archive. Install Python GDAL, NumPy and Pillow. It rejects the wrong run marker/date, retrieves verifying six-hour multi-sensor Pass 2 as a *separate* retrospective product, and checks approved versus provisional streamflow without inventing earlier receipts. It records per-step errors and output hashes even when a source is unavailable.

```sh
/usr/bin/python3 report/close_shift.py --state "$STATE" --out "$NEW_REVIEW_DIRECTORY"
```
