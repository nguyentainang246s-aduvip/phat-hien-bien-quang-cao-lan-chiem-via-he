"""Check small-object cutoff using exact widths in source YOLO annotations."""
from decimal import Decimal
from pathlib import Path
from audit21 import HERE, ROOT, P16, read, require, write, sha


def boundary():
    old={(r['id'],int(r['box'])):r for r in read(P16/'signs.csv') if r['split']=='train' and r['kept']=='1'}
    pairs={r['id']:r for r in read(P16/'pairs.csv') if r['split']=='train'}
    from audit21 import MAN
    man={r['id']:r for r in read(MAN) if r['split']=='train' and r['action']=='keep'}
    changed=[]
    total=0
    for s in read(HERE/'slots.csv'):
        a=s['a_id']
        p=ROOT/'v14_final/train/labels'/Path(s['a']).with_suffix('.txt')
        require(sha(p.read_bytes())==s['label_sha'],a)
        w,h=(int(man[a][k]) for k in ('width','height'))
        counts={640:0,960:0}
        for j,line in enumerate(p.read_text(encoding='utf-8-sig').splitlines(),1):
            if not line.strip():
                continue
            total+=1
            _,x,y,bw,bh=map(Decimal,line.split())
            for size in counts:
                short=min(bw*w,bh*h)*size/max(w,h)
                exact=int(short<16)
                counts[size]+=exact
                if a in pairs and int(old[a,j]['small'+str(size)])!=exact:
                    x1,x2=float(x)-float(bw)/2,float(x)+float(bw)/2
                    y1,y2=float(y)-float(bh)/2,float(y)+float(bh)/2
                    via=min((x2-x1)*w,(y2-y1)*h)*size/max(w,h)
                    changed.append(dict(a_id=a,box=j,size=size,normalized_width=str(bw),
                                    via_corners=repr(via),direct=str(short),old_flag=int(via<16),new_flag=exact))
        require(all(counts[k]==int(s['small'+str(k)]) for k in counts),s)
    require(total==3200 and {(r['a_id'],r['box'],r['size']) for r in changed}==
            {('1269',4,640),('1756',3,640)},changed)
    require(all(r['old_flag']==1 and r['new_flag']==0 for r in changed),changed)
    write('boundary.csv',changed)
    print(total,'boxes checked at 640 and 960.',changed)


if __name__=='__main__':
    boundary()
