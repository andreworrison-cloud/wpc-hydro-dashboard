from pathlib import Path
import json,concurrent.futures,datetime
P=Path(__file__).resolve().parent;R=P/'raw';s={'__file__':str(P.parent/'synergy/acquire.py'),'__name__':'imported'};exec((P.parent/'synergy/acquire.py').read_text().split("if __name__=='__main__':")[0],s);whole=s['whole'];dt=s['dt'];H=datetime.timedelta(hours=1);C=json.load(open(P/'frozen.json'))['cases']
def req(c):
 t=dt(c['start'])-2*H;k=c['id'];obj=f'nwm.{t:%Y%m%d}%2Fanalysis_assim%2Fnwm.t{t:%H}z.analysis_assim.land.tm00.conus.nc';p=R/(k+'-nwm-meta.json');u='https://storage.googleapis.com/storage/v1/b/national-water-model/o/'+obj
 try:
  b,m=whole(p,u,2<<20);j=json.loads(b);return dict(case=k,valid=t.isoformat(),decision=c['decision'],timeCreated=j['timeCreated'],size=j['size'],status='clock qualified metadata'if dt(j['timeCreated'])<=dt(c['start'])else'late archive',generation=j['generation'])
 except Exception as e:return dict(case=k,valid=t.isoformat(),decision=c['decision'],status='gap',error=repr(e))
with concurrent.futures.ThreadPoolExecutor(4)as e:a=list(e.map(req,C))
(P/'soil-audit.json').write_text(json.dumps(a,indent=2)+'\n');print(a)
