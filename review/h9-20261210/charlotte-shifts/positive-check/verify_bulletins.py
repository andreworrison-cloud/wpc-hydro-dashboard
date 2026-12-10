"""Reuse identical three-WFO warning/report extraction on a single separate illustration without altering primary package."""
import sys,argparse
from pathlib import Path
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'impact'));import collect,inspect,json
s=inspect.getsource(collect.main);assert s.count('assert len(ss)==6')==1
s=s.replace('assert len(ss)==6','assert len(ss)==1');g=dict(collect.__dict__);g.update(P=P,C=P/'shifts.csv',WFO=collect.WFO)
import csv
# Maintain all published outputs in this directory; static offices keep their original source.
def out(n,k,rows):
 with (P/('impact-counts.csv' if n=='shifts.csv' else n)).open('w',newline='') as f:w=csv.DictWriter(f,k);w.writeheader();w.writerows(rows)
g.update(csvw=out,jsonw=lambda n,d:(P/n).write_text(json.dumps(d,indent=1)+'\n'));exec(s,g);g['main']()
