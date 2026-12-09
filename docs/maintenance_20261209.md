# Dashboard maintenance — December 9, 2026

## File cleanup

The source checkout no longer contains 137 frozen generated files (50,771,238
bytes). Dedicated data workflows own their current counterparts on `pages-live`.
Source synchronization explicitly preserves those products, including WPC
GeoJSON, FFD contours, lightning, MRMS FLASH, and model guidance. A full source
refresh preserves existing live runtime files and live-only static assets too.

Seven retired files (733,531 bytes) are removed from source and deployment: the
September fixed MRMS radar snapshot and October NLDAS-2 soil moisture snapshot.
The active rolling radar and current soil moisture suites are unaffected.
NLDAS-2 remains manually reproducible as a two-day preview artifact; it no longer
publishes to the operational dashboard.

Every Pages snapshot now omits build tools, source documentation, and historical
review copies. Those records remain in `main`. The audited prior deployment
contained 278 such files totaling 12,530,816 bytes. The state-border fallback at
`review/vendor/us-states.json` and RFC FFG browser helper at
`tools/rfc_ffg_display.js` are deliberately retained, as are all nine enduring
NRCS, NLCD, and NLDAS-3 geospatial assets. Local caches and compiled Python files
cannot enter a full-source Pages publication.

The exact source removal list and reviewed blob identities are recorded in
`source_cleanup_20261209.json`. Removing files from current source does not
remove their historical Git blobs. Pages remains a bounded root snapshot,
published with the existing lease checks for concurrent updates.

## Recovery cache retention

The Day 1 GDI cache retains one checkpoint per compatible cache version, with a
one-hour minimum age before older copies become candidates. Deletion also
requires a still-present newer checkpoint whose expected main-branch producer
completed successfully, including its build, publication, and cache-save steps.
Unknown or failed evidence prevents deletion. Recent-cycle numeric history
inside the retained checkpoint remains available. RAP and native CAM pairs and
unrecognized cache families retain their existing policies.

The storage workflow records actual deleted cache IDs, bytes, and replacement
proof in `diagnostics/storage/cache-cleanup.json`, alongside its existing before
and after storage reports. Already-absent caches are not counted as newly freed
space.

## Display and outage recovery

- HRRR maximum-ratio and median-ratio legends now describe their respective
  statistics correctly.
- HRRR no longer preloads all 20 large images on startup. It prepares selected
  overlays with at most two image loads at a time, preserving native resolution
  and the previous visible package if a selected image cannot be loaded.
- NWM transparency retains the user's chosen value across freshness checks,
  expiration, and recovery. Expired imagery remains hidden if its slider moves.
- Lightning JSON requests have a 15-second deadline including body transfer;
  LightningCast image preloads have a 20-second deadline. Refresh locks release
  after failures so a later poll can retry the same manifest.
- HRRR diagnostics and TLE imagery expire using their respective valid ending
  times. The menu preserves selection and opacity and displays an expiry notice.
- MPDs with valid ending timestamps are independently pruned every 30 seconds
  and when the tab returns to focus, including during failed or stalled refreshes.

## Regression coverage

Before publication, the publisher verifies that every local script and stylesheet
referenced by `index.html` exists in the final snapshot.

The interface workflow runs `tools/test_pages_snapshot.py` and
`tools/test_dashboard_resilience.cjs` in addition to its existing checks. These
exercise real local Git publication, source deletion with live data retention,
retired-file exclusion, full-source preservation, request timeout recovery,
separate HRRR validity windows, retained opacity, and MPD expiry during outages.
Cache retention tests verify producer and replacement checks before deletion.
