"""Plain publication figures with the status embedded in both PNG and SVG."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import MaxNLocator

INK="#172F44"
BLUE="#176783"
AMBER="#AC5319"
LIGHT="#B3C5CC"


def draw(f, dest, trial):
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"svg.hashsalt":"26.6.28",
                         "axes.spines.top":False,"axes.spines.right":False,"axes.spines.left":False,
                         "axes.edgecolor":LIGHT,"text.color":INK,"xtick.color":INK,"ytick.color":INK})
    fig,ax=plt.subplots(figsize=(8.2,3.15))
    fig.subplots_adjust(left=.088,right=.974,bottom=.17,top=.82)
    fig.text(.977,.942,"TRIAL  /  MÔ HÌNH CŨ" if trial else "v15_1_final  /  PHÁT TRIỂN",
             ha="right",va="top",fontsize=8,color=AMBER if trial else BLUE,weight="bold")
    kind=f["kind"]
    ax.tick_params(length=0,pad=5)
    ax.set_axisbelow(True)
    ax.grid(axis="y",color="#DFE6E9",linewidth=.65)
    if kind=="bars":
        labels=f["names"]
        x=np.arange(len(labels))
        bars=ax.bar(x,f["values"],width=.52 if len(x)>2 else .38,color=BLUE)
        ax.set_ylim(0,max(f["values"])*1.2)
        ax.set_xticks(x,[n.replace(" · ","\n") for n in labels],fontsize=8.6)
        fig.subplots_adjust(bottom=.21)
        ax.bar_label(bars,labels=[f"{n:.1f}".replace(".",",") for n in f["values"]],padding=3,fontsize=9)
        ax.text(0,1.055,"P95 (ms)",transform=ax.transAxes,weight="bold")
    elif kind=="paired":
        x=np.arange(len(f["names"]))
        w=.31 if len(x)>2 else .21
        ymax=f["limit"] or max(1,max(max(row) for row in f["values"]))
        ax.set_ylim(0,ymax*1.21)
        ax.yaxis.set_major_locator(MaxNLocator(integer=True,nbins=5))
        for i,vals in enumerate(f["values"]):
            bars=ax.bar(x+(i-.5)*w,vals,width=w*.93,label=f["series"][i],color=[BLUE,AMBER][i])
            labels=[(f"{v:.1f}" if f["limit"]==100 else str(v)).replace(".",",") for v in vals]
            ax.bar_label(bars,labels=labels,padding=2,fontsize=9)
        ax.set_xticks(x,f["names"],fontsize=9.5)
    elif kind=="curve":
        for i,h in enumerate((2,8)):
            rows=[r for r in f["samples"] if int(r["hz"])==h]
            ax.plot([float(r["time"]) for r in rows],[float(r["segment_mean"] or "nan") for r in rows],
                    color=[AMBER,BLUE][i],label=f"{h} Hz",lw=2,marker=["o",None][i],ms=3)
        ax.axhline(.4,ls="--",color=INK,label="Ngưỡng 0,40",lw=1)
        ax.axvline(3,ls=":",color=INK,lw=1)
        ax.set_xlim(0,10)
        ax.set_xticks(range(11))
        ax.set_xlabel("Thời gian (giây)")
        ax.yaxis.set_major_formatter(lambda y,pos:f"{y:.2f}".replace(".",","))
        fig.subplots_adjust(bottom=.23)
    elif kind=="timeline":
        fig.subplots_adjust(left=.093,bottom=.23)
        colors={"live":BLUE,"held":"#D48035","absent":"#D4DCDF"}
        for i,h in enumerate((2,8)):
            rows=[r for r in f["samples"] if int(r["hz"])==h]
            if len(rows)!=h*10:
                raise ValueError("Thiếu bước quan sát S03")
            for status,title in zip(colors,["Quan sát","Giữ dự đoán","Mất hộp"]):
                ax.broken_barh([(float(r["time"]),1/h) for r in rows if r["status"]==status],
                               (i-.24,.48),facecolors=colors[status],label=title if i==0 else None)
        ax.set_yticks([0,1],["2 Hz","8 Hz"])
        ax.set_xlim(0,10)
        ax.set_ylim(-.5,1.5)
        ax.set_xticks(range(11))
        ax.grid(False)
        ax.grid(axis="x",color="#DFE6E9",linewidth=.65)
        ax.set_xlabel("Thời gian (giây)")
    else:
        raise ValueError(kind)
    if kind!="bars":
        ax.legend(loc="lower left",bbox_to_anchor=(-.02,1.02),frameon=False,ncol=3,fontsize=9.4)
    name=f"Hinh_4_{f['number']:02}"
    for ext in ("png","svg"):
        out=dest/ext
        out.mkdir(exist_ok=True)
        fig.savefig(out/(name+"."+ext),dpi=300,facecolor="white",metadata={"Date":None} if ext=="svg" else {})
    plt.close(fig)
