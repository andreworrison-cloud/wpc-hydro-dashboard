"""Reproduce the Dixie Fire case figure from published summary metrics, not raw tip times."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parent
with (root / "published_gauge_metrics.csv").open() as source:
    rec = {(r["event"], r["gauge"]): r for r in csv.DictReader(source)}

def plot():
    events = ["2021-10-23/2021-10-25", "2022-06-12"]
    labels = ["Oct 23–25, 2021  ·  Atmospheric river", "June 12, 2022  ·  Thunderstorm"]
    fig, ax = plt.subplots(1, 2, figsize=(10, 4.45), sharey=True)
    fig.subplots_adjust(top=.72, bottom=.23, left=.18, right=.97, wspace=.14)
    colors = ["#106981", "#B45226"]
    fg="#142F44"
    fig.text(.055,.93,"Burn scar, two storms: totals and bursts tell different stories",fontsize=15.5,
             fontweight="bold",color=fg)
    fig.text(.055,.85,"Dixie Fire  •  Northern Sierra Nevada, CA  |  Two rain gauges 7 km apart",
             fontsize=10,color="#405465")
    fig.text(.055,.105,"October: streamflow deposit at Murphy Creek.   June: runoff-generated debris flows at Murphy and Opapee creeks.",fontsize=9.4,color=fg)
    fig.text(.055,.045,"Gauge measurements published by Thomas et al. (2023), doi:10.1029/2023GL103645. Rates averaged over 15 minutes.",fontsize=8,color="#405465")
    for panel,field,title,units in zip(ax,("storm_total_mm","peak_15min_mean_rate_mm_per_h"),("Storm total","Peak 15-minute rainfall rate"),("mm","mm/h")):
        for i,site in enumerate(("Chips","Chambers")):
            for j,event in enumerate(events):
                y=.35-i*1.12-j*.31
                val=float(rec[(event,site)][field])
                panel.barh(y,val,height=.21,color=colors[j],label=labels[j] if i==0 else None)
                panel.text(val+(.02*max(float(x[field]) for x in rec.values())),y,f"{val:.1f}",ha="left",va="center",fontsize=10,color=fg)
        panel.set_xlim(0,max(float(x[field]) for x in rec.values())*1.23)
        panel.set_yticks([.195,-.925],["Chips","Chambers"],fontsize=10.5)
        panel.tick_params(length=0,labelcolor="#405465")
        panel.set_axisbelow(True)
        panel.grid(axis="x",color="#D6DFE2",lw=.65)
        for spine in panel.spines.values():spine.set_visible(False)
        panel.set_title(f"{title} ({units})",loc="left",color=fg,fontsize=12,fontweight="bold",pad=9)
    fig.legend(*ax[0].get_legend_handles_labels(),loc="lower center",bbox_to_anchor=(.51,.142),ncols=2,frameon=False,fontsize=9)
    fig.savefig(root/"dixie_case.png",dpi=180,facecolor="white")
    plt.close(fig)
if __name__ == "__main__":
    for event in ("2021-10-23/2021-10-25","2022-06-12"):
        print(event, "Chips peak 15-min depth (mm):",float(rec[event,"Chips"]["peak_15min_mean_rate_mm_per_h"])/4)
    plot()
