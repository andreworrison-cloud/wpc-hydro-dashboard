from probe import *
urls={'eat-sbs.zip':'https://edcintl.cr.usgs.gov/downloads/sciweb1/shared/MTBS_Fire/data/baer/eaton_ca3419211810520250108_sbs.zip','pal-sbs.zip':'https://edcintl.cr.usgs.gov/downloads/sciweb1/shared/MTBS_Fire/data/baer/palisades_ca3406811855120250107_sbs.zip','bridge-page':'https://burnseverity.cr.usgs.gov/baer/fsunits-districtsxlsx-sheet1/angeles-national-forest','eat-page':'https://burnseverity.cr.usgs.gov/baer/node/2417','pal-page':'https://burnseverity.cr.usgs.gov/baer/node/2443'}
with concurrent.futures.ThreadPoolExecutor(5) as p:list(p.map(get,urls.items()))
