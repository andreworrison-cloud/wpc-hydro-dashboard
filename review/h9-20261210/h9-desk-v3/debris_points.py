from acquire import *
import csv
c=cases[0];home=R/c['id'];start=utc(c['start']);q=[];meta=[]
for i in range(1,25):
 with np.load(home/f'q{i:02}.npz') as z:q.append(z['mm']/25.4);meta.append(json.loads(z['meta'].item()));gt=z['transform']
q=np.stack(q);x,dx,_,y,_,dy=gt;rows=[]
for f in json.loads((home/'reports.json').read_text())['features']:
 p=f['properties'];t=utc(p['valid']);lon,lat=p['lon'],p['lat'];ix=int(np.floor((lon-x)/dx));iy=int(np.floor((lat-y)/dy));j=int((t-start)/(H/4))
 if p['typetext']!='DEBRIS FLOW' or not (0<j<=24 and 0<=ix<q.shape[2] and 0<=iy<q.shape[1]):continue
 row=dict(report_utc=iso(t),report_product=p['product_id'],city=p['city'],lon=lon,lat=lat,source=p['source'],remark=p['remark'],quarter_end=meta[j-1]['valid'])
 for n in [1,2,4,12]:
  a=q[j-n:j,iy,ix] if j>=n else np.array([np.nan]);ok=np.isfinite(a).all();row[f'last_complete_{n*15}m_in']=round(float(a.sum()),4) if ok else None;row[f'archive_by_report_{n*15}m']=int(ok and all(utc(__import__('email.utils',fromlist=['parsedate_to_datetime']).parsedate_to_datetime(m['modified']).isoformat())<=t for m in meta[j-n:j]))
 rows.append(row)
with (P/'publish/debris-report-radar.csv').open('w') as f:
 w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
print('debris report entries',len(rows))
