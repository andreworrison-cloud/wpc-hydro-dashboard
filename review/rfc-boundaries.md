# River Forecast Center boundaries

Dashboard Utilities → Map Reference Overlays → **River Forecast Center (RFC) Boundaries**. Off by default. Only the outline is drawn; the reference layer does not capture map clicks, change active raster selection or affect FFG calculations. A dark casing keeps the pale gold line visible across basemaps.

Source: [NOAA/NWS reference map, RFC borders, layer 11](https://mapservices.weather.noaa.gov/static/rest/services/nws_reference_maps/nws_reference_map/FeatureServer/11). Retrieved 2026-12-10; source-provided GIS file date 2026-03-13 17:59:08 UTC. The service returns **14 records representing 13 RFCs**; both West Gulf records, including the small southern Texas coastal geometry, are included under WGRFC.

The committed GeoJSON is a map display derivative: geographic WGS84, NWS server generalization 0.006 degrees, four decimal places, no polygon fill. The 13 named line features retain 2,182 rings with 56,655 coordinate pairs. Six collapsed, non-area Alaska-Pacific rings are omitted. Map shapes are for interpreting seams, not for basin or gridded attribution. Geometry is fetched from this repository only on first use and cached for the page session. No recurring publisher is needed.

For a source revision, run `python tools/build_rfc_boundaries.py --output /tmp/rfc-reviewed.geojson`, confirm the distinct RFC identities and check geographically separated parts before replacing the versioned static asset and its URL in app.js. Keep the source file date distinct from retrieval date. Current asset SHA-256: `af0ae4c430ae2eaa447f7a92cb00d4a47dcd28ac8032a0bdce75acb67adb1248`.

On December 10 Chromium/Leaflet rendered all 13 outlines with casing on the current dashboard build. Exercised delayed-load/off, simulated fetch failure/retry, all 15 basemap selections, zoom, narrow viewport and Restore defaults. External tile feeds were isolated in those functional checks.
