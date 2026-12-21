from pathlib import Path
import hashlib,json,zipfile
P=Path(__file__).resolve().parent;root=P.parent;O=P/'publish'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def files(*paths):
 for p in paths:
  p=root/p
  if p.is_dir():
   yield from (q for q in sorted(p.rglob('*')) if q.is_file() and '__pycache__' not in q.parts)
  elif p.is_file():yield p
  else:raise FileNotFoundError(p)
raw=[p for p in files('phase5/raw') if p.name not in ['chen-paper','chen-paper.txt','git-tree','webmap']]
(O/'raw.sha256').write_text(''.join(f'{sha(p)}  {p.relative_to(root)}\n' for p in raw))
# Prior full source parents for numerical reproduction (with archived hashes); avoid unused published assets.
inputs=list(files('phase4/raw','phase4/acquire.py','phase4/publish','next/raw/la-20261201','next/data.json','next/build.py','next/acquire.py','next/publish/template.html','next/publish/frozen.json','desk/data.json','pair/compare.py','pair/fetch_rrfs.py','pair/helpers/atlas','pair/frozen.json'))
new=[p for p in sorted(P.iterdir()) if p.is_file() and p.suffix in ('.py','.mjs','.json','.log')]
pub=[p for p in sorted(O.iterdir()) if p.is_file() and p.name not in ('README.md','delivery.json','assets.sha256')]
paths=list(dict.fromkeys(raw+inputs+new+pub))
arc=P/'H9-Unified-Evidence-v4.zip'
with zipfile.ZipFile(arc,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5)as z:
 for p in paths:z.write(p,p.relative_to(root))
 z.writestr('archive.sha256',''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in paths))
with zipfile.ZipFile(arc) as z:assert z.testzip() is None
print(len(paths),'files',arc.stat().st_size,sha(arc))
