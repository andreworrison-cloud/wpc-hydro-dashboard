"""Collect LSX archive versions and geocoded reports only after a rainfall-selected manifest exists.
Run: /usr/bin/python3 collect.py --cache /tmp/h9-iem
"""
import argparse,csv,datetime as dt,hashlib,json,re,time,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request,urlopen
from zoneinfo import ZoneInfo
from osgeo import ogr
P=Path(__file__).resolve().parent;C=P.parent/'cohort'/'shifts.csv';API='https://mesonet.agron.iastate.edu/api/1/'
B=(-90.59,38.40,-90.07,38.90);G=ogr.CreateGeometryFromWkt('POLYGON ((-90.59 38.4,-90.07 38.4,-90.07 38.9,-90.59 38.9,-90.59 38.4))')
D=dt.timedelta;tz=dt.timezone.utc
parse=lambda t:dt.datetime.fromisoformat(t.replace('Z','+00:00'))
stamp=lambda t:t.astimezone(tz).strftime('%Y-%m-%dT%H:%M:%SZ')
sha=lambda data:hashlib.sha256(data).hexdigest()
cols='shift_id report_id location lat lon impact_valid_utc bulletin_issue_utc source description first_bulletin archive_index_bulletin location_ordinal later_revision'.split()
def csvw(n,cols,rows):
 with (P/n).open('w',newline='') as f:
  w=csv.DictWriter(f,cols);w.writeheader();w.writerows(rows)
def jsonw(n,data): (P/n).write_text(json.dumps(data,indent=1)+'\n')
def norm(t):return ' '.join((t or '').upper().split())
def issued(text,k):
 m=re.search(r'^(\d{1,4})\s*([AP]M)\s+(CDT|CST)\s+\w{3}\s+(\w{3})\s+(\d{1,2})\s+(20\d\d)\s*$',text,re.I|re.M);assert m,(k,text[:240]);local=dt.datetime.strptime(f'{m[4]} {m[5]} {m[6]} {m[1].zfill(4)} {m[2]}'.upper(),'%b %d %Y %I%M %p').replace(tzinfo=ZoneInfo('America/Chicago'));assert local.tzname()==m[3].upper();return stamp(local)
def entries(s):
 exp=r'^(\d{3,4})\s+([AP]M)\s+FLASH FLOOD\s+(.+?)\s+(\d+\.\d+)N\s+(\d+\.\d+)W\s*\n\s*(\d+/\d+/\d+)'
 for hh,ap,city,y,x,date in re.findall(exp,s,re.M|re.I):
  valid=dt.datetime.strptime(date+' '+hh.zfill(4)+' '+ap.upper(),'%m/%d/%Y %I%M %p').replace(tzinfo=ZoneInfo('America/Chicago'));yield stamp(valid),norm(city),float(y),-float(x)
