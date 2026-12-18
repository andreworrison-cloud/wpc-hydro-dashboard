"""Cross-check and recover approved instantaneous data from USGS NWIS bulk WaterML-JSON. No OGC access. See README."""
import csv,gzip,io,json,datetime as dt,argparse,time
from pathlib import Path
from urllib import request,parse,error
from concurrent.futures import ThreadPoolExecutor
import response as g
O=g.OUT
def bulk(sh,sites,cache):
 s=g.stamp(sh['start_utc']);e=g.stamp(sh['end_utc']);a=s-24*g.H;b=e+6*g.H;sid=sh['shift_id'];u='https://nwis.waterservices.usgs.gov/nwis/iv/?'+parse.urlencode({'format':'json','sites':','.join(sorted(sites)),'startDT':(a.date()-dt.timedelta(days=1)).isoformat(),'endDT':(b.date()+dt.timedelta(days=1)).isoformat(),'parameterCd':'00060,00065','siteStatus':'all'});f=cache/(sid+'-NWIS.json.gz')
 if not f.exists():
  for retry in range(3):
   try:
    with request.urlopen(request.Request(u,headers={'User-Agent':'Hydro-research-data-retrieval','Accept-Encoding':'gzip'}),timeout=75) as r:
     d=r.read();d=gzip.decompress(d) if r.headers.get('Content-Encoding')=='gzip' else d;assert 'timeSeries' in json.loads(d)['value'];f.write_bytes(gzip.compress(d,mtime=0))
    break
   except (OSError,error.URLError):
    if retry==2:raise
    time.sleep(1+retry)
 raw=gzip.decompress(f.read_bytes());v=json.loads(raw)['value']['timeSeries'];db={};defs={}
 for ts in v:
  site=ts['sourceInfo']['siteCode'][0]['value'];par=ts['variable']['variableCode'][0]['value'];assert site in sites and par in ('00060','00065') and ts['variable']['unit']['unitCode']=={'00060':'ft3/s','00065':'ft'}[par];name=ts['name'];assert name==f'USGS:{site}:{par}:00000',(site,par,name)
  assert (site,par) not in db and len(ts['values'])==1,'ambiguous primary NWIS series';db[site,par]={};d0=ts['values'][0];defs[site,par]=dict(name=name,method=d0['method'],source=d0['source']);nodata=float(ts['variable']['noDataValue'])
  for item in d0['value']:
   t=g.stamp(item['dateTime']);value=float(item['value'])
   if not a<=t<=b or value==nodata:continue
   st=item['qualifiers'];assert ('A' in st)^('P' in st),st
   rest=[x for x in st if x not in ('A','P')];qual=';'.join('ESTIMATED' if x.lower()=='e' else x for x in rest);key=g.z(t);assert key not in db[site,par];db[site,par][key]=dict(shift_id=sid,site=site,valid_utc=key,q_cfs=value,status='Approved' if 'A' in st else 'Provisional',qualifier=qual,revised_utc='')
 return sh,db,dict(shift_id=sid,url=u,sha256=g.sha(raw),method='USGS NWIS JSON with explicit original timezone offset; no revision timestamp',series=[dict(site=k[0],parameter=k[1],**v) for k,v in defs.items()])
def main():
 p=argparse.ArgumentParser();p.add_argument('--cache',type=Path,required=True);args=p.parse_args();cache=args.cache;cache.mkdir(exist_ok=True,parents=True);sites={r['site']:r for r in g.load_csv(O.parent/'basins/stations.csv')};shifts=g.load_csv(O.parent/'cohort/shifts.csv');sp=O.parent/'cohort/shifts.csv';assert g.sha(sp.read_bytes()) in (O.parent/'cohort/freeze.json').read_text()
 obs=[];sources=[];comparison=[];stage=[];stage_ids=list(sites)[:2]
 with ThreadPoolExecutor(3) as pool:
  for sh,db,receipt in pool.map(lambda x:bulk(x,sites,cache),shifts):
   sources.append(receipt);sid=sh['shift_id']
   for site in sites:
    of=cache/(sid+'_'+site+'.json.gz');rr=db.get((site,'00060'),{});rows=list(rr.values())
    if of.exists():
     orig,src=g.fetch(sh,sites[site],cache);sources.append(src);both=set(rr)&{r['valid_utc'] for r in orig};same=0;askip=0
     for oo in orig:
      dd=rr.get(oo['valid_utc'])
      if dd and all(dd[k]==oo[k] for k in ['q_cfs','status']):same+=1
      if dd and dd['qualifier']!=oo['qualifier']:askip+=1
     comparison.append(dict(shift_id=sid,site=site,nwis_n=len(rows),ogc_n=len(orig),overlapping_timestamps=len(both),matching_value_and_approval=same,differing_qualifiers=askip));rows=orig
    obs+=rows
   for site in stage_ids:
    stage.extend(dict(shift_id=sid,site=site,valid_utc=r['valid_utc'],height_ft=r['q_cfs'],status=r['status'],qualifier=r['qualifier']) for r in db.get((site,'00065'),{}).values())
 def pack(path,rs):
  rs.sort(key=lambda r:(r['shift_id'],r['site'],r['valid_utc']));mem=io.StringIO(newline='');w=csv.DictWriter(mem,list(rs[0]));w.writeheader();w.writerows(rs);path.write_bytes(gzip.compress(mem.getvalue().encode(),mtime=0))
 pack(O/'samples.csv.gz',obs);pack(O/'stage-samples.csv.gz',stage);
 if comparison:g.csv_write(O/'source-comparison.csv',comparison)
 else:(O/'source-comparison.csv').write_text('shift_id,site,nwis_n,ogc_n,overlapping_timestamps,matching_value_and_approval,differing_qualifiers\n')
 (O/'sources.json').write_text(json.dumps(dict(shifts_sha256=g.sha(sp.read_bytes()),stations_sha256=g.sha((O.parent/'basins/stations.csv').read_bytes()),samples_sha256=g.sha((O/'samples.csv.gz').read_bytes()),stage_sha256=g.sha((O/'stage-samples.csv.gz').read_bytes()),sources=sources),indent=1)+'\n');print('Retrieved',len(obs),len(stage),'samples, compared',len(comparison),'overlaps')
if __name__=='__main__':main()
