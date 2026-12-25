"""Generate review charts without changing original image files."""
from plan import *
from matplotlib import pyplot as plt
from matplotlib.patches import Rectangle
import cv2 as cv
import numpy as np
import matplotlib
matplotlib.use('Agg')
ROOT=DATA.parents[1]
folder=ROOT/'artifacts/runs/accept_26_6_22_2'
folder.mkdir(parents=True,exist_ok=True)
parents,variants=inputs()
ids=list(ADD)+list(REMOVE)
for pos in range(0,len(ids),8):
    fig,axs=plt.subplots(4,2,figsize=(11,13),dpi=100)
    fig.subplots_adjust(.007,.005,.993,.97,hspace=.12,wspace=.02)
    for ax in axs.flat:ax.set_axis_off()
    for ax,n in zip(axs.flat,ids[pos:pos+8]):
        r=parents[str(n)]
        im=cv.imread(str(DATA/'v14_final'/r['split']/'images'/r['filename']))
        ax.set_axis_off()
        ax.imshow(im[:,:,::-1])
        ax.set_title(f"A{n:05d}   (-{len(REMOVE.get(n,[]))} / +{int(n in ADD)})",fontsize=10,pad=1)
        H,W=im.shape[:2]
        def box(item,c,style):
            x,y,w,h=map(float,item)
            ax.add_patch(Rectangle(((x-w/2)*W,(y-h/2)*H),w*W,h*H,fill=False,color=c,lw=1.35,ls=style))
        for j,b in enumerate(labels(labelpath(r).read_bytes()),1):
            if j in REMOVE.get(n,[]):box(b,'#ff6326','--')
        for b in labels(corrected(r)):
            box(b,'#56ff83','-')
    fig.savefig(folder/f'check{pos}.jpg',dpi=100,pil_kwargs={'quality':93})
    plt.close(fig)
