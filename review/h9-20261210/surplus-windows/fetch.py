"""Fetch only the five frozen, rainfall-ranked shifts; existing source bytes are verified."""
import json
from source import O,fetch_shift
for shift in json.loads((O/'frozen.json').read_text()):
    j=fetch_shift(O/'cache',shift)
    p=O/(shift['shift_id']+'-sources.json')
    if p.exists():
        assert json.loads(p.read_text())==json.loads(json.dumps(j))
    else:
        p.write_text(json.dumps(j,indent=2)+'\n')
