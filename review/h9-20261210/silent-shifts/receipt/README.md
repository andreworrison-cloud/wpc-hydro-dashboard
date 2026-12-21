# Prospective first-receipt check · St. Louis H9

A two-poll **live smoke test**, separate from the April–June 2025 historical shifts. This sampler bookmarks the moment its own HTTP read finishes in UTC. It cannot tell when a WPC workstation saw a particular observation, when a product first became publicly available, or what an unmonitored feed contained historically. Historical approved flows should remain verification. Historical FFG without a contemporary receipt should remain nominal guidance.

On December 10, 2026 the first poll began **17:39:30Z**:

| Source | Source times | This sampler |
|---|---|---|
| [WPC numerical RFC FFG](https://ftp-wpc.ncep.noaa.gov/workoff/ffg/) | Hourly filename 17Z; GRIB reference 12Z; server modified the object at 17:38:06Z | Full GRIB received **17:39:39Z**. 1-, 3-, and 6-hour FFG validated; 26 × 24 native cells per band in the metro crop; zero missing cells. Neither GRIB reference nor filename is issue/receipt time. |
| [USGS continuous discharge](https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous) | Observation time and upstream last-modified are separate for each sample. USGS response generated at 17:39:33Z for the first poll. | Received **17:39:34Z**; 197 sample versions from ten fixed series in the previous two hours. At the second read the latest per-site sample ages ranged **9.8–54.8 min** (median **24.8 min**). All ten latest values were provisional. A gauge can update in bursts; five-minute measurement spacing does not imply five-minute arrival. |

The second poll read the same FFG bytes and the same 197 sample versions. Its full USGS HTTP hash **changed** because the API embeds a request timestamp. The ledger added **zero** duplicates, kept the two distinct request receipts for each stream and preserved the original first-seen clocks. These closely spaced polls test identity and clocks; they do not measure routine feed latency. A sampler that was not running during the 2025 shifts cannot now supply their missing receipts.

**Inspect the evidence:** [per-poll source receipts](live-example/polls.json), [latest known values per gauge](live-example/latest.csv), [all sample versions and FFG receipt](live-example/versions.ndjson.gz), and [compact native FFG crop](live-example/crops/). The original 2,656,268-byte GRIB was downloaded to validate and hash, then discarded; its 1/3/6-hour regional crop is **2,379 bytes**. The two-hour sample export compresses well (~11 KB for all versions). The private SQLite state was ~140 KiB after two polls; these are measured pilot sizes, not a seasonal budget. Keep durable run state and crop archives outside Git. Store enough observations for a trial, then export by shift and archive off the publisher; avoid committing continuous gauge data to GitHub.

## Run a bounded, silent collection

On a persistent host with Python 3, GDAL's GRIB driver and NumPy:

```sh
python3 record.py --state /path/to/durable/h9-receipts
python3 export.py --state /path/to/durable/h9-receipts --out /path/to/review
python3 asof.py --export /path/to/review --at 2026-12-10T17:39:36Z
```

The sample as-of clock above falls between the gauge and FFG responses: all ten latest known values are available, the 17Z FFG is not. A bounded six-hour research shift can run one `record.py` poll every 5 min on a **single** machine with a synchronized UTC clock, the same state path and a single nonoverlapping runner; start before shift begin to warm up the receipt record. A 10- or 15-min cadence lowers traffic at the expense of time resolution. No unattended job, production workflow, external publication or alert was activated. The dashboard's existing RFC FFG cron/workflow publishes FFG; it is not a joint first-receipt journal for these ten gauges.

Each poll requests the last two hours of 00060 discharge from the metro [USGS OGC service](https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous), verifies no pagination truncation and filters by the fixed ten primary series IDs and ft³/s. It journals each new version of a site/sample (time, value, quality status, qualifiers and source revision); a change to a sample creates a new version with its own receipt, and repeat reads never move the original receipt. The file URL plus full SHA-256 similarly identifies an FFG version, so revisions at the same URL are distinguishable. The crop stores native millimeters, projection WKT and affine transform. For each stream partial/error polls remain in the journal and return a nonzero status; the past values persist. The as-of reader returns last **known** values; display their ages and poll failures, never imply freshness. Late changes of a gauge sample older than the rolling two-hour lookback, or FFG issues skipped between two polls, will not be recovered by this sampler. For retrospective verification fetch the approved hydrograph separately.
