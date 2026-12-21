"""Deterministic self-contained HTML; no external scripts, services or requests."""
import gzip,base64
from pathlib import Path
P=Path(__file__).resolve().parent
template=(P/'template.html').read_text()
assert template.count('__PAYLOAD__')==1
encoded=base64.b64encode(gzip.compress((P/'data.json').read_bytes(),mtime=0,compresslevel=9)).decode()
(P/'H9-Watershed-Explorer.html').write_text(template.replace('__PAYLOAD__',encoded))
