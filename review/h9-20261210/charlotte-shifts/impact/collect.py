"""Audit effective warning versions and preliminary LSRs; the outcomes-blind rain manifest must be frozen first."""
import argparse,csv,datetime as dt,hashlib,json,re,time
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from pathlib import Path
from urllib.request import Request,urlopen
from zoneinfo import ZoneInfo
from osgeo import ogr
from offices import B,g as G
P=Path(__file__).resolve().parent;C=P.parent/'cohort'/'shifts.csv';API='https://mesonet.agron.iastate.edu/api/1/';WFO=lambda:sorted(json.loads((P/'offices.json').read_text())['office']['records'])
D=dt.timedelta;tz=dt.timezone.utc
parse=lambda t:dt.datetime.fromisoformat(t.replace('Z','+00:00'));stamp=lambda t:t.astimezone(tz).strftime('%Y-%m-%dT%H:%M:%SZ');sha=lambda d:hashlib.sha256(d).hexdigest();norm=lambda t:' '.join((t or '').upper().split());gui=lambda t:t.strftime('%Y-%m-%dT%H:%MZ')
cols='shift_id report_id location lat lon impact_valid_utc bulletin_issue_utc source description first_bulletin archive_index_bulletin location_ordinal later_revision wfo'.split()
def csvw(n,cols,rows):
 with (P/n).open('w',newline='') as f:w=csv.DictWriter(f,cols);w.writeheader();w.writerows(rows)
def jsonw(n,data):(P/n).write_text(json.dumps(data,indent=1)+'\n')
def issued(text,k):
 m=re.search(r'^(\d{1,4})\s*([AP]M)\s+(EDT|EST)\s+\w{3}\s+(\w{3})\s+(\d{1,2})\s+(20\d\d)\s*$',text,re.I|re.M);assert m,(k,text[:220]);local=dt.datetime.strptime(f'{m[4]} {m[5]} {m[6]} {m[1].zfill(4)} {m[2]}'.upper(),'%b %d %Y %I%M %p').replace(tzinfo=ZoneInfo('America/New_York'));assert local.tzname()==m[3].upper();return stamp(local)
def entries(s):
 exp=r'^(\d{3,4})\s+([AP]M)\s+FLASH FLOOD\s+(.+?)\s+(\d+\.\d+)N\s+(\d+\.\d+)W\s*\n\s*(\d+/\d+/\d+)';
 for hh,ap,city,y,x,date in re.findall(exp,s,re.M|re.I):
  yield stamp(dt.datetime.strptime(date+' '+hh.zfill(4)+' '+ap.upper(),'%m/%d/%Y %I%M %p').replace(tzinfo=ZoneInfo('America/New_York'))),norm(city),float(y),-float(x)
