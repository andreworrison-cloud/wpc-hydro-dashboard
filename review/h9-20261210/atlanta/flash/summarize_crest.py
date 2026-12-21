import csv,json,datetime as dt
from pathlib import Path
p=Path(__file__).resolve().parent
x=list(csv.DictReader(open(p/'crest_points.csv')))
rows=[]
for site in dict.fromkeys(a['site'] for a in x):
 pts=[a for a in x if a['site']==site]
 o=pts[0]['report_occurrence_utc']
 if o: ref=dt.datetime.strptime(o,'%Y/%m/%d %H:%M').replace(tzinfo=dt.timezone.utc)
 else:ref=dt.datetime(2026,12,4,18,25,tzinfo=dt.timezone.utc)
 parse=lambda a:dt.datetime.fromisoformat(a['s3_available_utc'].replace('Z','+00:00'))
 pre=[a for a in pts if parse(a)<ref]
 point=pre[-1]
 at=[a for a in pts if parse(a)<dt.datetime(2026,12,4,18,25,tzinfo=dt.timezone.utc)][-1]
 early=pts[0]
 rows.append([site,o,early['unit_flow_m3_s_km2'],at['unit_flow_m3_s_km2'],at['radius_2km_max_m3_s_km2'],point['runtime_utc'],point['s3_available_utc'],point['unit_flow_m3_s_km2'],point['radius_2km_max_m3_s_km2'],round((ref-parse(point)).total_seconds()/60,1)])
with open(p/'crest_at_impacts.csv','w') as f:
 w=csv.writer(f);w.writerow(['site','report_time_utc_or_blank_for_gauge','at16z','last_before_first_report','r2km_max_before_first_report','last_runtime_before_site_occurrence_or_1825Z','s3_available_utc','unitflow_at_last_before','r2km_max_last_before','minutes_from_product_posting_to_occurrence_or_1825Z']);w.writerows(rows)
for a in rows: print(a)
print('Bolton timeline')
for a in x:
 if a['site']=='2 NE Bolton' and a['runtime_utc'][11:13] in ['16','17','18']:print(a['runtime_utc'][11:16],a['unit_flow_m3_s_km2'],a['radius_2km_max_m3_s_km2'])
