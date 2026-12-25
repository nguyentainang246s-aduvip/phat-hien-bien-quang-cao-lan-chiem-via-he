"""Annotated inspection plots. Source files opened read-only."""
from scenes import *
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import Rectangle
import random
byfile={r['file']:r for r in ALL}
byid={r['a_id']:r for r in A}
def plot(items,out,cols=4,width=370,height=224,boxes=True):
    n=(len(items)+cols-1)//cols
    fig,axs=plt.subplots(n,cols,squeeze=False,figsize=(width*cols/100,height*n/100),dpi=100)
    fig.subplots_adjust(.003,.003,.997,.96,wspace=.018,hspace=.16)
    for ax in axs.flat:ax.set_axis_off()
    for ax,r in zip(axs.flat,items):
        im=cv.imread(str(image(r)))
        h,w=im.shape[:2]
        ax.imshow(im[:,:,::-1],interpolation='antialiased')
        ax.set_title(r['file'][:-4]+'   '+r['subset']+'   '+r['boxes'],fontsize=9,pad=2)
        if boxes:
            for x,y,b,c in labels(r):
                ax.add_patch(Rectangle(((x-b/2)*w,(y-c/2)*h),b*w,c*h,fill=False,lw=1.1,color='#00ff65'))
    fig.savefig(REPORT/(out+'.jpg'),dpi=100,pil_kwargs={'quality':92})
    plt.close(fig)
def plots():
    neg=[r for r in A if r['boxes']=='0' and r['subset']!='test']
    for i in range(0,len(neg),25):plot(neg[i:i+25],f'negative{i}',5,269,182)
    ns=[r for r in A if r['subset']=='train' and r['boxes']!='0']
    audit=rows(HERE.parent/'muc_26_6_21/slots.csv')
    pairs=[r for r in audit if r['b'] and byid[r['a_id']] in ns]
    chosen=[]
    for flip in ['1','0']:
        z=[r for r in pairs if r['flip']==flip]
        chosen+=sorted(z,key=lambda r:float(r['ncc']))[:3]
        chosen+=sorted([r for r in z if r['changed_label']=='1' and r not in chosen],key=lambda r:-int(r['boxes']))[:2]
        chosen+=random.Random(42).sample([r for r in z if r not in chosen],3)
    sample=[item for r in chosen for item in (byid[r['a_id']],byfile['B'+byid[r['a_id']]['file'][1:]])]
    for i in range(0,len(sample),8):plot(sample[i:i+8],f'paired{i}',2,540,310)
    lone=[r for r in ns if 'B'+r['file'][1:] not in byfile]
    valid=[r for r in A if r['subset']=='valid' and r['boxes']!='0']
    for i,z in enumerate([lone,valid]):
        pick=sorted(z,key=lambda r:-int(r['boxes']))[:3]+random.Random(42).sample(sorted(z,key=lambda r:-int(r['boxes']))[3:],6)
        sample.extend(pick)
        plot(pick,f'other{i}',3,442,280)
    save(HERE/'inspection.csv',sample+neg)
def cross():
    candidates=[r for r in rows(HERE/'geometry.csv') if int(r['cross'])]
    for i in range(0,min(16,len(candidates)),4):
        plot([byfile[r[k]] for r in candidates[i:i+4] for k in ('left','right')],f'cross{i}',2,480,248,False)
if __name__=='__main__':
    plots()
    if (HERE/'geometry.csv').exists():cross()
