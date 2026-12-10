"""Compute the two new area-time duration indicators on all six original St Louis replay shifts; re-use old native crops + seven earlier quarters per shift. Python NumPy/GDAL."""
import argparse,sys,csv,datetime as dt,hashlib,json,io,gzip
from urllib.request import urlopen,Request
from email.utils import parsedate_to_datetime
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from osgeo import gdal
P=Path(__file__).resolve().parent;gdal.UseExceptions();root='https://noaa-mrms-pds.s3.amazonaws.com/CONUS/RadarOnly_QPE_15M_00.00/'
def sha(b):return hashlib.sha256(b).hexdigest()
def iso(t):return t.isoformat(timespec='seconds').replace('+00:00','Z')
def fetch(t):
 import time
 url=root+t.strftime('%Y%m%d/MRMS_RadarOnly_QPE_15M_00.00_%Y%m%d-%H%M%S.grib2.gz')
 for k in range(4):
  try:
   with urlopen(Request(url,headers={'User-Agent':'WPC-H9-research'}),timeout=40) as f:raw=f.read();timepub=iso(parsedate_to_datetime(f.headers['last-modified']));assert int(f.headers['Content-Length'])==len(raw)
   break
  except Exception:
   if k==3:raise
   time.sleep(k+1)
 v='/vsimem/pre-'+t.strftime('%Y%m%d%H%M');gdal.FileFromMemBuffer(v,gzip.decompress(raw));ds=gdal.Open(v);b=ds.GetRasterBand(1);md=b.GetMetadata();assert md['GRIB_UNIT']=='[mm]' and md['GRIB_ELEMENT']=='RadarOnly_QPE_15M' and int(md['GRIB_VALID_TIME'])==t.timestamp() and np.allclose(ds.GetGeoTransform(),[-130,.01,0,55,0,-.01],rtol=0,atol=1e-6);a=b.ReadAsArray(3941,1610,52,50).astype('f4');a[a<0]=np.nan;ds=b=None;gdal.Unlink(v);return a,dict(url=url,valid=iso(t),archive=timepub,sha256=sha(raw))
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--stl',type=Path,default=P.parents[1]/'silent-shifts');ap.add_argument('--fetch',action='store_true');arg=ap.parse_args();sh=list(csv.DictReader((arg.stl/'cohort/shifts.csv').open()));sources={};out=[];chk={};ptout=[];reports=list(csv.DictReader((arg.stl/'evaluation/report-checks.csv').open()));locs={(r['shift_id'],r['report_id']):r for r in csv.DictReader((arg.stl/'impact/reports.csv').open())};rec=[]
 if arg.fetch:
  a0={};tasks=[(s['shift_id'],dt.datetime.fromisoformat(s['start_utc'].replace('Z','+00:00'))+dt.timedelta(minutes=m)) for s in sh for m in range(-195,-90,15)]
  with ThreadPoolExecutor(4) as exe:items=list(exe.map(fetch,[t for sid,t in tasks]))
  for s in sh:
   sid=s['shift_id'];f=[v for (u,t),v in zip(tasks,items) if u==sid];a0[sid]=np.stack([a for a,b in f]);sources[sid]=[b for a,b in f]
  np.savez_compressed(P/'stl-prehistory.npz',**a0);(P/'stl-source-receipts.json').write_text(json.dumps(sources,indent=1)+'\n')
 sources=json.loads((P/'stl-source-receipts.json').read_text());ex=np.load(P/'stl-prehistory.npz');counts0=list(csv.DictReader((arg.stl/'rain/workload.csv').open()));sys.path.insert(0,str(P.parent/'rain'));from replay import sec
 for s,old in zip(sh,counts0):
  sid=s['shift_id'];f=arg.stl/'rain/fields'/f'{sid}.npz';inp=np.load(f);assert inp['lon'].size==52 and inp['lat'].size==50 and abs(inp['lat'][0]-38.895)<1e-6 and abs(inp['lon'][0]+90.585)<1e-6;mm=np.concatenate([ex[sid],inp['mm']]).astype('f8');src=sources[sid];vt=np.array([sec(x['valid']) for x in src]+[sec(x) for x in inp['valid_utc']]);pub=np.array([sec(x['archive']) for x in src]+[sec(x) for x in inp['archive_utc']]);assert np.all(np.diff(vt)==900) and (pub>=vt).all();start=sec(s['start_utc']);looks={}
  for r in reports:
   if r['shift_id']!=sid or r['within_shift']!='1':continue
   t=sec(r['impact_valid_utc'])-60*int(r['lag_min']);p=locs[sid,r['report_id']];iy=int(np.floor(round((38.90-float(p['lat']))*100,7)));ix=int(np.floor(round((float(p['lon'])+90.59)*100,7)));looks.setdefault(t,[]).append((r,iy,ix))
  totals=dict(latest=0,age30=0,age60=0,h1=0,h3=0,duration_outside_age60=0);den=0
  for i in range(360):
   t=start+60*i;ix=np.where((vt<=t)&(pub<=t))[0][-1];assert t-vt[ix]<=22*60;one=mm[ix-3:ix+1].sum(0)/25.4;three=mm[ix-11:ix+1].sum(0)/25.4;assert max(pub[ix-11:ix+1])<=t;data={'latest':mm[ix]>=6.35,'h1':one>=.5,'h3':three>=1.0};ok=np.isfinite(three)
   for k,d in [('age30',30),('age60',60)]:
    u=np.where((vt>=t-d*60)&(vt<=vt[ix]))[0];assert max(pub[u])<=t;data[k]=(mm[u]>=6.35).any(0)
   data['duration_outside_age60']=(data['h1']|data['h3'])&~data['age60'];den+=ok.sum();
   for k,v in data.items():totals[k]+=int((ok&v).sum())
   for r,y,x in looks.get(t,[]):
    assert all(data[k][y,x]==bool(int(r[k])) for k in ('latest','age30','age60'));ptout.append(dict(shift_id=sid,report_id=r['report_id'],lag_min=r['lag_min'],h1_in=round(one[y,x],4),h3_in=round(three[y,x],4),h1=int(data['h1'][y,x]),h3=int(data['h3'][y,x]),age60=r['age60'],warning=r['warning']))
  assert den==int(old['available_cell_minutes']) and all(totals[k]==int(old[k+'_cell_minutes']) for k in ('latest','age30','age60'));out.append(dict(shift_id=sid,usable_cell_minutes=int(den),**totals));chk[sid]=sha(f.read_bytes())
 for name,rows in [('stl-workload.csv',out),('stl-points.csv',ptout)]:
  with (P/name).open('w',newline='') as o:w=csv.DictWriter(o,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 (P/'stl-input-shas.json').write_text(json.dumps(chk,indent=1)+'\n');print(out)
if __name__=='__main__':main()
