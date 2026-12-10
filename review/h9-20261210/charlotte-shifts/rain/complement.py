"""Coverage unique to rolling totals vs one-hour burst memory; foreground is map area×time, not verified false alarms."""
from pathlib import Path
import csv,json
import numpy as np
from replay import Radar,ROOT,sec,iso,NR,NC
from summarize import polygon_weights,write

def main():
    shifts=list(csv.DictReader((ROOT.parent/'cohort/shifts.csv').open()));bas=json.loads((ROOT.parent/'basins/basins.geojson').read_text())['features'];out=[]
    for sh in shifts:
        sid=sh['shift_id'];r=Radar(sid);start=sec(sh['start_utc']);end=sec(sh['end_utc']);w=np.stack([polygon_weights(f['geometry'],40,r.lat) for f in bas]) # Report each polygon separately; no union that might double-count overlap.
        geos=[('metro',np.ones((NR,NC)))]+[(f['properties']['site'],x) for f,x in zip(bas,w)];names=['h1_not_age60','h3_not_age60','h1orh3_not_age60','age60_not_h1orh3','age60_or_h1_or_h3','age60','h1','h3'];kcount=np.zeros((1+len(names),NR,NC),int)
        for m in range(360):
            cue,valid,last=r.at(start+m*60);a,b,c=cue['age60'],cue['h1'],cue['h3'];fields=[valid,b&~a,c&~a,(b|c)&~a,a&~(b|c),a|b|c,a,b,c];kcount+=np.array(fields)&valid
        for location,weights in geos:
            s=np.sum(kcount*weights,axis=(1,2));row=dict(shift_id=sid,region=location,support='native cells equally weighted' if location=='metro' else 'area-weighted basin',valid_area_time_pct=round(100*s[0]/(360*weights.sum()),5));row.update({n+'_pct':round(100*v/s[0],5) if s[0] else '' for n,v in zip(names,s[1:])});out.append(row)
    write('mode-overlap.csv',out)
if __name__=='__main__':main()
