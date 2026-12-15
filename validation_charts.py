"""Rebuild validation figures from saved results. No downloads or signal changes."""
import csv
from datetime import date

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Rectangle
import numpy as np

from adaptive_validation import OUT, HEAT, CURRENT

INK, TEXT, ACTIVE = "#122c40", "#425a6e", "#006e66"
GOLD, GRID = "#ffad30", "#d8e1e7"
PALETTE = LinearSegmentedColormap.from_list("scale", ["#fbe7d4","#ecf2f5","#addecf","#358d8c","#084459"])
LABELS = dict(entry="Entry above MA", exit="Exit above MA", normal="Normal TQQQ weight",
              reduced="Extended TQQQ weight", extension="Extension above MA",
              limit="Volatility limit", ma="MA sessions")
plt.rcParams.update({"text.color":INK,"axes.labelcolor":TEXT,"xtick.color":TEXT,
                     "ytick.color":TEXT,"font.size":10, "axes.spines.top":False,
                     "axes.spines.right":False, "axes.edgecolor":GRID})


def read(name):
    with (OUT/(name+".csv")).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def heading(fig, title, subtitle):
    fig.text(.055,.957,title,fontsize=20,weight="bold",va="top")
    fig.text(.055,.90,subtitle,fontsize=11,color=TEXT,va="top")


def maps(period, dates):
    rows = [r for r in read("heatmaps") if r["period"]==period]
    fig, axes = plt.subplots(2,3,figsize=(14.4,9))
    fig.subplots_adjust(left=.073,right=.967,top=.775,bottom=.125,wspace=.34,hspace=.50)
    heading(fig,"QQQ Adaptive    /    Parameter sensitivity",
            dates+"     •     Annualized return divided by maximum drawdown     •     Higher values mean more return per unit of loss")
    norm = Normalize(.48,1.25)
    for ax,(x,xs,y,ys) in zip(axes.flat,HEAT):
        vals = np.full((len(ys),len(xs)),np.nan)
        for r in rows:
            if (r["x"],r["y"])==(x,y):
                vals[ys.index(float(r["yv"])),xs.index(float(r["xv"]))]=float(r["ratio"])
        ax.imshow(vals,cmap=PALETTE,norm=norm,origin="lower",aspect="auto")
        for (j,i),value in np.ndenumerate(vals):
            text = f"{value:.2f}" if np.isfinite(value) else "–"
            ax.text(i,j,text,ha="center",va="center",fontsize=10,
                    color="white" if norm(value)>.695 else INK)
        ax.add_patch(Rectangle((xs.index(getattr(CURRENT,x))-.48,ys.index(getattr(CURRENT,y))-.48),
                               .96,.96,fill=False,ec=GOLD,lw=3))
        ax.set_xticks(range(len(xs)),[str(v)+("%" if x!="ma" else "") for v in xs])
        ax.set_yticks(range(len(ys)),[f"{v}%" for v in ys])
        ax.tick_params(length=0,pad=5)
        ax.set_xlabel(LABELS[x],labelpad=7)
        ax.set_ylabel(LABELS[y],labelpad=5)
        ax.spines[:].set_visible(False)
    ax = axes[-1,-1]
    ax.axis("off")
    ax.text(0,.96,"Reading the maps",fontsize=14,weight="bold")
    ax.add_patch(Rectangle((0,.79),.075,.085,fill=False,ec=GOLD,lw=2.6))
    ax.text(.115,.825,"Current Daily Signal settings",va="center",fontsize=11)
    ax.text(0,.69,"Only the two labeled inputs vary.\nA dash excludes an extended weight\nabove the normal weight.",va="top",color=TEXT,linespacing=1.6)
    ax.text(0,.33,"Similar neighboring values indicate a\nplateau. Some identical cells reflect\nexactly the same set of entries.",va="top",color=TEXT,linespacing=1.6)
    fig.text(.055,.032,"Adjusted QQQ and TQQQ prices   /   Next opening fills   /   0.05% cost per side   /   Fixed strategy with positions carried into the measurement period",color=TEXT,fontsize=9)
    fig.savefig(OUT/("heatmap_"+period+".png"),dpi=140)
    plt.close(fig)


def walk_chart():
    rows = read("equity")
    dates = [date.fromisoformat(r["date"]) for r in rows]
    fig,(top,bottom) = plt.subplots(2,1,figsize=(12,7.5),sharex=True,height_ratios=[1.5,1])
    fig.subplots_adjust(left=.09,right=.965,top=.78,bottom=.11,hspace=.15)
    heading(fig,"Fixed rules and annual re-selection finished close together",
            "USD 10,000 at the 2018 year-end close through December 11, 2026     /     Adjusted prices and next opening fills")
    for key,name,color,style in [("QQQ","QQQ","#7792ad","-"),("current","Fixed 50% / 25%",ACTIVE,"-"),
                                 ("annual","Annual selection","#bb5718","--")]:
        v = np.array([float(r[key]) for r in rows])
        top.plot(dates,v/1000,lw=1.6,c=color,ls=style,label=f"{name}    ${v[-1]:,.0f}")
        bottom.plot(dates,(v/np.maximum.accumulate(v)-1)*100,lw=1.15,c=color,ls=style)
    top.legend(ncol=3,frameon=False,loc="lower left",bbox_to_anchor=(0,1.01))
    top.set_ylabel("Account value (USD thousands)")
    bottom.set_ylabel("Drawdown (%)")
    for ax in (top,bottom):
        ax.set_axisbelow(True)
        ax.grid(axis="y",color=GRID,lw=.6)
        ax.set_xlim(dates[0],dates[-1])
        ax.spines["left"].set_visible(False)
        ax.tick_params(length=0,pad=6)
    fig.text(.055,.025,"Holdings and cash carry across calendar years. Annual settings apply to new signals. No January rebalance. Trading costs of 0.05% per side.",fontsize=9,color=TEXT)
    fig.savefig(OUT/"walk_forward.png",dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    maps("full","Jan 2011 – Dec 11, 2026")
    maps("later","Jan 2019 – Dec 2025")
    walk_chart()
