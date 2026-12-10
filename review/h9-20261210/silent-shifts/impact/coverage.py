"""Census of all event types in the same LSX archive queries; not a reporting-completeness score."""
from collect import *
from collections import Counter
p=argparse.ArgumentParser();p.add_argument('--cache',type=Path,required=True);a=p.parse_args();rows=[]
for s in csv.DictReader(C.open()):
 t=parse(s['start_utc']);u=parse(s['end_utc']);url='https://mesonet.agron.iastate.edu/geojson/lsr.php?sts='+t.strftime('%Y%m%d%H%M')+'&ets='+u.strftime('%Y%m%d%H%M')+'&wfos=LSX';p=a.cache/(sha(url.encode())[:24]+'.bin');d=json.loads(p.read_bytes());rec=[f['properties'] for f in d['features']];cats=Counter(r['typetext'] for r in rec if s['start_utc']<=r['valid']<s['end_utc'] and B[0]<=r['lon']<B[2] and B[1]<=r['lat']<B[3]);rows.append(dict(shift_id=s['shift_id'],all_types_reports_in_box=sum(cats.values()),flash_flood_reports=cats['FLASH FLOOD'],types=json.dumps(dict(sorted(cats.items())))))
csvw('reporting-activity.csv',list(rows[0]),rows)
