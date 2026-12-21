from acquire import *
j=json.loads((P/'publish/atlanta-guidance-correction.json').read_text());d=j['original_grib'];b,m=whole(R/'atl-20261204'/'ffg16.grib2',d['url']);assert hashlib.sha256(b).hexdigest()==d['sha256'];print('original FFG bytes match')
