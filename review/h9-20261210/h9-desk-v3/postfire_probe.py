from acquire import *
h=R/'la-20261201';urls={'eaton-sciencebase':'https://www.sciencebase.gov/catalog/item/6838d149d4be025925747189?format=json','palisades-sciencebase':'https://www.sciencebase.gov/catalog/item/6838d17ed4be02592574719a?format=json','eaton-static':'https://landslides.usgs.gov/static/landslides-realtime/fires/eat2025/','county-gauge':'https://dpw.lacounty.gov/wrd/rainfall/','pwfdf-gis':'https://earthquake.usgs.gov/arcgis/rest/services/ls/pwfdf/MapServer?f=pjson'}
def one(item):
 k,u=item
 try:b,j=whole(h/(k+'.txt'),u);print(k,len(b),b[:150],flush=True)
 except Exception as e:print(k,repr(e),flush=True)
with ThreadPoolExecutor(5) as e:list(e.map(one,urls.items()))
