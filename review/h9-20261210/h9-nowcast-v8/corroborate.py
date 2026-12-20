"""Supplementary evidence after primary replay, never change the fixed test sample."""
from pathlib import Path
import json,sys,concurrent.futures,datetime
from urllib.parse import urlencode
P=Path(__file__).resolve().parent;B=P.parent;R=P/'raw'
sys.path.insert(0,str(B/'inputs/v5/phase4'));import acquire as a
a.R=R
F=json.load(open(P/'frozen.json'));jobs=[]
for c in F['targeted']:
 if c['id'] not in ['bal-071418','stl-20240716','stl-20240709']:continue
 d=a.utc(c['decision']);q=dict(f='json',bbox=','.join(map(str,c['box'])),limit=10000,parameter_code='00045',datetime=a.iso(d-a.H)+'/'+a.iso(d+3*a.H))
 jobs.append((c['id'],'precip',a.whole,(R/c['id']/'precip.json','https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/items?'+urlencode(q))))
 if c['id']=='bal-071418':jobs.append((c['id'],'reports',a.lsr,(dict(c,wfo='LWX'),)))
def one(x):
 k,n,fn,args=x
 try:fn(*args);return dict(case=k,field=n,status='complete')
 except Exception as e:return dict(case=k,field=n,status='gap',error=repr(e))
with concurrent.futures.ThreadPoolExecutor(4)as e:r=list(e.map(one,jobs))
(P/'corroboration-acquisition.json').write_text(json.dumps(r,indent=2)+'\n');print(r)
