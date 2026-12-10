"""Cross-compare frozen NWIS increment ledger against individual official OGC Water observations for shifts 1–2."""
import json,csv,gzip,hashlib,argparse,io
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen,Request
P=Path(__file__).resolve().parent;U='https://api.waterdata.usgs.gov/ogcapi/v0/collections/continuous/items?'
def main(cache):
 with gzip.open(P/'rain-increments.csv.gz','rt') as f:d={(x['shift_id'],x['rain_site'],x['time']):x for x in csv.DictReader(f)}
 st=list(csv.DictReader((P/'rain-stations.csv').open()));shifts=list(csv.DictReader((P/'shifts.csv').open()))[:2];records=[]
 for s in shifts:
  for g in st:
   sid=s['shift_id'];stn=g['rain_site'];fp=cache/f'{sid}-{stn}.json.gz';url=U+urlencode(dict(f='json',monitoring_location_id=stn,parameter_code='00045',datetime=s['start_utc']+'/'+s['end_utc'],limit=1000));
   if not fp.exists():
    with urlopen(Request(url,headers={'User-Agent':'H9-local-precip-check'}),timeout=60) as response:b=response.read()
    fp.write_bytes(gzip.compress(b,mtime=0))
   b=gzip.decompress(fp.read_bytes());j=json.loads(b);assert not any(l['rel']=='next' for l in j['links']);n=0
   for f in j['features']:
    v=f['properties'];t=v['time'].replace('+00:00','Z');
    if v['time_series_id']==g['rain_series'] and s['start_utc']<t<=s['end_utc']:
     r=d[(sid,stn,t)];assert float(r['value'])==float(v['value']) and r['status']==v['approval_status'];n+=1
   assert n==72;records.append(dict(shift_id=sid,rain_site=stn,compared=n,url=url,sha256=hashlib.sha256(b).hexdigest()))
 (P/'rain-api-crosscheck.json').write_text(json.dumps(dict(equal_values_and_status=sum(r['compared'] for r in records),method='Exact paired time, gauge, value and approval. 40 official OGC query responses for the first two shifts checked against the legacy NWIS six-shift ledger.',responses=records),indent=1)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--cache',type=Path,required=True);main(p.parse_args().cache)
