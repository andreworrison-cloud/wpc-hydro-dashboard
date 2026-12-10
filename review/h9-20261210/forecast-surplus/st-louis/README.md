# Preselected inland flood: St. Louis Lambert, 26 July 2022

This single-site check uses the location of the official St. Louis observing station (KSTL; 38.7525°N, 90.3734°W), fixed before sampling the forecast. [NWS St. Louis documented](https://www.weather.gov/lsx/July262022Flooding) a training convective complex, numerous water rescues and widespread road/home flooding across the **metro area**. Its **8.64 inches** at Lambert was a daily climatological record; it is not the six-hour observation. The confirmed metro flood does not establish an inundation depth at the station.

| Matched 03–09Z at KSTL | Inches |
|---|---:|
| HRRR 00Z forecast | 1.1502 |
| 00Z six-hour FFG | 4.1339 |
| Forecast surplus | **−2.9836** |
| Verifying MRMS precipitation | 4.5157 |
| Observed amount relative to that FFG | +0.3819 |

The HRRR forecast fell **3.37 inches short of the verifying precipitation** at this site. This shows why a negative surplus cannot clear an area of concern: it is sensitive to the model's placement and amount of rain. A one-site comparison cannot distinguish displacement from amplitude error or establish national skill.

**Window and interpretation.** Sum the six hourly HRRR forecast APCP records ending 04–09Z from the July 26 00Z cycle. Compare the native HRRR grid cell containing the fixed location to the six-hour FFG in the corresponding native guidance grid cell. Sample the independent NOAA MRMS six-hour multisensor Pass 2 QPE ending 09Z at the same site (03–09Z, 10 pm–4 am CDT). Check the gauge independently: six routine hourly KSTL METARs covering **02:51–08:51Z** total about **4.81 inches** (plus a trace), at temperatures well above freezing. This is a nearby observation window, not an exact UTC-hour gauge total. MRMS incorporates gauges; these two observations need not be statistically independent of one another.

**Availability limitation.** Six-hour FFG in the [IEM archived 00Z numerical file](https://mesonet.agron.iastate.edu/archive/data/2022/07/26/model/ffg/5kmffg_2022072600.grib2) has an internal 00Z reference. The archive file's HTTP Last-Modified is **27 July 13:40:27Z**, after the event, and its directory has no 01Z or 02Z snapshots for that day. This is a **nominal-time historical comparison**; neither on-time dissemination nor immutability as of 03Z is established. Do not count it as a certified as-issued operational score. Record original source/receipt times when building prospective cases.

**Reproduction.** Run `python stl.py` (GDAL with GRIB, NumPy, internet). [Numeric receipt](result.json) gives field ranges, hashes, NOAA archive times, grid indices, hourly forecast amounts, and comparison in inches. HRRR APCP is total precipitation water equivalent; the observed warm rain and thunderstorm reports here support warm-rain interpretation but the script is not a forecast phase classifier. Independent point and areal observations differ in spatial support.
