# St. Louis · What the desk could know, July 26, 2022

All 37 WFO St. Louis flash flood report records in the radar study rectangle (34 unique rounded coordinates) had an active official flash flood warning **at their reported occurrence**. This case tests attention *within an already warned area*. The warnings and reports do not establish H9 warning lead time or a false-alarm rate.

| UTC | Independent benchmark |
|---|---|
| 06:16 | [Warning #14](https://mesonet.agron.iastate.edu/api/1/nwstext/202207260616-KLSX-WGUS53-FFWLSX) covered parts of the western metro. Ohmes Road near Cottleville was reported closed at 06:53; the [original LSR](https://mesonet.agron.iastate.edu/api/1/nwstext/202207260654-KLSX-NWUS53-LSRLSX) was issued at 06:54. |
| 07:04 | [Warning #15](https://mesonet.agron.iastate.edu/api/1/nwstext/202207260704-KLSX-WGUS53-FFWLSX) covered much of the St. Louis urban core; radar indicated. |
| 08:00 / 08:09 | #14 and then [#15](https://mesonet.agron.iastate.edu/api/1/nwstext/202207260809-KLSX-WGUS73-FFSLSX) carried observed/considerable tags. The latter cited impassable roads reported by law enforcement. Thus emergency issuance is not the first indication of flooding. |
| 08:36 | New [Warning #18 / Flash Flood Emergency](https://mesonet.agron.iastate.edu/api/1/nwstext/202207260836-KLSX-WGUS53-FFWLSX), tagged observed/catastrophic, cited flooding threatening homes and submerging vehicles in Creve Coeur, Frontenac, Ladue and Maryland Heights. Seven in-domain report occurrences by then; **six** corresponding LSR bulletins already issued. A University City rescue reported as occurring at 08:35 appeared in an 08:43 bulletin. |
| 12:40 / 14:26 | #18 stepped down to observed/considerable and then observed without a damage tag. At 16Z 34/37 in-domain LSRs were already issued. One Hazelwood record with an 11:30Z July 26 event time was not issued until July 29. |

Across the nine LSX FF.W events and 23 polygon revisions beginning that day, 13 of the 37 in-domain reports were in the active *emergency* at the time of occurrence. The other 24 were also warned. [NWS St. Louis's event review](https://www.weather.gov/lsx/July262022Flooding) independently describes the sustained training rain and impacts.

**Geography and bias.** The fixed numerical radar box is west/east −91.3/−89.6, south/north 38.0/39.3. All LSX-office flash flood LSRs with occurrence 04–16Z are retained (43 records, 39 unique coordinates), with the radar-domain flag in [report_spatial.csv](report_spatial.csv). Only eight in-domain records (seven unique coordinates) intersect one or more of the ten basins passing the discharge/geometry screen. Reports cluster near publicly observed roads, residences and gauges; two metro LSRs specifically describe mesonet stage thresholds and should not count as independent corroboration of the same underlying gauge peak. These are report points rounded to 0.01°, not geocoded flood extents or verified contributing sewersheds. An unsupported area or an upstream basin with no LSR cannot be called flood-free. Eligible and excluded basins are both retained in [basin_benchmarks.csv](basin_benchmarks.csv); overlapping/nested catchments are not independent trials.

**Reproduction.** Run in this directory:

```sh
python rebuild_impact.py --cache /tmp/stl-impact --out .
/usr/bin/python3 spatial_audit.py
```

The first script uses the IEM's LSX LSR point collection and retrieves every LSX LSR bulletin indexed on July 26–29, including later summaries. Match event time (CDT→UTC), city, latitude and longitude; require an exact normalized remark in the earliest matching bulletin, assert no duplicate keys, and verify all original event keys are included. Different events sharing a rounded coordinate are retained as separate reports in [reports.csv](reports.csv); use unique coordinates or the first occurrence at each coordinate for spatial denominators. The actual first LSR issuance is an earliest **documented public bulletin**, not a guaranteed WPC receipt time or the first time any dispatcher knew of flooding.

For [warning_polygons.geojson](warning_polygons.geojson), IEM's VTEC polygon interval archive supplies versioned geometries. All bulletin issue times are validated against the plain-language CDT timestamp in the original NWS text; damage/observation tags and emergency headlines are parsed from that version. Apply half-open intervals `begin_utc ≤ desk clock < end_utc`; versions reflect changes and expirations. This is post-event reconstruction of public issuance, not raw message-ingest telemetry. [sources.json](sources.json) records inputs, hashes and original URLs; the randomly named GeoJSON collection can have a different byte hash on requery while its features remain unchanged.

The second script uses GDAL/OGR and the frozen gauge-site geometry and discharge-QC tables in the adjacent gauges folder. Overlay by rounded report coordinate and valid/issuance time; warning fractions use unions in CONUS Albers equal-area EPSG:5070. A within-750 m boundary flag identifies location ambiguity relative to *any* candidate basin. Published warnings are benchmarks, not labels for all pixels within them.
