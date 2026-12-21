from pathlib import Path
import json,concurrent.futures
P=Path(__file__).resolve().parent;R=P/'raw'/'source-audit';R.mkdir(exist_ok=True)
a={'__file__':str(P.parent/'synergy/acquire.py'),'__name__':'imported'};exec((P.parent/'synergy/acquire.py').read_text().split("if __name__=='__main__':")[0],a);whole=a['whole']
urls={'pima.html':'https://alertmap.rfcd.pima.gov/Gmap/Gmap.html','cimss.html':'https://cimss.ssec.wisc.edu/probsevere/lc/','cspp.html':'https://cimss.ssec.wisc.edu/csppgeo/lightningcast.html','ffg-service.json':'https://mapservices.weather.noaa.gov/raster/rest/services/precip/rfc_gridded_ffg/MapServer?f=pjson','abq.html':'https://amafca.org/telemetry-water-depth/','iem-archive.html':'https://mesonet.agron.iastate.edu/archive/data/2024/06/30/model/ffg/'}
def run(i):
 k,u=i
 try:whole(R/k,u,4<<20);return k,'retrieved'
 except Exception as e:return k,repr(e)
with concurrent.futures.ThreadPoolExecutor(6)as e:
 for z in e.map(run,urls.items()):print(z,flush=True)
