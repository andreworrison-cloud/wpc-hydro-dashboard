from pathlib import Path
import concurrent.futures, json
P=Path(__file__).resolve().parent;R=P/'raw'/'source-audit';s={'__file__':str(P.parent/'synergy/acquire.py'),'__name__':'imported'};exec((P.parent/'synergy/acquire.py').read_text().split("if __name__=='__main__':")[0],s);whole=s['whole']
names=['archived_v3.js','historicPrecipOverview.js','precipmass_v3.js','rainfall_v3.js','rainmap_v3_radar_sgis.js','util.js']
with concurrent.futures.ThreadPoolExecutor(6)as ex:
 futures={ex.submit(whole,R/n,'https://alertmap.rfcd.pima.gov/Gmap/gmap_files/js/'+n,2<<20):n for n in names}
 for f in concurrent.futures.as_completed(futures):
  try:f.result();print(futures[f],'ok')
  except Exception as e:print(futures[f],repr(e))