def gui(t):return t.strftime('%Y-%m-%dT%H:%MZ')
def main():
 arg=argparse.ArgumentParser();arg.add_argument('--cache',type=Path,required=True);a=arg.parse_args();a.cache.mkdir(exist_ok=True,parents=True);ss=list(csv.DictReader(C.open()));assert ss;receipts={};warnings=[];reports=[];outside=[];stats=[]
 def get(url):
  path=a.cache/(sha(url.encode())[:24]+'.bin');
  if not path.exists():
   for i in range(4):
    try:
     with urlopen(Request(url,headers={'User-Agent':'hydrology-dashboard-review/1'}),timeout=50) as f:body=f.read();assert f.status==200 and body
     path.write_bytes(body);break
    except Exception:
     if i==3:raise
     time.sleep(i+1)
  body=path.read_bytes();receipts[url]={'sha256':sha(body),'size':len(body)};return body
 for q in ss:
  sid=q['shift_id'];t=parse(q['start_utc']);u=parse(q['end_utc']);start,end=stamp(t),stamp(u);earliest=stamp(t-D(minutes=15));assert u-t==D(hours=6)
  # Extra lead/lag guards against updates to warnings predating a desk shift. Only true intersecting version intervals survive below.
  wurl=API+f'vtec/sbw_interval.geojson?begints={gui(t-D(days=2))}&endts={gui(u+D(days=1))}&wfo=LSX&ph=FF&only_new=false&include_can=true'
  wdata=json.loads(get(wurl))['features'];ws=[]
  for f in wdata:
   prop=f['properties'];a0=prop['utc_polygon_begin'];b0=prop['utc_polygon_end'];
   if prop['wfo']!='LSX' or prop['ph_sig']!='FF.W' or not (earliest<b0 and a0<end and a0<b0):continue
   if f['geometry'] and G.Intersects(ogr.CreateGeometryFromJson(json.dumps(f['geometry']))):ws.append(f)
  lurl='https://mesonet.agron.iastate.edu/geojson/lsr.php?sts='+t.strftime('%Y%m%d%H%M')+'&ets='+u.strftime('%Y%m%d%H%M')+'&wfos=LSX';ls=json.loads(get(lurl))['features'];selected=[]
  for f in ls:
   p=f['properties'];x,y=p['lon'],p['lat'];
   if not(start<=p['valid']<end and B[0]<=x<B[2] and B[1]<=y<B[3]):continue
   if p['typetext']=='FLASH FLOOD':selected.append(p)
   elif p['typetext'] in ('FLOOD','HEAVY RAIN','DEBRIS FLOW','LANDSLIDE'):outside.append(dict(shift_id=sid,event_type=p['typetext'],valid_utc=p['valid'],lon=x,lat=y,bulletin=API+'nwstext/'+p['product_id']))
  ids={f['properties']['product_id'] for f in ws}|{p['product_id'] for p in selected};day=t.date();last=u.date()+D(days=2)
  for p in selected:last=max(last,dt.datetime.strptime(p['product_id'][:8],'%Y%m%d').date())
  while day<=last:
   listing=json.loads(get(API+f'nws/afos/list.json?cccc=KLSX&pil=LSRLSX&date={day}'))['data'];ids.update(r['product_id'] for r in listing);day+=D(days=1)
  def readtext(k):return k,get(API+'nwstext/'+k).decode('utf-8')
  with ThreadPoolExecutor(5) as pool:tx=dict(pool.map(readtext,sorted(ids)))
  for f in ws:
   p=f['properties'];k=p['product_id'];s=tx[k];issue=issued(s,k);ev=p['eventid'];assert re.search(r'KLSX\.FF\.W\.'+f'{ev:04}',s) and issue==p['utc_polygon_begin'],(k,issue,p['utc_polygon_begin']); tag=lambda name:(re.findall(r'^'+name+r'\.\.\.(.+?)\s*$',s,re.I|re.M) or [''])[0].strip().upper()
   warnings.append(dict(type='Feature',properties=dict(shift_id=sid,event=ev,action=p['status'],begin_utc=p['utc_polygon_begin'],end_utc=p['utc_polygon_end'],emergency=bool(re.search(r'\.\.\.FLASH FLOOD EMERGENCY',s,re.I)),damage=tag('FLASH FLOOD DAMAGE THREAT'),observed=tag('FLASH FLOOD'),product=k,bulletin=API+'nwstext/'+k),geometry=f['geometry']))
  keys={}
  for k,s in tx.items():
   if '-LSRLSX' in k:
    for valid,city,y,x in entries(s):
     if start<=valid<end and B[0]<=x<B[2] and B[1]<=y<B[3]:keys.setdefault((valid,city,y,x),[]).append((issued(s,k),k))
  assert set(keys)=={(p['valid'],norm(p['city']),p['lat'],p['lon']) for p in selected},(sid,keys,selected)
  seen={};reported=set();n0=len(reports)
  for p in sorted(selected,key=lambda v:(v['valid'],v['lat'],v['lon'],v['city'])):
   key=(p['valid'],norm(p['city']),p['lat'],p['lon']);first,k=min(keys[key]);assert first>=p['valid'];signature=key+(norm(p['remark']),)
   if signature in reported:continue
   reported.add(signature);xy=p['lat'],p['lon'];seen[xy]=seen.get(xy,0)+1
   reports.append(dict(shift_id=sid,report_id=f'LSX-{sid}-{len(reports)-n0+1:02}',location=p['city'],lat=p['lat'],lon=p['lon'],impact_valid_utc=p['valid'],bulletin_issue_utc=first,source=p['source'],description=p['remark'],first_bulletin=API+'nwstext/'+k,archive_index_bulletin=API+'nwstext/'+p['product_id'],location_ordinal=seen[xy],later_revision=int(norm(p['remark']) not in norm(tx[k]))))
  stats.append(dict(shift_id=sid,warning_versions=len(ws),warnings=len({f['properties']['eventid'] for f in ws}),reports=len(reports)-n0,report_locations=len(seen),other_context_bulletins=sum(p['shift_id']==sid for p in outside),n_lsr_texts_scanned=sum('-LSRLSX' in k for k in tx),archive_lsr_query=lurl,archive_warning_query=wurl))
 csvw('reports.csv',cols,reports);csvw('other-context.csv','shift_id event_type valid_utc lon lat bulletin'.split(),outside);csvw('shifts.csv',list(stats[0]),stats);jsonw('warnings.geojson',dict(type='FeatureCollection',features=warnings));jsonw('sources.json',dict(cohort_manifest_sha256=sha(C.read_bytes()),sources=dict(sorted(receipts.items()))));print(stats)
if __name__=='__main__':main()
