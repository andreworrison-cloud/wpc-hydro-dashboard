# One-hour USGS test • completed

[Run 50197891085](https://github.com/andreworrison-cloud/wpc-hydro-dashboard/actions/runs/50197891085) · [Job 154811499183](https://github.com/andreworrison-cloud/wpc-hydro-dashboard/actions/runs/50197891085/job/154811499183) · [Preserved journal and scores](h9-usgs-hour-50197891085.zip)

On December 18, 2026 UTC the research host requested provisional discharge at 13 boundaries from 01:10 through 02:10 UTC, first at T−45 seconds and again at T. Each metro had ten stations. An observation must have been received, ready to use and at most 600 seconds old at the stated decision time. The two readings do not have the same clock.

| Area | Fresh by T−30 s | Early still fresh at T | Early still fresh when second read ready | Fresh second read |
|---|---:|---:|---:|---:|
| Charlotte | 129/130 | 129/130 | 0/130 | 0/130 |
| St. Louis | 13/130 | 13/130 | 3/130 | 3/130 |

The Charlotte second readings were 600.198–600.774 s old. Rounding to ten minutes would have changed the result. Preserve the early decision, show age at display, and recheck at each later use. Do not grant grace, change the time of the decision, or mark a stale station dry. In St. Louis only 20 distinct station/valid-time combinations occurred in 130 early checks. These are repeated samples under one delivery pattern, not independent storms, workstation latency, or evidence of warning skill.

GitHub reports push to `research/h9-forecast-surplus-20261210`, head `66a599c9123313981372ac169af13de85c4a3670`, workflow `.github/workflows/h9-gauge-hour.yml`, attempt 1, success. ZIP artifact 17187600656, 24,105 bytes, SHA-256 `d1e6dcf6396b1b6c0c3859d3fb048f380ef375426ac9c5ebc79b602b1bd13d2c`. ZIP digest and internal hashes verified. Reprocessing the journal with [score_probe.py](../../receipt-trial/gauge-timing/score_probe.py) reproduced both CSV files byte for byte. All 520 station checks returned provisional values. This was an independent timing test, not a replacement for the frozen December 14 trial.
