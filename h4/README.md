# Historical postfire context • Colorado 2020

Review layer under **Wildfire / Burn Scar Context → Burn severity & satellite change**. Off by default. Select a fire, map and (where available) drainage. Change the date pair, opacity or zoom; click a mapped pixel to read its displayed class or approximate change. Turn off to remove the raster, outline, tooltip and legend. This is a fixed historical collection independent of the radar clock and current WFIGS incident feeds. There is no refresh job, forecast score, burn-age decay or all-clear.

## Sources and dates

USDA Forest Service, Geospatial Technology and Applications Center, BAER Imagery Support Program. **Preliminary data**, not an advisory. Agency soil burn severity (SBS) classification at 20 m; the year in the selector is the fire year. The legend gives the release month. Each link is the source archive.

| Fire | Soil display | Satellite data | Shared pixels |
| --- | --- | --- | ---: |
| Cameron Peak | [Oct 2023](https://edcintl.cr.usgs.gov/downloads/sciweb1/shared/MTBS_Fire/data/baer/cameron_peak_co4060910587920200813_sbs.zip) | NASA HLS-VI S30 v2.0, 30 m; Jun 26 2018, Jun 15 2021 and 2022 | 809,321 |
| East Troublesome | [Oct 2023](https://edcintl.cr.usgs.gov/downloads/sciweb1/shared/MTBS_Fire/data/baer/east_troublesome_co4020310623920201014_sbs.zip) | Sentinel-2 L2A, 20 m; Jun 26 2018, Jun 15 2022, Jun 25 2023 | 1,920,569 |
| Grizzly Creek | [Nov 2020](https://edcintl.cr.usgs.gov/downloads/sciweb1/shared/MTBS_Fire/data/baer/grizzlycreek_sbs.zip) | Sentinel-2 L2A, 20 m; Jun 11 2019, Jun 15 2021 and 2022 | 317,922 |

Soil shares use native classified cell centers within the area, excluding outside/unclassified. Revised maps cannot describe what was available to forecasters in 2021. The soil and satellite outlines can differ. Satellite summaries retain fixed study footprints from [Cameron Peak via E. Tulanowski / CSU](https://www.arcgis.com/home/item.html?id=c691af5b5ec84e428a836ae7b75fe666), [East Troublesome via CSU](https://www.arcgis.com/home/item.html?id=a1e0c0bf625f4b87a7f508baf190fa51), or the Grizzly Creek agency mask. Full-fire satellite coverage uses that footprint; drainage coverage uses the whole drainage. Gray means no common sample. Outlines are simplified for display; the selected drainage does not crop the image. No verified drainage set is included for Grizzly Creek.

Satellite difference = **later minus earlier** (opposite to conventional prefire minus postfire dNBR). NBR uses near infrared and shortwave infrared; NBR2 uses two shortwave infrared bands. NDVI is a greenness index and NDMI is a vegetation moisture index. Cameron Peak uses common HLS support across four indices. East Troublesome and Grizzly Creek use Sentinel-2 B8A/B12 NBR on clear vegetation or bare land on all three dates. Contains modified Copernicus Sentinel data (2018, 2019, 2021–23) via Element 84 Earth Search and Google Cloud. The third date is part of a retrospective display mask, not an event-time predictor. Vegetation change, scene differences and snow can affect these indices. No index measures hydrologic recovery.

Study outlines adapted and simplified from [Sears, Kampf, Miller, Barnard, Richardson & Loya (2026)](https://www.hydroshare.org/resource/ea6c69ffe09d4466bfd10949c16d3bed/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), plus USGS NLDI upstream basins for Black Hollow and Sheep Creek.

## Review checks

Serve via HTTPS or localhost. The catalog records bounds, dimensions, SHA-256 digests and native summaries. Projected EPSG:3857 display images use nearest-neighbor sampling and transparent exterior. Changes are binned at 0.01 and saturated at ±1; medians use finer data. No map PNG loads before selection. A failed digest or decode removes the old image and provides a retry. Try changing fires during a load, clearing the map and restoring it, and selecting an active WFIGS layer alongside this one. The optional layer may be omitted if the catalog or module is unavailable.