def hit(x,y):return B[0]<=x<B[2] and B[1]<y<=B[3]
def main():
 arg=argparse.ArgumentParser();arg.add_argument('--cache',type=Path,required=True);a=arg.parse_args();a.cache.mkdir(exist_ok=True,parents=True);ss=list(csv.DictReader(C.open()));assert len(ss)==6 and (C.parent/'freeze.json').is_file();receipts={};warnings=[];reports=[];outside=[];stats=[];activity=[];work=[]
 def get(url):
  b=a.cache/(sha(url.encode())[:24]+'.bin');
  if not b.exists():
   for n in range(4):
    try:
     with urlopen(Request(url,headers={'User-Agent':'hydrology-dashboard-science/1'}),timeout=40) as f:raw=f.read();assert f.status==200 and raw
     b.write_bytes(raw);break
    except Exception:
     if n==3:raise
     time.sleep(n+1)
  raw=b.read_bytes();receipts[url]={'sha256':sha(raw),'bytes':len(raw)};return raw
 begin_prefetch=[]
 for q in ss:
  t=parse(q['start_utc']);u=parse(q['end_utc'])
  for w in WFO():
   begin_prefetch.extend([API+f'vtec/sbw_interval.geojson?begints={gui(t-D(days=2))}&endts={gui(u+D(days=1))}&wfo={w}&ph=FF&only_new=false&include_can=true','https://mesonet.agron.iastate.edu/geojson/lsr.php?sts='+t.strftime('%Y%m%d%H%M')+'&ets='+u.strftime('%Y%m%d%H%M')+'&wfos='+w]);day=t.date()
   while day<=u.date()+D(days=2):
    begin_prefetch.append(API+f'nws/afos/list.json?cccc=K{w}&pil=LSR{w}&date={day}');day+=D(days=1)
 with ThreadPoolExecutor(8) as pool:list(pool.map(get,sorted(set(begin_prefetch))))
 for q in ss:
  t=parse(q['start_utc']);u=parse(q['end_utc']);sid=q['shift_id'];start,end=stamp(t),stamp(u);earliest=stamp(t-D(minutes=15));assert u-t==D(hours=6);ws=[];selected=[];lsrs=[];urls=[];lurls=[]
  for wfo in WFO():
   wurl=API+f'vtec/sbw_interval.geojson?begints={gui(t-D(days=2))}&endts={gui(u+D(days=1))}&wfo={wfo}&ph=FF&only_new=false&include_can=true';urls.append(wurl);ld=json.loads(get(wurl))['features'];
   for f in ld:
    p=f['properties'];
    if p['wfo']==wfo and p['ph_sig']=='FF.W' and earliest<p['utc_polygon_end'] and p['utc_polygon_begin']<end and p['utc_polygon_begin']<p['utc_polygon_end'] and f['geometry'] and G.Intersects(ogr.CreateGeometryFromJson(json.dumps(f['geometry']))):ws.append(f)
   lurl='https://mesonet.agron.iastate.edu/geojson/lsr.php?sts='+t.strftime('%Y%m%d%H%M')+'&ets='+u.strftime('%Y%m%d%H%M')+'&wfos='+wfo;lurls.append(lurl)
   for f in json.loads(get(lurl))['features']:
    p=f['properties'];
    if not(start<=p['valid']<end and hit(p['lon'],p['lat'])):continue
    lsrs.append(p)
    if p['typetext']=='FLASH FLOOD':selected.append((wfo,p))
    elif p['typetext'] in ('FLOOD','HEAVY RAIN','DEBRIS FLOW','LANDSLIDE'):outside.append(dict(shift_id=sid,event_type=p['typetext'],valid_utc=p['valid'],lon=p['lon'],lat=p['lat'],bulletin=API+'nwstext/'+p['product_id']))
  ids={f['properties']['product_id'] for f in ws}|{p['product_id'] for w,p in selected};day=t.date();last=u.date()+D(days=2)
  for w,p in selected:last=max(last,dt.datetime.strptime(p['product_id'][:8],'%Y%m%d').date())
  list_urls=[]
  while day<=last:
   for w in WFO():list_urls.append(API+f'nws/afos/list.json?cccc=K{w}&pil=LSR{w}&date={day}')
   day+=D(days=1)
  with ThreadPoolExecutor(8) as pool:
   for listings in pool.map(get,list_urls):ids.update(r['product_id'] for r in json.loads(listings)['data'])
  work.append((q,ws,selected,lsrs,urls,lurls,ids));print('indexed',sid,len(selected),len(ws),flush=True)
 # Freeze preliminary endpoints before the full bulletin pass; source URLs unchanged. Persistent output only after full verification.
 req=sorted(set.union(*(b[-1] for b in work)));print('checking',len(req),'original texts',flush=True)
 def readtext(k):return k,get(API+'nwstext/'+k).decode('utf-8')
 with ThreadPoolExecutor(12) as pool:tx=dict(pool.map(readtext,req))
 for q,ws,selected,lsrs,urls,lurls,ids in work:
  sid=q['shift_id'];start,end=q['start_utc'],q['end_utc'];
  for f in ws:
   p=f['properties'];k=p['product_id'];s=tx[k];issue=issued(s,k);ev=p['eventid'];w=p['wfo'];assert re.search(r'K'+w+r'\.FF\.W\.'+f'{ev:04}',s) and issue==p['utc_polygon_begin'],(k,issue,p['utc_polygon_begin']); tag=lambda name:(re.findall(r'^'+name+r'\.\.\.(.+?)\s*$',s,re.I|re.M) or [''])[0].strip().upper();warnings.append(dict(type='Feature',properties=dict(shift_id=sid,wfo=w,event=ev,action=p['status'],begin_utc=p['utc_polygon_begin'],end_utc=p['utc_polygon_end'],bulletin_issue_utc=issue,emergency=bool(re.search(r'\.\.\.FLASH FLOOD EMERGENCY',s,re.I)),damage=tag('FLASH FLOOD DAMAGE THREAT'),observed=tag('FLASH FLOOD'),product=k,bulletin=API+'nwstext/'+k),geometry=f['geometry']))
  keys={}
  for k in ids:
   if '-LSR' not in k:continue
   for valid,city,y,x in entries(tx[k]):
    if start<=valid<end and hit(x,y):keys.setdefault((valid,city,y,x),[]).append((issued(tx[k],k),k))
  assert set(keys)=={(p['valid'],norm(p['city']),p['lat'],p['lon']) for _,p in selected},(sid,set(keys),selected)
  seen={};reported=set();nr=len(reports)
  for w,p in sorted(selected,key=lambda v:(v[1]['valid'],v[1]['lat'],v[1]['lon'],v[1]['city'])):
   key=(p['valid'],norm(p['city']),p['lat'],p['lon']);first,k=min(keys[key]);assert first>=p['valid'];sig=key+(norm(p['remark']),)
   if sig in reported:continue
   reported.add(sig);xy=p['lat'],p['lon'];seen[xy]=seen.get(xy,0)+1;reports.append(dict(shift_id=sid,report_id=f'{w}-{sid}-{len(reports)-nr+1:02}',location=p['city'],lat=p['lat'],lon=p['lon'],impact_valid_utc=p['valid'],bulletin_issue_utc=first,source=p['source'],description=p['remark'],first_bulletin=API+'nwstext/'+k,archive_index_bulletin=API+'nwstext/'+p['product_id'],location_ordinal=seen[xy],later_revision=int(norm(p['remark']) not in norm(tx[k])),wfo=w))
  stats.append(dict(shift_id=sid,warning_versions=len(ws),warnings=len({(f['properties']['wfo'],f['properties']['eventid']) for f in ws}),reports=len(reports)-nr,report_locations=len(seen),other_context_bulletins=sum(p['shift_id']==sid for p in outside),n_lsr_texts_scanned=sum('-LSR' in k for k in ids),archive_lsr_query=';'.join(lurls),archive_warning_query=';'.join(urls)))
  kinds=Counter(p['typetext'] for p in lsrs);activity.append(dict(shift_id=sid,all_types_reports_in_box=len(lsrs),flash_flood_reports=kinds['FLASH FLOOD'],types=json.dumps(dict(sorted(kinds.items())))))
 csvw('reporting-activity.csv',list(activity[0]),activity);csvw('reports.csv',cols,reports);csvw('other-context.csv','shift_id event_type valid_utc lon lat bulletin'.split(),outside);csvw('shifts.csv',list(stats[0]),stats);jsonw('warnings.geojson',dict(type='FeatureCollection',features=warnings));jsonw('sources.json',dict(cohort_manifest_sha256=sha(C.read_bytes()),sources=dict(sorted(receipts.items()))));print('Results',[(r['shift_id'],r['reports'],r['warnings']) for r in stats])
if __name__=='__main__':main()
