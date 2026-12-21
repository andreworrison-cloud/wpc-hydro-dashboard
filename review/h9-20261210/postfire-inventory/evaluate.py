"""Evaluate frozen historical M1 I15 references on a new external fire.
Deduplicate by fire/basin/day; ambiguous repeated storms are withheld.
Original Staley 2016 I30/I60 comparator is calibration-era, not a new independent validation.
"""
import csv, datetime as dt, hashlib, json, math, zipfile
from pathlib import Path
from collections import defaultdict
import xml.etree.ElementTree as ET
P=Path(__file__).resolve().parent
NS={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
def sheet(path, num):
 with zipfile.ZipFile(path) as z:
  shared=[''.join(x.itertext()) for x in ET.fromstring(z.read('xl/sharedStrings.xml'))]
  rows=[]
  for row in ET.fromstring(z.read(f'xl/worksheets/sheet{num}.xml')).findall('x:sheetData/x:row',NS):
   d={}
   for c in row:
    v=c.findtext('x:v',None,NS);k=''.join(ch for ch in c.get('r') if ch.isalpha())
    d[k]=shared[int(v)] if c.get('t')=='s' else v
   rows.append(d)
 return rows
def date(x):return (dt.datetime(1899,12,30)+dt.timedelta(days=float(x))).date().isoformat()
def table(name,rows):
 with (P/name).open('w') as f:
  w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def main():
 a=sheet(P/'testing.xlsx',1)
 assert len(a)==97 and a[0]['A']=='Fire' and a[0]['E']=='Observed peak I15 [mm/hr]'
 groups=defaultdict(list)
 for i,r in enumerate(a[1:],2):
  t,f,s=map(float,(r['G'],r['H'],r['I']))
  y=int(r['F']);peak=float(r['E']);d=.41*t+.67*f+.70*s
  assert 0<=t<=1 and -2<=f<=2 and 0<=s<=1 and d>0 and math.isfinite(peak) and peak>=0 and y in (0,1)
  key=(r['A'],r['C'],date(r['D']))
  groups[key].append(dict(row=i,fire=r['A'],basin=r['C'],fire_start=date(r['B']),day=date(r['D']),observed=y,i15=peak,T=t,F=f,S=s,ref15=14.52/d))
 out=[];excluded=[]
 for key,g in sorted(groups.items()):
  conflict=len({(r['observed'],r['i15'],r['T'],r['F'],r['S'])for r in g})!=1
  for j,r in enumerate(g):
   reason='ambiguous basin/day' if conflict else 'repeat' if j else 'prior H9 fire' if r['fire']!='Bond' else 'new fire'
   row=dict(**r,reason=reason,crossed=int(r['i15']>=r['ref15']))
   excluded.append(row)
   if reason=='new fire':out.append(row)
 table('external-ledger.csv',excluded)
 flags=[(r['observed'],r['crossed'])for r in out]
 print('Bond',len(out),'storms',len({r['day']for r in out}),'basins',len({r['basin']for r in out}),'hit',flags.count((1,1)),'miss',flags.count((1,0)),'cross without debris flow',flags.count((0,1)),'below without debris flow',flags.count((0,0)))
 # The old M1 test database is explicitly separate and only examines duration trade-offs.
 rows=sheet(P/'staley.xlsx',2)
 assert rows[0]['R']=='Peak_I15_mm/h' and rows[0]['S']=='Peak_I30_mm/h'
 held=[]
 for r in rows[1:]:
  if r['E']=='Training':continue
  try:
   y=int(r['J']);t,f,s=map(float,(r['V'],r['W'],r['X']));a,b=map(float,(r['R'],r['S']))
   if not (0<=t<=1 and -2<=f<=2 and 0<=s<=1 and min(a,b)>=0 and y in (0,1) and all(map(math.isfinite,(t,f,s,a,b)))):continue
   p,q=14.52/(.41*t+.67*f+.70*s),7.22/(.26*t+.39*f+.50*s)
  except (ValueError,TypeError,ZeroDivisionError):continue
  held.append(dict(fire=r['A'],year=r['B'],state=r['F'],part=r['E'],basin=r['D'],day=str(r['K']),observed=y,i15=a,i30=b,ref15=p,ref30=q,cross15=int(a>=p),cross30=int(b>=q)))
 groups=defaultdict(list)
 for r in held:
  groups[(r['fire'],r['year'],r['state'],r['basin'],r['day'])].append(r)
 keep=[]
 for k,g in groups.items():
  if len({(r['observed'],r['i15'],r['i30'],r['ref15'],r['ref30'])for r in g})==1:keep.append(g[0])
 table('historical-duration.csv',keep)
 for k in ('cross15','cross30','either','both'):
  flags=[]
  for r in keep:
   x,y=r['cross15'],r['cross30'];v=x|y if k=='either'else x&y if k=='both'else r[k];flags.append((r['observed'],v))
  print(k,len(flags),len(set((r['fire'],r['year'],r['state'])for r in keep)),[flags.count(i)for i in [(1,1),(1,0),(0,1),(0,0)]])
if __name__=='__main__':main()
