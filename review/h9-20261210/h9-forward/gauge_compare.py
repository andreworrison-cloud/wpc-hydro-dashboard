"""Point-to-native-pixel rainfall comparison: interval ending near observation, no basin equivalence."""
from forward_eval import *
from datetime import timezone
def point(a,gt,lon,lat):
 i=int(math.floor((lon-gt[0])/gt[1]));j=int(math.floor((lat-gt[3])/gt[5]))
 if not 0<=j<a.shape[0] or not 0<=i<a.shape[1] or not np.isfinite(a[j,i]):return None
 return round(float(a[j,i])/25.4,4)
def main():
 out=[];ledger=[]
 for c in C:
  t=utc(c['start']);a,clock,gt,shape=radar(c)
  p=R/(c['id']+'-asos.csv')
  if p.exists():
   for r in rows(p):
    z=datetime.strptime(r['valid'],'%Y-%m-%d %H:%M').replace(tzinfo=timezone.utc)
    if not t<z<=t+6*H:continue
    minutes=(z-t).total_seconds()/60;j=round(minutes/15)
    if abs(minutes-j*15)>10 or not all(k in a for k in range(j-3,j+1))or r['p01i'] in ('M','T',''):continue
    out.append(dict(shift=c['id'],station=r['station'],network='ASOS',approval='reported hourly',end=iso(z),radar_end=iso(t+j*Q),offset_min=minutes-j*15,interval_min=60,lat=r['lat'],lon=r['lon'],gauge_in=float(r['p01i']),radar_in=point(np.sum([a[k]for k in range(j-3,j+1)],axis=0),gt,float(r['lon']),float(r['lat']))))
  else:ledger.append(dict(shift=c['id'],kind='ASOS',status='retrieval unavailable'))
  p=R/(c['id']+'-precip.json')
  if not p.exists():continue
  meta={x['properties']['id']:x['properties'] for x in read(R/(c['city']+'-time-series-metadataprecip.json'))['features']}
  fs=defaultdict(list)
  for f in read(p)['features']:
   x=f['properties'];m=meta.get(x['time_series_id'],{})
   if m.get('computation_identifier')!='Decumulated' or x['unit_of_measure']!='in':continue
   fs[x['time_series_id']].append(f)
  if not fs:ledger.append(dict(shift=c['id'],kind='USGS',status='no interval precipitation rows'))
  for key,ff in fs.items():
   ff.sort(key=lambda f:utc(f['properties']['time']));times={utc(f['properties']['time']):f for f in ff};steps=Counter((b-a).total_seconds()/60 for a,b in zip(sorted(times),sorted(times)[1:]));step=steps.most_common(1)[0][0] if steps else 0
   if step not in (5,15):ledger.append(dict(shift=c['id'],kind='USGS',status='unmatched cadence '+str(step)));continue
   for j in range(1,25):
    end=t+j*Q;z=[times.get(end-timedelta(minutes=k))for k in range(0,15,int(step))]
    if j not in a or any(x is None for x in z):continue
    props=[x['properties']for x in z]
    if any(x['value'] is None or float(x['value'])<0 or set(x['qualifier']or [])-{'REVISED'} for x in props):continue
    if len({x['approval_status']for x in props})!=1:continue
    lon,lat=z[0]['geometry']['coordinates'][:2]
    out.append(dict(shift=c['id'],station=props[0]['monitoring_location_id'],network='USGS decumulated',approval=props[0]['approval_status'],end=iso(end),radar_end=iso(end),offset_min=0,interval_min=15,lat=lat,lon=lon,gauge_in=round(sum(float(x['value'])for x in props),4),radar_in=point(a[j],gt,lon,lat)))
 write(P/'gauge-comparison.csv',out)
 write(P/'gauge-gaps.csv',ledger)
if __name__=='__main__':main()
