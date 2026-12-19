"""Extract measured outcomes; deliberately no unverified drainage-ID crosswalk."""
import zipfile,io,xml.etree.ElementTree as E,csv,hashlib,json
from pathlib import Path
P=Path(__file__).resolve().parent;R=P/'raw';p=R/'zen-1_Catchment_statistics.zip';assert hashlib.sha256(p.read_bytes()).hexdigest()==json.loads((R/(p.name+'.json')).read_text())['sha256']
with zipfile.ZipFile(p) as z:
 with zipfile.ZipFile(io.BytesIO(z.read('1_Catchment_statistics/Geyman_et_al_basin_data.xlsx'))) as x:
  n={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
  ss=[''.join(t.text or '' for t in v.findall('.//x:t',n))for v in E.fromstring(x.read('xl/sharedStrings.xml')).findall('x:si',n)]
  rows=[]
  for r in E.fromstring(x.read('xl/worksheets/sheet1.xml')).findall('.//x:row',n)[2:]:
   d={}
   for c in r.findall('x:c',n):
    v=c.find('x:v',n)
    if v is not None:d[''.join(ch for ch in c.attrib['r'] if ch.isalpha())]=ss[int(v.text)]if c.attrib.get('t')=='s'else float(v.text)
   if 'A'in d and isinstance(d['A'],float) and 'K'in d:
    row=dict(number=int(d['A']),study_drainage_id=int(d['B']),name=d['C'],latitude=d['D'],longitude=d['E'],area_km2=d['F'],lidar_change_m3=d['J'],removed_m3=d['I'],storm_deposited_m3=d['K'],volume_uncertainty_m3=d['AH'],observed_dry_loading_m3=d['Y'],source_basin_join='not established; study geometries modified')
    row['reported_minus_component_sum_m3']=round(row['storm_deposited_m3']-row['lidar_change_m3']-row['removed_m3'],5)
    rows.append(row)
assert len(rows)==25
with (P/'publish/eaton-20250213-lidar.csv').open('w')as f:
 w=csv.DictWriter(f,rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
print(len(rows),'positive',sum(r['storm_deposited_m3']>0 for r in rows),'range',min(r['storm_deposited_m3']for r in rows),max(r['storm_deposited_m3']for r in rows),'sum',sum(r['storm_deposited_m3']for r in rows))
