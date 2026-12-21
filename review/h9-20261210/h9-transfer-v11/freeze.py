from pathlib import Path
import datetime as d,json,hashlib
P=Path(__file__).resolve().parent
def case(reg,day,h,box,wfo,source,mode,role):
 t=d.datetime.fromisoformat(day+'T'+h+':00:00+00:00');fmt=lambda x:x.isoformat().replace('+00:00','Z')
 return dict(id=reg+'-'+day.replace('-','')+'-'+h,region=reg,source='new',start=fmt(t-d.timedelta(hours=4)),end=fmt(t+d.timedelta(hours=3)),decision=fmt(t),init=fmt(t-d.timedelta(hours=2)),box=box,wfo=wfo,event_source=source,mode=mode,role=role)
C=[]
for reg,day,h,box,wfo,source,mode in [
 ('ct','2024-08-18','18',[-73.85,40.95,-72.75,41.85],'OKX,ALY','https://www.weather.gov/media/okx/August18_192024_FlashFlooding/FFW_020_CentralFairfieldNewHaven_UPGConsiderable.pdf','slow front / training'),
 ('vt','2024-07-30','06',[-72.35,44.20,-71.55,45.05],'BTV','https://www.weather.gov/btv/Extreme-Nocturnal-Rainfall-and-Flash-Flooding-in-Vermonts-Northeast-Kingdom-30-July-2024','nocturnal terrain / training'),
 ('phx','2025-08-26','00',[-112.65,32.95,-111.35,33.85],'PSR','https://www.weather.gov/psr/Aug252025','monsoon / organized outflow')]:
 C.append(case(reg,day,h,box,wfo,source,mode,'documented event'))
 C.append(case(reg,(d.date.fromisoformat(day)-d.timedelta(days=7)).isoformat(),h,box,wfo,source,mode,'calendar comparison; not presumed dry'))
f=dict(frozen_utc=d.datetime.now(d.timezone.utc).isoformat(),parent='5f742f71dcb7f0b25911d00544a0bb7b8726c8cb',v10_sha256=hashlib.sha256((P.parent/'synergy/frozen.json').read_bytes()).hexdigest(),cases=C,geometry='USGS monitoring inventory within frozen box, active continuous discharge in either window (presence only), .5–250 mi² area; lexical first 18; NLDI basin polygon wholly within box, geodesic area agreement ±15%; no selection by rain/flow magnitudes.',rain='Exact v10 fixed forecast, global/local motion, HRRR, retrospective Pass2 1/3h; >=99% all-candidate common basin support. Quiet only if prior two hours and both 1/3h Pass2 <=0.05 in, full coverage. No event selection based on verification.',diagnostics='v10 thresholds unchanged, 90% env/ABI support; GLM L2 LCFA actual quality-zero flash centroids, 20km neighborhood, counts in two fixed 10min periods ending t−2min, integer files complete and each end/create/modified <=t; screen latest>=3 and latest>earlier, no density or initiation probability. Missing distinct.',ffg='IEM archive native 1-3h 5km mosaic; only original message reference and archive modification <= decision, age <=12h, most recent qualifying preceding synoptic; all late retained for audit only, no surplus computed unless accepted; project onto rainfall grid nearest and same duration, finite positive values, >=99% common basin support.',verification='Approved exact 15min USGS chain, retain provisional separately; later QPE/gauges, no receipt or skill claim. No operational publishing or live alerts.')
(P/'frozen.json').write_text(json.dumps(f,indent=2)+'\n');print(f['frozen_utc'],hashlib.sha256((P/'frozen.json').read_bytes()).hexdigest())
