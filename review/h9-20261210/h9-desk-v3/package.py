from pathlib import Path
import gzip,base64
P=Path(__file__).parent
a=(P/'publish/template.html').read_text();assert a.count('__PAYLOAD__')==1
(P/'H9-Paired-Model-Desk.html').write_text(a.replace('__PAYLOAD__',base64.b64encode(gzip.compress((P/'data.json').read_bytes(),mtime=0,compresslevel=9)).decode()))
