"""Render the paired 95% intervals in percentage points."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

folder=Path(__file__).resolve().parent
rows=json.loads((folder/"bootstrap_640_onnx.json").read_bytes())
plt.rcParams.update({"font.family":"Arial","svg.fonttype":"path","pdf.fonttype":42})
fig,axes=plt.subplots(1,2,figsize=(11,5.2))
fig.subplots_adjust(left=.23,right=.98,bottom=.23,top=.72,wspace=.18)
fig.text(.027,.90,"Chênh lệch giữa bốn mô hình YOLO ở 640 px",fontsize=19,weight="bold")
fig.text(.028,.83,"ONNX   /   137 ảnh valid   /   73 nhóm nguồn   /   2.000 lần lấy mẫu ghép cặp",fontsize=11)
for ax,metric,title,limit,ticks in zip(axes,("ap","small_recall"),("mAP50–95","Recall biển nhỏ"),
                                       (7,18),([-6,-3,0,3,6],[-16,-8,0,8,16])):
    part=[r for r in rows if r["metric"]==metric]
    ax.set_title(title,fontsize=13,weight="bold",pad=9)
    ax.set_ylim(5.55,-.55)
    ax.set_xlim(-limit,limit)
    ax.set_xticks(ticks)
    ax.set_yticks(range(6))
    ax.tick_params(axis="both",length=0,pad=6,labelsize=10.5)
    ax.set_yticklabels([r["left"].replace("B_","YOLO")+" − "+r["right"].replace("B_","YOLO")
                        for r in part] if metric=="ap" else [])
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.grid(axis="x",color=".87",linewidth=.6)
    ax.axvline(0,color=".2",ls="--",linewidth=1.2,zorder=2)
    for j,row in enumerate(part):
        a,b=[100*x for x in row["ci95"]]
        x=100*row["delta"]
        if j%2==0:
            ax.axhspan(j-.5,j+.5,color=".965",zorder=0)
        ax.plot([a,b],[j,j],color=".15",linewidth=1.4,marker="|",markersize=9)
        ax.plot(x,j,"o",ms=7,mec="black",mfc="white" if a<=0<=b else "black",mew=1.4)
fig.text(.028,.094,"Đơn vị là điểm phần trăm. Lấy mô hình bên trái trừ mô hình bên phải. Hai trục ngang dùng thang đo khác nhau.",fontsize=10)
fig.text(.028,.043,"Đoạn ngang biểu thị khoảng tin cậy 95% cho từng cặp. Chấm đặc đánh dấu khoảng không chứa 0.",fontsize=10)
for ext in ("svg","png"):
    fig.savefig(folder/("ci95_B."+ext),dpi=180,facecolor="white")
plt.close(fig)
