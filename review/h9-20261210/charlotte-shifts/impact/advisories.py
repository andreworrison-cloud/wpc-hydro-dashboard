"""Supplemental areal flood advisories/warnings: separate from the frozen flash-flood-warning benchmark."""
from collect import *
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--cache',type=Path,required=True);a=ap.parse_args();assert (C.parent/'freeze.json').exists();seen={};src={};rows=[]
 def query(arg):
  s,w=arg;t=parse(s['start_utc']);u=parse(s['end_utc']);url=API+f'vtec/sbw_interval.geojson?begints={gui(t-D(days=3))}&endts={gui(u+D(hours=24))}&wfo={w}&ph=FA&only_new=false&include_can=true';p=a.cache/(sha(url.encode())[:24]+'.bin');
  if not p.exists():p.write_bytes(urlopen(url,timeout=60).read());
  raw=p.read_bytes();src[url]=sha(raw)
  for f in json.loads(raw)['features']:
   v=f['properties'];b,e=v['utc_polygon_begin'],v['utc_polygon_end'];typ=v['ph_sig'];
   if v['wfo']==w and typ in ['FA.Y','FA.W'] and b<e and e>s['start_utc'] and b<s['end_utc'] and f['geometry'] and G.Intersects(ogr.CreateGeometryFromJson(json.dumps(f['geometry']))):
    k=v['product_id'];rows.append(dict(shift_id=s['shift_id'],wfo=w,event=v['eventid'],type=typ,action=v['status'],version_begin_utc=b,version_end_utc=e,bulletin=API+'nwstext/'+k));
 with ThreadPoolExecutor(6) as pool:list(pool.map(query,[(s,w) for s in csv.DictReader(C.open()) for w in WFO()]));
 for r in rows:
  url=r['bulletin'];path=a.cache/(sha(url.encode())[:24]+'.bin')
  if not path.exists():path.write_bytes(urlopen(url,timeout=50).read())
  raw=path.read_bytes();src[url]=sha(raw);s=raw.decode();assert issued(s,url)==r['version_begin_utc'] and 'K'+r['wfo']+'.'+r['type']+'.'+str(r['event']).zfill(4)+'.' in s
 cols='shift_id wfo event type action version_begin_utc version_end_utc bulletin'.split();csvw('areal-context.csv',cols,sorted(rows,key=lambda r:(r['shift_id'],r['version_begin_utc'],r['wfo'],r['event'])));jsonw('areal-sources.json',src);print([(r['shift_id'],r['type'],r['wfo'],r['event']) for r in rows])
if __name__=='__main__':main()
