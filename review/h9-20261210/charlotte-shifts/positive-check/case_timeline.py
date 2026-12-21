"""What did each warning/report state, and when? Extract only necessary factual metadata."""
import csv,json,sys
from pathlib import Path
from osgeo import ogr
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'impact'));from collect import parse
ws=json.loads((P/'warnings.geojson').read_text())['features'];rows=[];sh=list(csv.DictReader((P/'shifts.csv').open()))[0];
for r in csv.DictReader((P/'reports.csv').open()):
 added=dict(report_id=r['report_id'],occurrence=r['impact_valid_utc'],issued=r['bulletin_issue_utc'],published_during_shift=int(sh['start_utc']<=r['bulletin_issue_utc']<sh['end_utc']),publication_lag_minutes=(parse(r['bulletin_issue_utc'])-parse(r['impact_valid_utc'])).total_seconds()/60,evidence_type='gauge exceedance' if 'gauge' in r['description'].casefold() else 'reported infrastructure impact');point=ogr.Geometry(ogr.wkbPoint);point.AddPoint_2D(float(r['lon']),float(r['lat']));
 for lag in (0,15):
  t=parse(r['impact_valid_utc']).timestamp()-60*lag;inside=[f['properties']['wfo']+'-'+str(f['properties']['event']) for f in ws if parse(f['properties']['begin_utc']).timestamp()<=t<parse(f['properties']['end_utc']).timestamp() and ogr.CreateGeometryFromJson(json.dumps(f['geometry'])).Intersects(point)];added[f'active_warning_{lag}min_before']=';'.join(inside)
 rows.append(added)
with (P/'report-timeline.csv').open('w',newline='') as f:w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
print(rows)
