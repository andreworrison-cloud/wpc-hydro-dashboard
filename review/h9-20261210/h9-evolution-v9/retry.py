from pathlib import Path
import json,sys
P=Path(__file__).resolve().parent
ns={'__file__':str(P/'acquire.py')}
sys.argv=['acquire.py','events']
exec((P/'acquire.py').read_text().split('out=[]\nwith concurrent')[0],ns)
initial=json.load(open(P/'events-acquisition.json'));bad={(r['case'],r['field'])for r in initial if r['status']!='complete'}
out=[]
for j in ns['jobs']:
 if j[:2] in bad:
  r=ns['run'](j);out.append(r);print(r,flush=True)
(P/'retry.json').write_text(json.dumps(out,indent=2)+'\n')
