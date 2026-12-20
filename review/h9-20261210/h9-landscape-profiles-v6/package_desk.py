from pathlib import Path
import json,gzip,base64
P=Path(__file__).resolve().parent;p=P/'out/desk-data.json';D=json.load(p.open())
def points(g):return [p for poly in ([g['coordinates']]if g['type']=='Polygon'else g['coordinates']) for ring in poly for p in ring]
D['states']=[f for f in D['states'] if f.get('geometry',{}).get('type')in ['Polygon','MultiPolygon'] and any(-125<=x<=-65 and 24<=y<=50 for x,y,*_ in points(f['geometry']))]
for v in D['states']:
 xy=points(v['geometry']);v['bounds']=[min(x[0]for x in xy),min(x[1]for x in xy),max(x[0]for x in xy),max(x[1]for x in xy)]
p.write_text(json.dumps(D,separators=(',',':'),ensure_ascii=True)+'\n')
t=(P/'desk.html').read_text();(P/'out/H9-Landscape-Research-Desk.html').write_text(t.replace('PAYLOAD',base64.b64encode(gzip.compress(p.read_bytes(),compresslevel=9,mtime=0)).decode()))
