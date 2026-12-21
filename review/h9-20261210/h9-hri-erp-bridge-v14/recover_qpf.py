#!/usr/bin/env python3
"""Recover only the original 1h APCP GRIB messages; refuse changed or late source objects."""
import sys,requests,json,hashlib,re,concurrent.futures,time
from pathlib import Path
from datetime import datetime
P=Path(sys.argv[1]); out=P/'qpf';out.mkdir(exist_ok=True)
jobs=[]
for m,fn in [('hrrr','HRRR_12Z_primary'),('rrfs','RRFS_12Z')]:
 d=json.loads((P/'prospective/evidence'/f'{fn}_receipt.json').read_text())
 for lead in range(25,49):
  r=next(x for x in d['native_sources'] if x['lead_hour']==lead)
  if m=='hrrr': b=r; url=r['source']
  else: b=r['products']['2dfld'];url=b['endpoint']+'/'+b['grib']['key']
  jobs.append((m,lead,b,url,d['cutoff_utc']))
def pull(job):
 m,lead,b,url,cut=job
 rec={'model':m,'lead':lead,'url':url,'cutoff_utc':cut,'original_index_sha256':b['index_sha256'],'original_object_etag':b['grib']['etag'],'original_object_posted':b['grib']['posted_utc']}
 try:
  assert datetime.fromisoformat(b['grib']['posted_utc'])<=datetime.fromisoformat(cut) and datetime.fromisoformat(b['index']['posted_utc'])<=datetime.fromisoformat(cut),'late original source'
  ri=requests.get(url+'.idx',timeout=25);ri.raise_for_status()
  assert hashlib.sha256(ri.content).hexdigest()==b['index_sha256'],'index SHA changed'
  lines=ri.text.splitlines()
  matches=[i for i,line in enumerate(lines) if f':APCP:surface:{lead-1}-{lead} hour acc fcst:' in line]
  assert len(matches)==1, f'APCP hour mismatch {len(matches)}'
  i=matches[0]; start=int(lines[i].split(':')[1]);end=(int(lines[i+1].split(':')[1])-1 if i+1<len(lines) else b['grib']['size_bytes']-1)
  res=requests.get(url,headers={'Range':f'bytes={start}-{end}','If-Match':b['grib']['etag']},timeout=30,stream=True)
  with res:
   assert res.status_code==206, f'range status {res.status_code}'
   assert res.headers.get('Content-Range')==f'bytes {start}-{end}/{b["grib"]["size_bytes"]}',res.headers.get('Content-Range')
   assert res.headers.get('ETag')==b['grib']['etag'],'ETag changed'
   raw=res.content
  assert len(raw)==end-start+1 and raw[:4]==b'GRIB' and raw[-4:]==b'7777','invalid GRIB range'
  file=out/f'{m}_f{lead:02d}.grib2';file.write_bytes(raw)
  rec.update(status='verified original indexed range',index_entry=lines[i],byte_range=[start,end],sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),file=file.name)
 except Exception as e: rec.update(status='failed',error=str(e))
 return rec
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
 results=[]
 for r in pool.map(pull,jobs):
  results.append(r);print(r['model'],r['lead'],r['status'],r.get('error',''),flush=True)
  (out/'receipts.json').write_text(json.dumps(results,indent=2)+'\n')
