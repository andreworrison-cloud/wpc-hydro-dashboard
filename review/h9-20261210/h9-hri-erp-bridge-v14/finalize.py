#!/usr/bin/env python3
"""Aggregate independent outputs and plot a paired comparison, without fitting."""
import sys,json,csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
O=Path(sys.argv[1])
s=json.load(open(O/'summary.json')); q=list(csv.DictReader(open(O/'qpf_ffg_basin.csv'))); r=json.load(open(O/'qpf_ffg_numeric_receipts.json'))
assert set(r['complete_models'])=={'hrrr','rrfs'} and len(q)==66
s.update(FFG_numeric_available=True,QPF_numeric_available=True,verified_qpf_native_messages=sum(x['status']=='verified original indexed range' for x in r['qpf']),duration_matched_comparisons=len(q),qpf_ffg_common_coverage_min=r['common_coverage_min'],positive_basin_mean_surplus_rows=sum(float(x['qpf_at_peak_minus_frozen_ffg_in'])>0 for x in q),any_grid_exceedance_rows=sum(float(x['fraction_any_time_exceed'])>0 for x in q),ffg_comparison_type='issue-time frozen nominal FFG context; not future contemporaneous FFG')
(O/'summary.json').write_text(json.dumps(s,indent=2)+'\n')
b={x['key']:x for x in csv.DictReader(open(O/'basin_bridge.csv')) if x['status']=='paired D2 common coverage'}
rows=sorted([k for k in b if k.startswith('ms|')],key=lambda k:float(b[k]['rrfs_d_mean_cell_time_max']),reverse=True)
names={'02471001':'Chickasaw Creek, AL','02480002':'Hamilton Creek, AL','02479945':'Big Creek, AL','02378500':'Fish River (Silver Hill), AL','0237854520':'Fish River (Marlow), AL','02471078':'Fowl River, AL','02479155':'Cypress Creek, MS','02481000':'Biloxi River, MS'}
tab={(x['basin'],x['model']):x for x in q if x['duration_h']=='3'}
fig,ax=plt.subplots(1,3,figsize=(16,7),gridspec_kw={'width_ratios':[1.15,1.4,1]},layout='constrained')
y=np.arange(len(rows)); colors={'hrrr':'#2563a6','rrfs':'#d47120'}
for m,dy in [('hrrr',-.16),('rrfs',.16)]:
 vals=[float(b[k][m+'_d_mean_cell_time_max']) for k in rows]
 ax[0].barh(y+dy,vals,height=.3,color=colors[m],label=m.upper())
 rain=[float(tab[k,m]['qpf_peak_basin_mean_in']) for k in rows]
 ffg=[float(tab[k,m]['ffg_issue_time_mean_in']) for k in rows]
 ax[1].barh(y+dy,rain,height=.3,color=colors[m])
 ax[1].scatter(ffg,y+dy,marker='|',s=160,c='#202020',linewidth=2,zorder=3)
ax[2].barh(y,[float(b[k]['sport_rsm0_10_pct']) for k in rows],height=.52,color='#3b8f8c')
ax[0].set_yticks(y,[names[b[k]['station']] for k in rows]);ax[2].legend(*ax[0].get_legend_handles_labels(),loc='lower right');ax[0].set_xlabel('Index units');ax[0].set_title('ERP − HRI\nMean of native cell maxima',fontweight='bold')
ax[1].set_xlabel('Inches');ax[1].set_title('Peak 3-h basin-average QPF\nBlack ticks: frozen 3-h FFG',fontweight='bold')
ax[2].set_xlabel('RSM (%)');ax[2].set_xlim(0,100);ax[2].set_title('Shallow relative soil moisture\n00Z 21 Dec',fontweight='bold')
for a in ax:
 a.set_ylim(len(rows)-.55,-.55);a.grid(axis='x',alpha=.2);a.set_axisbelow(True)
 if a is not ax[0]:a.set_yticks(y,[])
fig.suptitle('Eight coastal Alabama / Mississippi H9 basins\n12Z 21 Dec 2026 HRRR and RRFS • 12Z 22–12Z 23 Dec Day 2 • no observed outcomes yet',fontsize=17,fontweight='bold')
fig.savefig(O/'day2_basin_comparison.png',dpi=180)
