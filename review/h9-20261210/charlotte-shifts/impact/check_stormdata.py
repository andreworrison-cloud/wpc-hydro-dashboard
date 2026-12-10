"""Supplement Charlotte-area preliminary LSR search with later NCEI Storm Data, never as an as-issued input.
Check flood-event onsets / approximate damage path beginning or ending in domain; also linked locations.
"""
import argparse,csv,datetime as dt,gzip,hashlib,io,json
from pathlib import Path
from urllib.request import urlopen
from collect import B,C,P,WFO,csvw,parse,stamp,sha
BASE='https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/';VER='20261119'
def main():
 p=argparse.ArgumentParser();p.add_argument('--cache',type=Path,required=True);a=p.parse_args();a.cache.mkdir(exist_ok=True,parents=True);shifts=list(csv.DictReader(C.open()));assert len(shifts)==6 and (C.parent/'freeze.json').exists();offices=WFO();src={}
 def get(k):
  fn=f'StormEvents_{k}-ftp_v1.0_d2025_c{VER}.csv.gz';cache=a.cache/fn
  if not cache.exists():cache.write_bytes(urlopen(BASE+fn,timeout=70).read())
  b=cache.read_bytes();src[k]=dict(url=BASE+fn,sha256=sha(b));return csv.DictReader(io.TextIOWrapper(gzip.GzipFile(fileobj=io.BytesIO(b)),encoding='cp1252'))
 def near(y,x):return bool(y and x and B[0]<=float(x)<B[2] and B[1]<float(y)<=B[3])
 locations={}
 for r in get('locations'):
  if near(r['LATITUDE'],r['LONGITUDE']):locations.setdefault(r['EVENT_ID'],[]).append((r['LATITUDE'],r['LONGITUDE'],r['LOCATION']))
 rows=[];after=[];cols='shift_id event_id event_type begin_utc end_utc point_in_box start_inside_shift begin_location coordinates source event_url'.split()
 for r in get('details'):
  if r['WFO'] not in offices or r['EVENT_TYPE'] not in ('Flash Flood','Flood'):continue
  offs={'CST-6':-6,'EST-5':-5}[r['CZ_TIMEZONE']];tz=dt.timezone(dt.timedelta(hours=offs));val=lambda pre:stamp(dt.datetime.strptime(r[pre+'_DATE_TIME'],'%d-%b-%y %H:%M:%S').replace(tzinfo=tz));begin=val('BEGIN');end=val('END');eid=r['EVENT_ID'];xy=';'.join(f'{y},{x}' for y,x,_ in locations.get(eid,[]));where=[]
  if near(r['BEGIN_LAT'],r['BEGIN_LON']):where.append('begin')
  if near(r['END_LAT'],r['END_LON']):where.append('end')
  if xy:where.append('linked')
  if not where:continue
  for s in shifts:
   if parse(begin)<parse(s['end_utc'])+dt.timedelta(hours=6) and end>=s['start_utc']:
    (rows if begin<s['end_utc'] else after).append(dict(shift_id=s['shift_id'],event_id=eid,event_type=r['EVENT_TYPE'],begin_utc=begin,end_utc=end,point_in_box=';'.join(where),start_inside_shift=int(s['start_utc']<=begin<s['end_utc']),begin_location=r['BEGIN_LOCATION'],coordinates=xy,source=r['SOURCE'],event_url='https://www.ncdc.noaa.gov/stormevents/eventdetails.jsp?id='+eid))
 csvw('stormdata-context.csv',cols,rows);csvw('stormdata-after.csv',cols,after);(P/'stormdata-sources.json').write_text(json.dumps(src,indent=2)+'\n');print(rows)
if __name__=='__main__':main()
