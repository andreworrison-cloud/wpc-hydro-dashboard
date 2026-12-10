"""Export a transportable local receipt audit (not a copy of the national GRIB)."""
import argparse,csv,gzip,hashlib,json,shutil,sqlite3
from datetime import datetime
from pathlib import Path
from statistics import median
def parse(t):return datetime.fromisoformat(t.replace('Z','+00:00'))
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--state',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);c=ap.parse_args();c.out.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(f'file:{(c.state/"ledger.sqlite3").resolve()}?mode=ro',uri=True)
    with db:
        polls=[dict(began_utc=t,stream=s,**json.loads(p)) for t,s,p in db.execute('SELECT * FROM polls ORDER BY began_utc,source')]
        vers=[dict(source=s,logical_key=k,version_hash=v,first_seen_by_sampler=t,payload=json.loads(p)) for s,k,v,t,p in db.execute('SELECT * FROM versions ORDER BY source,logical_key,first_utc')]
    crops=0
    for v in vers:
        if v['source']=='FFG':
            p=v['payload'];cid=p['crop_sha256'];f=c.state/'crops'/(cid+'.npz');assert hashlib.sha256(f.read_bytes()).hexdigest()==cid
            dst=c.out/'crops'/f.name;dst.parent.mkdir(exist_ok=True);shutil.copyfile(f,dst);crops+=1
    (c.out/'polls.json').write_text(json.dumps(polls,indent=2)+'\n')
    s=''.join(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n' for v in vers).encode();(c.out/'versions.ndjson.gz').write_bytes(gzip.compress(s,mtime=0))
    rows=[]
    for pp in polls:
        if pp['stream']!='usgs' or pp['status'] not in ('ok','partial'):continue
        at=pp['source_query_timestamp'] if pp['source_query_timestamp'] else pp['source']['received_utc']; seen=pp['source']['received_utc'];samples=[v for v in vers if v['source']=='USGS' and v['first_seen_by_sampler']<=seen]
        for site in pp['stations_with_samples']:
            v=max((v for v in samples if v['payload']['site']==site),key=lambda v:(v['payload']['valid_utc'],v['first_seen_by_sampler']));p=v['payload']
            rows.append(dict(poll=pp['began_utc'],api_timestamp=at,collector_received=seen,site=site,latest_known_valid=p['valid_utc'],value_cfs=p['value'],status=p['approval_status'],qualifier=p['qualifier'],source_last_modified=p['last_modified'],first_seen_by_sampler=v['first_seen_by_sampler'],age_minutes=round((parse(seen)-parse(p['valid_utc'])).total_seconds()/60,2)))
    if rows:
        with (c.out/'latest.csv').open('w',newline='') as f:
            wr=csv.DictWriter(f,list(rows[0]));wr.writeheader();wr.writerows(rows)
    latest_poll=max((r['poll'] for r in rows),default=None);ages=[r['age_minutes'] for r in rows if r['poll']==latest_poll]
    largest_source=max((p['source']['bytes'] for p in polls if isinstance(p.get('source'),dict)),default=0)
    print({'polls':len(polls),'versions':len(vers),'collected_source_max_bytes':largest_source,'latest_poll_age_min_med_max':[min(ages),median(ages),max(ages)] if ages else [],'distinct_FFG_versions':crops})
if __name__=='__main__':main()
