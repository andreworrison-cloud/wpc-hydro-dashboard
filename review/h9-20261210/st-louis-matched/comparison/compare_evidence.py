"""Descriptive pair ordering + study figure (no model fitting; shared basins/case)."""
import csv,json
from pathlib import Path
from datetime import datetime,timezone
import numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
P=Path(__file__).resolve().parent;root=P.parent
def rows(p):
 with (root/p).open() as f:return list(csv.DictReader(f))
def bysite(p):return {r['site']:r for r in rows(p)}
def date(s):return datetime.fromisoformat(s.replace('Z','+00:00'))
def hour(s):return (date(s)-date('2022-07-26T00:00:00Z')).total_seconds()/3600
def fmt(t):return f'{t:02d}Z'
qs=bysite('gauges/response.csv');mo=bysite('ground/basin_context.csv');ra=bysite('rain/basin-exposure.csv');m=json.loads((P/'match.json').read_text()); pairs=[r for r in rows('comparison/pairs.csv') if r['strict']=='1'];ss=[m['featured']['site_a'],m['featured']['site_b']] if m['featured'] else []
features={'storm_depth':(ra,'pass2_00_18_in'),'peak_quarter_hour':(ra,'peak_basin_mean_15min_in'),'soil_saturation':(mo,'nwm_sat_pct'),'impervious':(mo,'imperv_pct')}
check={};
for name,(src,col) in features.items():
 results={}
 for r in pairs:
  a,b=r['site_a'],r['site_b'];q1,q2=[float(qs[s]['peak_increment_cfs_mi2']) for s in (a,b)];p1,p2=[float(src[s][col]) for s in (a,b)];results[a+' vs '+b]=int(np.sign((q1-q2)*(p1-p2)))
 check[name]=dict(same_direction=sum(v==1 for v in results.values()),opposite_direction=sum(v==-1 for v in results.values()),tie=sum(v==0 for v in results.values()),pairs=results)
# Describe the full eligible set as a countercheck against a pairwise headline. No uncertainty estimates from dependent comparisons.
from scipy.stats import spearmanr
sites=m['eligible_sites'];whole={k:round(float(spearmanr([float(src[s][col]) for s in sites],[float(qs[s]['peak_increment_cfs_mi2']) for s in sites]).statistic),4) for k,(src,col) in features.items()}
(P/'ordering.json').write_text(json.dumps(dict(strict_pair_ordering=check,full_eligible_set_spearman=whole),indent=2)+'\n');print({k:v['same_direction'] for k,v in check.items()},whole)
if not ss:quit()
colors=['#086875','#b44820'];fig=plt.figure(figsize=(12.5,8.5),facecolor='#f7f7f1');g=GridSpec(3,2,figure=fig,width_ratios=[1.7,1],height_ratios=[.19,1,1],left=.08,right=.96,top=.94,bottom=.12,wspace=.26,hspace=.51);fig.text(.08,.94,'St. Louis  /  Matched rain, different stream response',size=22,weight='bold',color='#193c43');fig.text(.08,.897,'26 JULY 2022  •  OBSERVED EVENT REPLAY  /  TWO SEPARATE UPSTREAM DRAINAGES',size=10,color='#476265');ax=fig.add_subplot(g[1,0]);bx=fig.add_subplot(g[2,0]);cx=fig.add_subplot(g[1:,1]);cx.set_axis_off();ax.set_title('15-minute rainfall averaged over each basin',loc='left',weight='bold');bx.set_title('Discharge increase above pre-storm baseline',loc='left',weight='bold');r=rows('rain/basin-rain-series.csv');q=rows('gauges/discharge.csv');lbl=['Grand Glaize Creek','Sugar Creek'];
for s,c,l in zip(ss,colors,lbl):
 rr=[v for v in r if v['site']==s];ax.step([hour(v['valid_utc']) for v in rr],[float(v['upstream_mean_mm'])/25.4 for v in rr],where='pre',c=c,lw=2,alpha=.88,label=l);qq=[v for v in q if v['site']==s and 0<=hour(v['valid_utc'])<=18];tt=[hour(v['valid_utc']) for v in qq];dd=[(float(v['q_cfs'])-float(qs[s]['baseline_q_cfs']))/float(qs[s]['area_mi2']) for v in qq];bx.plot(tt,dd,c=c,lw=2.3);ix=int(np.argmax(dd));bx.scatter(tt[ix],dd[ix],c=c,s=24);bx.annotate(f'{dd[ix]:.1f}',(tt[ix],dd[ix]),xytext=(6,3),textcoords='offset points',size=10,color=c,weight='bold');
for aa in [ax,bx]:
 aa.set_facecolor(fig.get_facecolor());aa.spines[['top','right']].set_visible(False);aa.spines[['left','bottom']].set_color('#90a4a4');aa.grid(axis='y',c='#d8dfda');aa.set_xlim(0,18);aa.set_xticks(range(0,19,3),[fmt(t) for t in range(0,19,3)]);aa.tick_params(length=0,pad=5,labelsize=9)
ax.set_ylabel('inches / 15 min');bx.set_ylabel('ft³/s per mi²');ax.legend(frameon=False,fontsize=9,loc='upper left');ax.set_ylim(0,.405);bx.set_ylim(-2,64);cx.text(0,.99,'At the two outlets',va='top',weight='bold',size=14,transform=cx.transAxes);cx.text(0,.90,'Grand Glaize\nnear Manchester',color=colors[0],weight='bold',transform=cx.transAxes);cx.text(.51,.90,'Sugar Creek\nat Kirkwood',color=colors[1],weight='bold',transform=cx.transAxes)
for j,(label,vals) in enumerate([('Drainage area (mi²)',[float(qs[s]['area_mi2']) for s in ss]),('Storm rainfall, 00–18Z (in)',[float(ra[s]['pass2_00_18_in']) for s in ss]),('Peak basin rainfall (in / 15 min)',[float(ra[s]['peak_basin_mean_15min_in']) for s in ss]),('Pre-storm modeled soil saturation (%)',[float(mo[s]['nwm_sat_pct']) for s in ss]),('Impervious cover (%)',[float(mo[s]['imperv_pct']) for s in ss])]):
 y=.80-.155*j;cx.text(0,y,label,size=10,transform=cx.transAxes);cx.plot([0,.96],[y-.02,y-.02],transform=cx.transAxes,c='#cdd6d1',lw=.8);[cx.text(x,y-.087,f'{v:.2f}' if j<3 else f'{v:.1f}',size=14,weight='bold',color=c,transform=cx.transAxes) for x,v,c in zip([0,.51],vals,colors)]
fig.text(.08,.046,'Sources: NOAA MRMS radar-only (15 min) and multisensor Pass 2 (storm total); USGS approved flow; NOAA NWM 00Z; NLCD 2019.',fontsize=9,color='#476265');fig.text(.08,.024,'The pair was selected by rainfall and basin area before comparing flow. Observed flow at a gauge does not measure flooding on nearby streets.',fontsize=9,color='#476265');fig.savefig(P/'matched-outlets.png',dpi=160);plt.close()
