"""Summarize one study per metro. Geography, screening and denominator differ; never interpret as city ranking."""
import csv,json
from pathlib import Path
from statistics import mean,median
P=Path(__file__).resolve().parent;R=P.parent
def rows(p):
 with p.open() as f:return list(csv.DictReader(f))
def save(n,rows):
 with (P/n).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def main():
 ss=rows(P/'shift-workload.csv');st=rows(R/'comparison/stl-workload.csv');bas=rows(P/'basins.csv');hr=rows(P/'hourly-samples.csv');ranks=rows(P/'hourly-ranks.csv');overall=[];by=[];co={r['shift_id']:r for r in rows(R/'cohort/screen.csv')};F=rows(R/'flow/shift_response.csv');K=['latest','age30','age60','h1','h3','duration_outside_age60']
 for metro,d in [('St. Louis',st),('Charlotte',ss)]:
  den=sum(int(r['usable_cell_minutes']) for r in d);overall.append(dict(metro=metro,shifts=len(d),valid_cell_minutes=den,**{k+'_pct':round(100*sum(int(r[k]) for r in d)/den,4) for k in K}));
 for a,f in zip(ss,F):
  s=a['shift_id'];assert f['shift_id']==s;data=[r for r in bas if r['eligible']=='1' and r['shift_id']==s];den=int(a['usable_cell_minutes']);b=co[s];by.append(dict(shift_id=s,wet_basins=int(b['wet_basins']),max_basin_in=b['max_basin_in'],eligible=len(data),median_peak=f['median_peak_increment_cfs_mi2'],max_peak=f['max_peak_increment_cfs_mi2'],near_edge=f['near_right_edge'],**{k+'_pct':round(100*int(a[k])/den,3) for k in K},warnings_pct=round(100*int(a['warning'])/den,3),reports=int(a['reports'])))
 def cat(r):
  b=float(r['recent_15'])>=.25;d=float(r['h1'])>=.5 or float(r['h3'])>=1;return 'duration_only' if d and not b else 'burst_and_duration' if d and b else 'burst_only' if b else 'neither'
 fg=[]
 for k in ('duration_only','burst_and_duration','burst_only','neither'):
  hits=[r for r in hr if cat(r)==k];yy=[float(r['positive_rise_per_mi2']) for r in hits];fg.append(dict(cue_at_basin_mean=k,n=len(hits),shifts=len({r['shift_id'] for r in hits}),basins=len({r['site'] for r in hits}),median_following_1h_rise=median(yy) if yy else None,largest_following_1h_rise=max(yy) if yy else None));
 add=sorted([r for r in hr if cat(r)=='duration_only'],key=lambda r:(-float(r['positive_rise_per_mi2']),r['shift_id'],r['clock'],r['site']));common=[r for r in ranks if r['common']=='1'];h=dict(all_site_clocks=len(hr),rank_clocks_common=len(common),rank_clocks_total=len(ranks),median_ranks={k:(median(float(r[k]) for r in common) if common else None) for k in ['latest_15','recent_15','h1','h3']},descriptive_largest_observed_duration_only=add[:1],basin_clock_types=fg);save('metro-comparison.csv',overall);save('shift-summary.csv',by);(P/'hourly-summary.json').write_text(json.dumps(h,indent=2)+'\n');print(h);print(overall);print(by)
if __name__=='__main__':main()
