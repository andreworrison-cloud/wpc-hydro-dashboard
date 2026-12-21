from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib,json
P=Path(__file__).resolve().parent;B=P.parent;R=P/'raw';output=B/'v11-packages';output.mkdir(exist_ok=True)
parts={f'H9_v11_raw_{i+1}_20261221.zip':list((R/k).rglob('*')) for i,k in enumerate(['ct-20240811-18','ct-20240818-18','vt-20240723-06','vt-20240730-06','phx-20250819-00','phx-20250826-00'])}
parts['H9_v11_analysis_20261221.zip']=[p for p in P.iterdir()if p.is_file()]+list((P/'out').rglob('*'))+[p for p in R.iterdir()if p.is_file()]
a=[]
for name,paths in parts.items():
 dest=output/name
 with ZipFile(dest,'w',compression=ZIP_DEFLATED,compresslevel=4)as z:
  for p in sorted(paths):
   if p.is_file():z.write(p,p.relative_to(B))
 with ZipFile(dest)as z:assert z.testzip()is None
 a.append(dict(name=name,sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),bytes=dest.stat().st_size));print(a[-1],flush=True)
for name in ['H9-MetWatch-Transfer-Desk.html','H9-Transfer-Maps.png','H9-Transfer-Errors.png']:
 p=P/'out'/name;a.append(dict(name=name,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size))
(output/'packages.json').write_text(json.dumps(a,indent=2)+'\n')
