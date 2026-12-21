"""Aggregate cell-weighted descriptors, never pool cells as independent events."""
from pathlib import Path
from collections import defaultdict
import csv,json,hashlib
P=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
rows=list(csv.DictReader((P/'window-comparison.csv').open()))
groups=defaultdict(list)
for r in rows:groups[(r['shift'],r['duration'],r['reference'])].append(r)
out=[]
for key,rr in sorted(groups.items()):
 def total(c):return sum(int(r[c])for r in rr)
 n=total('cells');m=dict(zip(['shift','duration','reference'],key));m.update(windows=len(rr))
 for c in ['cells','hrrr_positive','rrfs_positive','either_positive','both_positive','obs_positive','hrrr_hits','rrfs_hits','either_hits','both_hits']:m[c]=total(c)
 for c in ('hrrr_mean','rrfs_mean','obs_mean','hrrr_mae','rrfs_mae','hrrr_bias','rrfs_bias'):m[c]=round(sum(float(r[c])*int(r['cells']) for r in rr)/n,5)
 assert m['either_positive']<=n and m['both_positive']<=min(m['hrrr_positive'],m['rrfs_positive'])
 for model in ['hrrr','rrfs','either','both']:assert m[model+'_hits']<=min(m[model+'_positive'],m['obs_positive'])
 out.append(m)
with (P/'summary.csv').open('w')as f:
 w=csv.DictWriter(f,list(out[0]),lineterminator='\n');w.writeheader();w.writerows(out)
sources={str(p.relative_to(P)):json.loads(p.read_text()) for p in sorted((P/'rrfs').rglob('*.json'))}
(P/'rrfs-source-metadata.json').write_text(json.dumps(sources,indent=2)+'\n')
for p,j in sources.items():
 if j.get('sha256'):assert sha(P/p[:-5])==j['sha256']
print(len(sources),'source records')
