"""Archive-gated exposure at each unique LSR location's first occurrence. Verification, not desk input."""
from pathlib import Path
import csv,datetime as d,json
import numpy as np
ROOT=Path(__file__).resolve().parent
def dt(t):return d.datetime.fromisoformat(t.replace('Z','+00:00'))
def main():
 src=ROOT.parent/'impact';reports=list(csv.DictReader((src/'reports.csv').open()));flags={p['report_id']:p['inside_rain_domain']=='1' for p in csv.DictReader((src/'report_spatial.csv').open())};by={}
 for p in sorted(reports,key=lambda p:p['impact_valid_utc']):
  if flags[p['report_id']]:by.setdefault((float(p['lat']),float(p['lon'])),p)
 z=np.load(ROOT/'native-crops.npz');field=z['RadarOnly_QPE_15M'];avail=z['RadarOnly_QPE_15M_archive'];valid=z['RadarOnly_QPE_15M_valid'];qr=[]
 for (lat,lon),p in by.items():
  y=int(np.floor(round((39.3-lat)*100,7)));x=int(np.floor(round((lon+91.3)*100,7)));assert 1<=x<len(z['lon'])-1 and 1<=y<len(z['lat'])-1
  cutoff=p['impact_valid_utc'];idx=np.flatnonzero((avail!='')&(avail<=cutoff));assert idx.size>0
  for method,series in [('cell',field[:,y,x]),('3x3_median',np.median(field[:,y-1:y+2,x-1:x+2],axis=(1,2)))]:
   assert np.isfinite(series[idx]).all()
   for threshold in (.25,.5):
    ok=idx[series[idx]>=threshold*25.4]
    age=(dt(cutoff)-dt(valid[ok[-1]])).total_seconds()/60 if ok.size else None
    qr.append(dict(report_id=p['report_id'],lat=lat,lon=lon,impact_utc=cutoff,method=method,threshold_in=threshold,latest_qpe_in=round(series[idx[-1]].item()/25.4,4),first_cue_archive_utc=avail[ok[0]] if ok.size else '',last_cue_valid_utc=valid[ok[-1]] if ok.size else '',age_min=round(age,2) if age is not None else '',cue_in_latest_field=bool(series[idx[-1]]>=threshold*25.4),cue_age_le_30min=bool(age is not None and age<=30),cue_age_le_60min=bool(age is not None and age<=60),cue_age_le_90min=bool(age is not None and age<=90)))
 with (ROOT/'report-rain-sensitivity.csv').open('w') as f:
  dw=csv.DictWriter(f,fieldnames=list(qr[0]));dw.writeheader();dw.writerows(qr)
 metrics=['cue_in_latest_field','cue_age_le_30min','cue_age_le_60min','cue_age_le_90min'];out=[]
 for m in ['cell','3x3_median']:
  for th in [.25,.5]:
   selected=[p for p in qr if p['method']==m and p['threshold_in']==th]
   out.append(dict(method=m,threshold_in=th,n_locations=len(selected),ever_before_or_at_own_impact=sum(bool(p['first_cue_archive_utc']) for p in selected),**{k:sum(p[k] for p in selected) for k in metrics}))
 (ROOT/'report-rain-sensitivity.json').write_text(json.dumps(out,indent=1)+'\n');print(out)
if __name__=='__main__':main()
