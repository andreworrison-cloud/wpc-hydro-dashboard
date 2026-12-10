"""Separate impact-selected illustration. First archived occurrence in box strictly AFTER original last shift and before July 1, no weather inputs."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys,datetime as dt,csv,json,hashlib,argparse
from urllib.request import urlopen
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'impact'));from collect import WFO,B,hit,stamp,sha
START='2025-05-13T18:00:00Z';END='2025-07-01T00:00:00Z';parse=lambda s:dt.datetime.fromisoformat(s.replace('Z','+00:00'))
def main():
 a=argparse.ArgumentParser();a.add_argument('--cache',type=Path,required=True);args=a.parse_args();args.cache.mkdir(parents=True,exist_ok=True);start=parse(START);end=parse(END);waves=[];cuts=[start];
 while cuts[-1]<end:cuts.append(min(end,cuts[-1]+dt.timedelta(days=7)))
 for t,u in zip(cuts,cuts[1:]):
  def scan(w):
   url='https://mesonet.agron.iastate.edu/geojson/lsr.php?sts='+t.strftime('%Y%m%d%H%M')+'&ets='+u.strftime('%Y%m%d%H%M')+'&wfos='+w;f=args.cache/(sha(url.encode())[:24]+'.bin');
   if not f.exists():f.write_bytes(urlopen(url,timeout=45).read());
   raw=f.read_bytes();data=json.loads(raw);assert data['type']=='FeatureCollection';selected=[]
   for z in data['features']:
    r=z['properties'];
    if START<r['valid']<END and stamp(t)<=r['valid']<stamp(u) and hit(r['lon'],r['lat']) and r['typetext']=='FLASH FLOOD':selected.append(dict(wfo=w,valid_utc=r['valid'],lon=r['lon'],lat=r['lat'],location=r['city'],indexed_product_id=r['product_id']))
   return (dict(wfo=w,start=stamp(t),end_exclusive=stamp(u),url=url,sha256=sha(raw),in_box_flash_flood_records=len(selected)),selected)
  with ThreadPoolExecutor(3) as pool:got=list(pool.map(scan,WFO()))
  waves.extend(z[0] for z in got);rr=sorted([r for _,rs in got for r in rs],key=lambda r:(r['valid_utc'],r['lat'],r['lon'],r['location'],r['wfo']))
  if rr:break
 s=rr[0] if rr else None;rows=[]
 if s:
  d=parse(s['valid_utc']);t=d.replace(hour=6*(d.hour//6),minute=0,second=0,microsecond=0);sid=t.strftime('%Y%m%dT%HZ');rows.append(dict(shift_id=sid,start_utc=stamp(t),end_utc=stamp(t+dt.timedelta(hours=6))))
 with (P/'shifts.csv').open('w',newline='') as f:w=csv.DictWriter(f,['shift_id','start_utc','end_utc']);w.writeheader();w.writerows(rows)
 doc=dict(study='Impact-selected, NOT a trial shift',selection='First in-domain archived preliminary Flash Flood LSR occurrence strictly after original final shift and before July 1 00Z. Sort occurrence; ties by lat, lon, city, WFO. Stop after first nonempty 7-day interval.',begin_exclusive=START,end_exclusive=END,target=s,screened_index_queries=waves,sha256_manifest=sha((P/'shifts.csv').read_bytes()),sha256_original_manifest=sha((P.parent/'cohort/shifts.csv').read_bytes()),sha256_selection_script=sha(Path(__file__).read_bytes()));(P/'freeze.json').write_text(json.dumps(doc,indent=2)+'\n');print(rows,s)
if __name__=='__main__':main()
