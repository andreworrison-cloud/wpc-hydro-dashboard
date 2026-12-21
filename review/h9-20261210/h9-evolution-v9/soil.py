from pathlib import Path
import json
P=Path(__file__).resolve().parent;B=P.parent
ns={'__file__':str(B/'nowcast/soil_fetch.py')}
s=(B/'nowcast/soil_fetch.py').read_text()
exec(s[:s.index('for c in json.loads')],ns)
ns['R']=P/'raw';ns['a'].R=ns['R']
exec(s[s.index('def one('):s.index('with ThreadPoolExecutor(2)')],ns)
cases=json.load(open(P/'frozen.json'))['new_events']+json.load(open(P/'controls.json'))['cases']
with ns['ThreadPoolExecutor'](2) as p:list(p.map(ns['one'],[(c['id'],(c['start'],c['box']))for c in cases]))
